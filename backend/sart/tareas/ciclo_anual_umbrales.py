"""RF-3/RF-9/RB-3: control transaccional del año.

Quien lo invoque deberá haber confirmado una ingesta válida del DEIS. El año es explícito:
permite recuperar un ciclo pendiente aun después de diciembre, sin anticipar el del año siguiente.
"""

import logging
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from sart.db.auditoria import registrar_auditoria
from sart.db.ciclo_anual_umbrales import bloquear_ciclo
from sart.db.modelos import Auditoria, CentroSalud, CicloAnualUmbrales, Corrida, UmbralCentro
from sart.db.supuestos import parametros_vigentes
from sart.db.umbrales import guardar_umbrales_calculados
from sart.dominio.valores import EstadoCicloUmbral, EstadoCorrida, OrigenUmbral
from sart.tareas.semanas_y_umbrales import SinSemanasCompletas, _calcular_desde_la_base

LOG = logging.getLogger(__name__)


def _con_zona(fecha: datetime) -> datetime:
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=UTC)


def _evidencia_previa(
    sesion: Session, centros: set[int], inicio: date, fecha: date, zona: ZoneInfo
) -> int | None:
    """El legado no distinguía anual/extraordinario: exige corrida, auditorías y versiones concordantes."""
    if not centros:
        return None
    corridas = sesion.scalars(
        select(Corrida)
        .where(
            Corrida.tarea == "recalculo_umbrales",
            Corrida.estado == EstadoCorrida.EXITOSA,
            Corrida.filas >= len(centros),
        )
        .order_by(Corrida.inicio.desc(), Corrida.id.desc())
    )
    for corrida in corridas:
        desde, hasta = _con_zona(corrida.inicio), _con_zona(corrida.fin)
        fin_periodo = min(fecha, date(inicio.year, 12, 31))
        if not (inicio <= desde.astimezone(zona).date() <= hasta.astimezone(zona).date() <= fin_periodo):
            continue
        if desde > hasta:
            continue
        auditorias = sesion.scalars(
            select(Auditoria).where(
                Auditoria.accion == "recalculo_umbral",
                Auditoria.autor_id.is_(None),
                Auditoria.autor_rol == "sistema",
                Auditoria.entidad == "centro_salud",
                Auditoria.fecha >= desde,
                Auditoria.fecha <= hasta,
            )
        ).all()
        versiones = sesion.scalars(
            select(UmbralCentro).where(
                UmbralCentro.origen == OrigenUmbral.CALCULADO,
                UmbralCentro.autor_id.is_(None),
                UmbralCentro.creado_en >= desde,
                UmbralCentro.creado_en <= hasta,
            )
        ).all()
        acreditados = set()
        for auditoria in auditorias:
            nuevo = auditoria.valor_nuevo
            if not isinstance(nuevo, dict) or "operacion" in nuevo:
                continue
            for version in versiones:
                if (
                    auditoria.entidad_id == str(version.centro_id)
                    and version.anios_usados
                    and nuevo.get("origen") == "calculado"
                    and nuevo.get("umbral_atencion") == version.umbral_atencion
                    and nuevo.get("umbral_alerta") == version.umbral_alerta
                ):
                    acreditados.add(version.centro_id)
        if centros <= acreditados and len(acreditados) == corrida.filas:
            return corrida.id
    return None


def _activacion(ciclo: CicloAnualUmbrales) -> dict:
    return {k: v for k, v in ciclo.resumen.items() if k in {"activacion_deis_id", "activado_el"}}


def _procesar(sesion: Session, ciclo: CicloAnualUmbrales, inicio: date, fecha: date, paso: dict) -> None:
    paso["etapa"] = "bloqueo_consultas"
    if sesion.get_bind().dialect.name == "postgresql":
        # RB-4 y RB-3 leen las consultas en más de una consulta SQL. Mantener el mismo conjunto de datos.
        sesion.execute(text("LOCK TABLE consulta_semanal IN SHARE MODE"))
    # Un administrador pudo ajustar valores mientras este intento esperaba los bloqueos.
    paso["etapa"] = "parametros_y_calculo"
    parametros = parametros_vigentes(sesion)
    try:
        calculados, corte, _ = _calcular_desde_la_base(sesion, parametros)
    except SinSemanasCompletas:
        calculados, corte = {}, None
    centros = dict(
        sesion.execute(select(CentroSalud.id, CentroSalud.codigo_deis).order_by(CentroSalud.id)).all()
    )
    manuales = set(
        sesion.scalars(
            select(UmbralCentro.centro_id).where(
                UmbralCentro.vigente.is_(True),
                UmbralCentro.origen == OrigenUmbral.MANUAL,
            )
        )
    )
    sin_historia = sorted(centros.keys() - calculados.keys())
    for centro in sin_historia:
        LOG.warning(
            "RB-3: centro %s sin historia válida suficiente; se conserva su umbral anterior.", centros[centro]
        )
    evidencia = None
    if ciclo.intentos == 1:
        evidencia = _evidencia_previa(
            sesion, set(calculados) - manuales, inicio, fecha, ZoneInfo(parametros["zona_horaria"])
        )
    guardados = 0
    if evidencia is None:
        paso["etapa"] = "persistencia_umbrales"
        resultado = guardar_umbrales_calculados(
            sesion,
            {c: (u.atencion, u.alerta) for c, u in calculados.items()},
            anios_usados={c: u.descripcion for c, u in calculados.items()},
            confirmar=False,
            anio_ciclo=ciclo.anio,
        )
        guardados = resultado["guardados"]
        manuales = set(
            sesion.scalars(
                select(UmbralCentro.centro_id).where(
                    UmbralCentro.vigente.is_(True),
                    UmbralCentro.origen == OrigenUmbral.MANUAL,
                )
            )
        )
    # El legado no guardaba el corte de la corrida: no atribuirle el corte de la evaluación actual.
    ciclo.fecha_corte = corte if evidencia is None else None
    ciclo.evidencia_corrida_id = evidencia
    ciclo.ultimo_error = None
    ciclo.resumen = {
        **_activacion(ciclo),
        "elegibles": len(calculados),
        "guardados": guardados,
        "manuales_respetados": sorted(manuales),
        "sin_historia": sin_historia,
        "evidencia_corrida_id": evidencia,
    }
    if calculados:
        ciclo.estado = EstadoCicloUmbral.COMPLETADO
        ciclo.completado_en = datetime.now(UTC)
    else:
        ciclo.estado = EstadoCicloUmbral.PENDIENTE
        ciclo.completado_en = None
    paso["etapa"] = "auditoria_y_cierre"
    registrar_auditoria(
        sesion,
        autor=None,
        accion=f"ciclo_umbrales_{ciclo.estado.value}",
        entidad="ciclo_anual_umbrales",
        entidad_id=ciclo.anio,
        nuevo={"intento": ciclo.intentos, **ciclo.resumen},
        motivo="RF-3/RB-3: control anual",
    )


def _cubrir_pendientes(
    sesion: Session, destino: CicloAnualUmbrales, ciclos: list[CicloAnualUmbrales]
) -> None:
    """El mismo cálculo reciente cubre los años atrasados; no simular cálculos históricos separados."""
    if destino.estado is not EstadoCicloUmbral.COMPLETADO:
        return
    for anterior in ciclos:
        if anterior.anio == destino.anio or anterior.estado is EstadoCicloUmbral.COMPLETADO:
            continue
        previo = {"estado": anterior.estado.value, "ultimo_error": anterior.ultimo_error}
        anterior.intentos += 1
        anterior.ultimo_intento_en = datetime.now(UTC)
        anterior.estado = EstadoCicloUmbral.COMPLETADO
        anterior.completado_en = destino.completado_en
        anterior.fecha_corte = destino.fecha_corte
        anterior.evidencia_corrida_id = destino.evidencia_corrida_id
        anterior.ultimo_error = None
        anterior.resumen = {
            **_activacion(anterior),
            "cubierto_por_anio": destino.anio,
            "guardados": 0,
            "elegibles": destino.resumen["elegibles"],
            "manuales_respetados": destino.resumen["manuales_respetados"],
            "sin_historia": destino.resumen["sin_historia"],
        }
        registrar_auditoria(
            sesion,
            autor=None,
            accion="ciclo_umbrales_cubierto",
            entidad="ciclo_anual_umbrales",
            entidad_id=anterior.anio,
            anterior=previo,
            nuevo=anterior.resumen,
            motivo="RB-3: pendiente cubierto por el ciclo más reciente, sin recalcular dos veces",
        )


def procesar_ciclo_anual(
    sesion: Session, anio: int, *, fecha: date, anios_cubiertos: tuple[int, ...] = ()
) -> CicloAnualUmbrales | None:
    """Servicio interno con sesión propia: año explícito, transacción atómica y reintento sin caducidad.

    La ingesta lo invoca a través de umbrales_tras_ingesta. El bloqueo anual precede RB-4 y los centros;
    una interrupción no deja un cierre falso ni un estado «en curso» que haya que caducar.
    """
    if isinstance(anio, bool) or not isinstance(anio, int) or not 1 <= anio <= 9999:
        raise ValueError("El año del ciclo no es válido.")
    if any(isinstance(a, bool) or not isinstance(a, int) or not 1 <= a < anio for a in anios_cubiertos):
        raise ValueError("Solo pueden cubrirse ciclos anteriores al año procesado.")
    try:
        parametros = parametros_vigentes(sesion)
        inicio = date(anio, int(parametros["umbrales"]["mes_recalculo"]), 1)
        if fecha < inicio:
            return None
        # Orden único entre años: evita interbloqueos al recuperar varios pendientes concurrentemente.
        ciclos = [bloquear_ciclo(sesion, a) for a in sorted({anio, *anios_cubiertos})]
        ciclo = ciclos[-1]
        if ciclo.estado is EstadoCicloUmbral.COMPLETADO:
            _cubrir_pendientes(sesion, ciclo, ciclos)
            sesion.commit()
            return ciclo
        ciclo.intentos += 1
        ciclo.ultimo_intento_en = datetime.now(UTC)
        paso = {"etapa": "preparacion"}
        try:
            with sesion.begin_nested():
                _procesar(sesion, ciclo, inicio, fecha, paso)
                paso["etapa"] = "cierre_ciclos_pendientes"
                _cubrir_pendientes(sesion, ciclo, ciclos)
        except Exception as error:
            # El SAVEPOINT revierte marcas, umbrales y sus auditorías, manteniendo el bloqueo del año.
            ciclo.estado = EstadoCicloUmbral.PENDIENTE
            ciclo.completado_en = None
            ciclo.fecha_corte = None
            ciclo.evidencia_corrida_id = None
            ciclo.ultimo_error = type(error).__name__[:200]
            causa = {"tipo": ciclo.ultimo_error, "etapa": paso["etapa"]}
            ciclo.resumen = {
                **_activacion(ciclo),
                "guardados": 0,
                "error": ciclo.ultimo_error,
                "causa": causa,
            }
            registrar_auditoria(
                sesion,
                autor=None,
                accion="ciclo_umbrales_fallido",
                entidad="ciclo_anual_umbrales",
                entidad_id=anio,
                nuevo={"intento": ciclo.intentos, **ciclo.resumen},
                motivo="RF-3/RB-3: intento revertido; pendiente de reintento",
            )
            sesion.commit()
            LOG.error(
                "RB-3: ciclo %s falló en %s (%s); se conserva el umbral anterior.",
                anio,
                causa["etapa"],
                causa["tipo"],
            )
            raise
        sesion.commit()
        return ciclo
    except Exception:
        sesion.rollback()
        raise
