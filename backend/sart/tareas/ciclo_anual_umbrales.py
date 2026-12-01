"""RF-3/RF-9/RB-3, fase 3: control transaccional del año, todavía sin activar tareas.

Quien lo invoque en la fase 4 deberá haber confirmado una ingesta válida del DEIS. El año es explícito:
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


def _procesar(sesion: Session, ciclo: CicloAnualUmbrales, inicio: date, fecha: date) -> None:
    if sesion.get_bind().dialect.name == "postgresql":
        # RB-4 y RB-3 leen las consultas en más de una consulta SQL. Mantener el mismo conjunto de datos.
        sesion.execute(text("LOCK TABLE consulta_semanal IN SHARE MODE"))
    # Un administrador pudo ajustar valores mientras este intento esperaba los bloqueos.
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
    registrar_auditoria(
        sesion,
        autor=None,
        accion=f"ciclo_umbrales_{ciclo.estado.value}",
        entidad="ciclo_anual_umbrales",
        entidad_id=ciclo.anio,
        nuevo={"intento": ciclo.intentos, **ciclo.resumen},
        motivo="RF-3/RB-3: control anual",
    )


def procesar_ciclo_anual(sesion: Session, anio: int, *, fecha: date) -> CicloAnualUmbrales | None:
    """Servicio interno con sesión propia: año explícito, transacción atómica y reintento sin caducidad.

    No es invocado aún por ingesta/planificador/API. El bloqueo anual precede RB-4 y los centros; un proceso
    interrumpido pierde sus cambios sin dejar un cierre falso ni un estado «en curso» que haya que caducar.
    """
    if isinstance(anio, bool) or not isinstance(anio, int) or not 1 <= anio <= 9999:
        raise ValueError("El año del ciclo no es válido.")
    try:
        parametros = parametros_vigentes(sesion)
        inicio = date(anio, int(parametros["umbrales"]["mes_recalculo"]), 1)
        if fecha < inicio:
            return None
        ciclo = bloquear_ciclo(sesion, anio)
        if ciclo.estado is EstadoCicloUmbral.COMPLETADO:
            sesion.commit()
            return ciclo
        ciclo.intentos += 1
        ciclo.ultimo_intento_en = datetime.now(UTC)
        try:
            with sesion.begin_nested():
                _procesar(sesion, ciclo, inicio, fecha)
        except Exception as error:
            # El SAVEPOINT revierte marcas, umbrales y sus auditorías, manteniendo el bloqueo del año.
            ciclo.estado = EstadoCicloUmbral.PENDIENTE
            ciclo.completado_en = None
            ciclo.fecha_corte = None
            ciclo.evidencia_corrida_id = None
            ciclo.ultimo_error = type(error).__name__[:200]
            ciclo.resumen = {"guardados": 0, "error": ciclo.ultimo_error}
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
            raise
        sesion.commit()
        return ciclo
    except Exception:
        sesion.rollback()
        raise
