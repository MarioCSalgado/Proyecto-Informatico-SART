"""RF-1 / RF-4: MP2,5 de SINCA vía WAQI cuando SINCA bloquea la descarga desde la nube (pendientes #74)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from sart.db.modelos import Base, Estacion, Medicion, Zona
from sart.dominio.mp25 import dia_de_lectura_24h, mp25_desde_aqi
from sart.dominio.valores import CalidadDato, FuenteEstacion, OrigenMedicion, TipoMedicion
from sart.parametros import cargar_parametros
from sart.tareas.waqi import correr_waqi

PARAMETROS = cargar_parametros()
TRAMOS = PARAMETROS["descarga"]["waqi"]["tramos_aqi"]
CHILE = timezone(timedelta(hours=-3))


@pytest.mark.parametrize(
    ("aqi", "ugm3"),
    [(0, 0.0), (9, 2.2), (25, 6.0), (50, 12.0), (51, 12.1), (100, 35.4), (101, 35.5), (152, 57.4)],
)
def test_aqi_de_la_epa_se_devuelve_a_microgramos(aqi, ugm3):
    # Tabla de la EPA anterior a 2024, la que usa WAQI: validada contra SINCA el 12/12/2026 (± 0,5 µg/m³)
    assert mp25_desde_aqi(aqi, TRAMOS) == ugm3


def test_aqi_fuera_de_la_tabla_se_rechaza():
    with pytest.raises(ValueError):
        mp25_desde_aqi(-1, TRAMOS)


@pytest.mark.parametrize(
    ("hora", "dia"),
    [
        (datetime(2026, 12, 11, 23, tzinfo=CHILE), date(2026, 12, 11)),
        (datetime(2026, 12, 12, 0, tzinfo=CHILE), date(2026, 12, 11)),
        (datetime(2026, 12, 12, 1, tzinfo=CHILE), date(2026, 12, 11)),
        (datetime(2026, 12, 12, 2, tzinfo=CHILE), None),
        (datetime(2026, 12, 11, 22, tzinfo=CHILE), None),
        (datetime(2026, 12, 12, 12, tzinfo=CHILE), None),
    ],
)
def test_solo_la_lectura_cerca_de_medianoche_es_el_promedio_del_dia(hora, dia):
    assert dia_de_lectura_24h(hora, tolerancia_horas=1) == dia


@pytest.fixture
def sesion():
    motor = create_engine("sqlite://")
    Base.metadata.create_all(motor)
    with Session(motor) as sesion:
        sesion.add(Zona(id=1, nombre="Concepción"))
        for nombre in PARAMETROS["descarga"]["waqi"]["estaciones"]:
            sesion.add(Estacion(nombre=nombre, comuna="Concepción", zona_id=1, fuente=FuenteEstacion.SINCA))
        sesion.commit()
        yield sesion
    motor.dispose()


def _respuesta(aqi: int, iso: str) -> dict:
    return {"status": "ok", "data": {"iaqi": {"pm25": {"v": aqi}}, "time": {"iso": iso}}}


def _mediciones(sesion):
    return {
        (m.estacion_id, m.fecha_hora.replace(tzinfo=UTC), m.valor, m.calidad)
        for m in sesion.scalars(select(Medicion).where(Medicion.tipo == TipoMedicion.MP25))
    }


def test_la_lectura_de_las_23_queda_como_promedio_diario_no_validado(sesion):
    urls = []

    def leer(url, timeout):
        urls.append(url)
        return _respuesta(50, "2026-12-11T23:00:00-03:00")

    resumen = correr_waqi(sesion, PARAMETROS, "token-de-prueba", leer=leer)

    assert resumen.guardadas == len(PARAMETROS["descarga"]["waqi"]["estaciones"]) and not resumen.fallidas
    assert all("token=token-de-prueba" in u for u in urls)
    medianoche_local_en_utc = datetime(2026, 12, 11, 3, tzinfo=UTC)
    assert {(f, v, c) for _, f, v, c in _mediciones(sesion)} == {
        (medianoche_local_en_utc, 12.0, CalidadDato.NO_VALIDADO)
    }


def test_fuera_de_medianoche_no_guarda_nada(sesion):
    lectura = _respuesta(50, "2026-12-12T05:00:00-03:00")
    resumen = correr_waqi(sesion, PARAMETROS, "t", leer=lambda *_: lectura)
    assert resumen.guardadas == 0 and resumen.fuera_de_hora > 0 and not _mediciones(sesion)


def test_no_pisa_un_dato_de_sinca_ya_cargado(sesion):
    estacion = sesion.scalars(select(Estacion)).first()
    sesion.add(
        Medicion(
            estacion_id=estacion.id,
            fecha_hora=datetime(2026, 12, 11, 3, tzinfo=UTC),
            tipo=TipoMedicion.MP25,
            valor=30.0,
            unidad="µg/m³",
            origen=OrigenMedicion.OBSERVADO,
            calidad=CalidadDato.VALIDADO,
        )
    )
    sesion.commit()

    correr_waqi(sesion, PARAMETROS, "t", leer=lambda *_: _respuesta(50, "2026-12-11T23:00:00-03:00"))

    sinca = (estacion.id, datetime(2026, 12, 11, 3, tzinfo=UTC), 30.0, CalidadDato.VALIDADO)
    assert sinca in _mediciones(sesion)


def test_una_estacion_que_falla_no_detiene_a_las_demas_ni_muestra_el_token(sesion):
    def leer(url, timeout):
        if "@10690" in url:
            raise OSError("HTTP Error 500")
        return _respuesta(50, "2026-12-11T23:00:00-03:00")

    resumen = correr_waqi(sesion, PARAMETROS, "secreto", leer=leer)

    assert list(resumen.fallidas) == ["Kingston College"]
    assert resumen.guardadas == len(PARAMETROS["descarga"]["waqi"]["estaciones"]) - 1
    assert "secreto" not in resumen.texto()
