"""RF-1/RF-3/RB-3: activación tras DEIS y recuperación durable al iniciar T11."""

import argparse
import sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from sart.db.ciclo_anual_umbrales import bloquear_ciclo
from sart.db.modelos import CicloAnualUmbrales, Corrida
from sart.db.sesion import crear_motor
from sart.db.supuestos import parametros_vigentes
from sart.dominio.valores import EstadoCicloUmbral, EstadoCorrida
from sart.tareas import ciclo_anual_umbrales


def _fecha_y_mes(sesion: Session, fecha: date | None) -> tuple[date, int]:
    parametros = parametros_vigentes(sesion)
    return fecha or datetime.now(ZoneInfo(parametros["zona_horaria"])).date(), int(
        parametros["umbrales"]["mes_recalculo"]
    )


def _deis_confirmado(corrida: Corrida | None) -> bool:
    return bool(
        corrida is not None
        and corrida.fuente == "DEIS"
        and corrida.estado is EstadoCorrida.EXITOSA
        and corrida.tarea in {"descarga_y_carga", "carga_consultas"}
        and corrida.filas
        and corrida.filas > 0
        and corrida.fin is not None
    )


def registrar_activacion_deis(
    sesion: Session, *, fecha: date | None = None, corrida_id: int | None = None
) -> None:
    """Sin commit: el pendiente y su evidencia se confirman con la corrida DEIS aceptada."""
    fecha, mes = _fecha_y_mes(sesion, fecha)
    if fecha.month >= mes:
        ciclo = bloquear_ciclo(sesion, fecha.year)
        if corrida_id is not None and ciclo.estado is EstadoCicloUmbral.PENDIENTE:
            ciclo.resumen = {
                **ciclo.resumen,
                "activacion_deis_id": corrida_id,
                "activado_el": ciclo.resumen.get("activado_el", str(fecha)),
            }


def _recuperar(control: Session, fecha: date) -> list[dict]:
    registrados = control.scalars(
        select(CicloAnualUmbrales).where(CicloAnualUmbrales.anio <= fecha.year)
    ).all()
    activados = []
    for ciclo in registrados:
        prueba = ciclo.resumen.get("activacion_deis_id")
        if prueba is not None and _deis_confirmado(control.get(Corrida, prueba)):
            activados.append(ciclo)
    pendientes = [c.anio for c in activados if c.estado is EstadoCicloUmbral.PENDIENTE]
    if not pendientes:
        return []
    # Una sola evaluación con los datos y parámetros actuales. Cerrar los años cubiertos es atómico.
    destino = max(c.anio for c in activados)
    anios = sorted({destino, *pendientes})
    ciclo_anual_umbrales.procesar_ciclo_anual(
        control, destino, fecha=fecha, anios_cubiertos=tuple(a for a in pendientes if a < destino)
    )
    return [{"anio": a, "estado": control.get(CicloAnualUmbrales, a).estado.value} for a in anios]


def recuperar_pendientes(sesion: Session, *, fecha: date | None = None) -> list[dict]:
    """Solo recupera activaciones persistidas y respaldadas por una corrida DEIS confirmada."""
    try:
        with Session(sesion.get_bind()) as control:
            fecha, _ = _fecha_y_mes(control, fecha)
            return _recuperar(control, fecha)
    finally:
        sesion.expire_all()


def activar_tras_deis(sesion: Session, corrida_id: int, *, fecha: date | None = None) -> list[dict]:
    """Otra sesión verifica el éxito DEIS; un fallo anual no revierte la ingesta aceptada."""
    try:
        with Session(sesion.get_bind()) as control:
            if not _deis_confirmado(control.get(Corrida, corrida_id)):
                return []
            fecha, _ = _fecha_y_mes(control, fecha)
            registrar_activacion_deis(control, fecha=fecha, corrida_id=corrida_id)
            control.commit()
            return _recuperar(control, fecha)
    finally:
        sesion.expire_all()


def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(
        description="RB-3: recuperar ciclos activados antes de una interrupción"
    )
    analizador.add_argument("--fecha", type=date.fromisoformat)
    args = analizador.parse_args(argv)
    motor = None
    try:
        motor = crear_motor()
        with Session(motor) as sesion:
            for ciclo in recuperar_pendientes(sesion, fecha=args.fecha):
                print(f"Umbrales anuales {ciclo['anio']}: {ciclo['estado']}.")
        return 0
    except Exception as error:
        print(f"Recálculo anual pendiente ({type(error).__name__}); consulte la auditoría.", file=sys.stderr)
        return 1
    finally:
        if motor is not None:
            motor.dispose()


if __name__ == "__main__":
    sys.exit(main())
