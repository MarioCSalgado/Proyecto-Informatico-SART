"""Fecha simulada de la demo (SART_FECHA_DEMO, 05/12): la web y la corrida semanal usan el mismo «hoy».

El DEIS publica con atraso: para mostrar en vivo una alerta con datos reales se simula el lunes de la semana
pronosticada. Sin esto, la web marcaba «Pronóstico desactualizado» (RF-3 E2) justo después de la alerta.
Solo rige en local (COOKIE_SEGURA=false), como el código MFA de desarrollo (pendientes #49).
"""

from datetime import date

import pandas as pd

from sart.api.centros import fecha_de_hoy
from sart.parametros import cargar_parametros
from sart.tareas.semanal import _hoy

LUNES = date(2026, 11, 9)


def _hoy_real() -> date:
    return pd.Timestamp.now(tz=cargar_parametros()["zona_horaria"]).date()


def test_en_local_la_web_y_la_corrida_usan_la_fecha_simulada(monkeypatch):
    monkeypatch.setenv("SART_FECHA_DEMO", LUNES.isoformat())
    monkeypatch.setenv("COOKIE_SEGURA", "false")

    assert fecha_de_hoy(cargar_parametros()) == _hoy(cargar_parametros()) == LUNES


def test_con_cookie_segura_la_fecha_simulada_se_ignora(monkeypatch):
    monkeypatch.setenv("SART_FECHA_DEMO", LUNES.isoformat())
    monkeypatch.setenv("COOKIE_SEGURA", "true")

    assert fecha_de_hoy(cargar_parametros()) == _hoy(cargar_parametros()) == _hoy_real()


def test_salud_avisa_que_la_fecha_es_simulada(cliente, monkeypatch):
    monkeypatch.setenv("SART_FECHA_DEMO", LUNES.isoformat())  # «cliente» ya pone COOKIE_SEGURA=false

    respuesta = cliente.get("/salud").json()

    assert respuesta["componentes"]["fecha"] == "simulada: 2026-11-09 (solo local)"


def test_sin_la_variable_rige_el_dia_real(cliente, monkeypatch):
    monkeypatch.delenv("SART_FECHA_DEMO", raising=False)

    assert fecha_de_hoy(cargar_parametros()) == _hoy_real()
    assert cliente.get("/salud").json()["componentes"]["fecha"] == "ok"
