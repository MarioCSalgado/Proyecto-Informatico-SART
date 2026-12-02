"""Alternativas para anticipar los días de MP2,5 alto en Concepción (RF-4, TC-12, RNF-Q-4).

Criterio de TC-12: sensibilidad ≥ 0,50 en los días en que Kingston College promedia más de 50 µg/m³, con un
pronóstico hecho antes de ese día. Se comparan, sobre los mismos días de prueba (2024 al último dato de SINCA):

A. Open-Meteo histórico (análisis CAMS de cada hora, el mismo punto de Concepción). No son pronósticos guardados
   sino el análisis del modelo: es una cota optimista de lo que daría el pronóstico real.
B. Modelo propio: regresión logística de P(día > 50) con lo que se sabe la mañana anterior (SINCA con su atraso
   de publicación, ``descarga.sinca.retraso_dias``), el clima del día y la estación del año. Entrena 2014–2022,
   elige el corte de probabilidad en 2023 y se mide una vez en 2024 en adelante.
C. Persistencia: «mañana > 50 si el último día publicado superó 50».

Uso (desde backend/, con DATABASE_URL apuntando a una base con los datos reales):
    python ../herramientas/evaluar_mp25.py
Escribe ``docs/resultados/mp25_alternativas.md`` y guarda la descarga de Open-Meteo en ``datos/crudos/``.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import date, timedelta

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sqlalchemy.orm import Session

from sart.configuracion import RAIZ_REPOSITORIO
from sart.db.sesion import crear_motor
from sart.parametros import cargar_parametros
from sart.tareas.panel import leer_clima_diario, leer_mp25_diario

SALIDA = RAIZ_REPOSITORIO / "docs" / "resultados"
CACHE = RAIZ_REPOSITORIO / "datos" / "crudos" / "mp25_openmeteo_historico.json"
CACHE_METEO = RAIZ_REPOSITORIO / "datos" / "crudos" / "meteo_openmeteo_historico.json"
ARCHIVO = "https://archive-api.open-meteo.com/v1/archive"
SENSIBILIDAD_MINIMA = 0.50  # TC-12 (criterio de aceptación, no un supuesto del modelo)


def open_meteo_historico(parametros: dict, desde: date, hasta: date) -> pd.Series:
    """MP2,5 diario (promedio de las 24 horas locales) del análisis de Open-Meteo para el punto principal."""
    if not CACHE.exists():
        om = parametros["descarga"]["open_meteo"]
        url = (f"{om['pronostico_url']}?latitude={om['latitud']}&longitude={om['longitud']}&hourly=pm2_5"
               f"&start_date={desde}&end_date={hasta}&timezone={parametros['zona_horaria'].replace('/', '%2F')}")
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_bytes(urllib.request.urlopen(url, timeout=120).read())
    horas = json.loads(CACHE.read_text(encoding="utf-8"))["hourly"]
    s = pd.Series(horas["pm2_5"], index=pd.to_datetime(horas["time"]), dtype=float)
    diario = s.groupby(s.index.normalize()).agg(["mean", "count"])
    return diario.loc[diario["count"] == 24, "mean"]


def meteo_historica(parametros: dict, desde: date, hasta: date) -> pd.DataFrame:
    """Viento y altura de la capa de mezcla (reanálisis ERA5 de Open-Meteo): explican los episodios de leña."""
    if not CACHE_METEO.exists():
        om = parametros["descarga"]["open_meteo"]
        url = (f"{ARCHIVO}?latitude={om['latitud']}&longitude={om['longitud']}&start_date={desde}&end_date={hasta}"
               f"&hourly=boundary_layer_height,wind_speed_10m&timezone={parametros['zona_horaria'].replace('/', '%2F')}")
        CACHE_METEO.parent.mkdir(parents=True, exist_ok=True)
        CACHE_METEO.write_bytes(urllib.request.urlopen(url, timeout=300).read())
    horas = json.loads(CACHE_METEO.read_text(encoding="utf-8"))["hourly"]
    t = pd.DataFrame({"blh": horas["boundary_layer_height"], "viento": horas["wind_speed_10m"]},
                     index=pd.to_datetime(horas["time"]), dtype=float)
    dia = t.groupby(t.index.normalize())
    return pd.DataFrame({"blh_min": dia["blh"].min(), "viento_medio": dia["viento"].mean()})


def tabla_diaria(sesion: Session, parametros: dict) -> pd.DataFrame:
    zona = parametros["zona_horaria"]
    mp = leer_mp25_diario(sesion, zona)
    k = mp[mp["estacion"] == parametros["escenario"]["estacion_respaldo"]].set_index("fecha")["mp25"]
    clima = leer_clima_diario(sesion, zona).set_index("fecha")
    d = pd.DataFrame({"mp25": k}).join(clima, how="left").asfreq("D")
    d = d.join(meteo_historica(parametros, d.index.min().date(), d.index.max().date()), how="left")
    d["log_blh"] = np.log(d["blh_min"].clip(lower=10))
    atraso = int(parametros["descarga"]["sinca"]["retraso_dias"])
    # La mañana anterior al día t, lo último publicado de SINCA es t − 1 − atraso.
    ultimo = 1 + atraso
    for i in range(ultimo, ultimo + 7):
        d[f"mp_l{i}"] = d["mp25"].shift(i)
    d["mp_ult"] = d[f"mp_l{ultimo}"]
    d["max7"] = d[[f"mp_l{i}" for i in range(ultimo, ultimo + 7)]].max(axis=1)
    d["log_ult"] = np.log1p(d["mp_ult"])
    d["log_l4"], d["log_l5"] = np.log1p(d[f"mp_l{ultimo + 1}"]), np.log1p(d[f"mp_l{ultimo + 2}"])
    d["log_max7"] = np.log1p(d["max7"])
    dia = d.index.dayofyear.to_numpy()
    d["s1"], d["c1"] = np.sin(2 * np.pi * dia / 365.25), np.cos(2 * np.pi * dia / 365.25)
    d["frio_y_alto"] = d["log_max7"] * (10 - d["temp_min"]).clip(lower=0)  # noche fría tras días contaminados
    d["alto"] = (d["mp25"] > float(parametros["mp25_niveles"]["normal_hasta"])).astype(float)
    d.loc[d["mp25"].isna(), "alto"] = np.nan
    return d


def _c(x, d=2) -> str:
    return "—" if pd.isna(x) else f"{x:.{d}f}".replace(".", ",")


def metricas(alto: pd.Series, aviso: pd.Series) -> dict:
    ok = alto.notna() & aviso.notna()
    alto, aviso = alto[ok].astype(bool), aviso[ok].astype(bool)
    vp = int((alto & aviso).sum())
    return {"dias": int(ok.sum()), "dias_altos": int(alto.sum()), "avisos": int(aviso.sum()), "aciertos": vp,
            "sensibilidad": vp / alto.sum() if alto.sum() else np.nan,
            "precision": vp / aviso.sum() if aviso.sum() else np.nan}


def corte_para(prob: pd.Series, alto: pd.Series) -> float:
    """Corte de probabilidad con la mejor precisión entre los que dan sensibilidad ≥ 0,50 en la validación."""
    mejor = (0.5, -1.0)
    for c in np.arange(0.05, 0.95, 0.025):
        m = metricas(alto, prob > c)
        if m["sensibilidad"] >= SENSIBILIDAD_MINIMA and (m["precision"] or 0) > mejor[1]:
            mejor = (float(c), m["precision"] or 0)
    return mejor[0]


def main() -> None:
    import argparse

    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("--atraso", type=int, help="días de atraso de SINCA (por defecto, el del YAML)")
    analizador.add_argument("--salida", default="mp25_alternativas.md")
    args = analizador.parse_args()
    parametros = cargar_parametros()
    if args.atraso is not None:  # escenario: ¿qué pasaría con SINCA publicado con otro atraso?
        parametros["descarga"]["sinca"]["retraso_dias"] = args.atraso
    with Session(crear_motor()) as sesion:
        d = tabla_diaria(sesion, parametros)
    prueba = (d.index >= "2024-01-01") & d["alto"].notna()
    umbral = float(parametros["mp25_niveles"]["normal_hasta"])
    filas = []

    # A. Open-Meteo histórico: con el umbral de 50 y con un umbral propio elegido en 2023 (el modelo subestima)
    om = open_meteo_historico(parametros, date(2022, 8, 1), d.index.max().date())
    d["om"] = om.reindex(d.index)
    filas.append(("A. Open-Meteo histórico, umbral 50", metricas(d.loc[prueba, "alto"], d.loc[prueba, "om"] > umbral)))
    altos_om = d.loc[prueba & (d["alto"] == 1), ["mp25", "om"]].round(1)
    for corte_om in (35, 25):  # umbrales más bajos, por si el modelo subestima (solo informativo)
        filas.append((f"A. Open-Meteo histórico, umbral {corte_om}",
                      metricas(d.loc[prueba, "alto"], d.loc[prueba, "om"] > corte_om)))

    # B. Regresión logística con lo publicado a la mañana anterior. El corte se elige con validación cruzada
    # por año dentro de 2009–2023 (cada año se predice con un modelo entrenado sin él); la prueba es 2024 →.
    anios_cv = [a for a in range(2009, 2024) if a not in (2020, 2021)]
    for nombre, columnas in (
        ("B1. Logística: SINCA + estación del año", ["log_ult", "log_max7", "s1", "c1"]),
        ("B2. Logística: + temperatura y humedad", ["log_ult", "log_max7", "s1", "c1", "temp_min", "humedad"]),
        ("B3. Logística: + viento y capa de mezcla", ["log_ult", "log_max7", "s1", "c1", "temp_min", "humedad",
                                                       "log_blh", "viento_medio"]),
        ("B4. Logística: solo meteorología y estación", ["s1", "c1", "temp_min", "humedad", "log_blh",
                                                          "viento_medio"]),
        ("B5. Logística: cada día publicado + temperatura y humedad", ["log_ult", "log_l4", "log_l5", "log_max7",
                                                                       "s1", "c1", "temp_min", "humedad",
                                                                       "frio_y_alto"]),
    ):
        x = sm.add_constant(d[columnas])
        ok = x.notna().all(axis=1) & d["alto"].notna()
        fuera = pd.Series(np.nan, index=d.index)
        for anio in anios_cv:
            sin = ok & d.index.year.isin([a for a in anios_cv if a != anio])
            m = sm.Logit(d.loc[sin, "alto"], x[sin]).fit(disp=0)
            de = ok & (d.index.year == anio)
            fuera[de] = m.predict(x[de])
        en_cv = ok & d.index.year.isin(anios_cv)
        corte = corte_para(fuera[en_cv], d.loc[en_cv, "alto"])
        cv = metricas(d.loc[en_cv, "alto"], fuera[en_cv] > corte)
        final = sm.Logit(d.loc[en_cv, "alto"], x[en_cv]).fit(disp=0)
        prob = pd.Series(np.nan, index=d.index)
        prob[ok] = final.predict(x[ok])
        filas.append((f"{nombre} · validación cruzada 2009–2023 (corte {_c(corte, 3)})", cv))
        filas.append((f"{nombre} · prueba 2024 →", metricas(d.loc[prueba, "alto"], prob[prueba] > corte)))

    # C. Persistencia del último día publicado
    filas.append(("C. Persistencia del último día publicado",
                  metricas(d.loc[prueba, "alto"], d.loc[prueba, "mp_ult"] > umbral)))

    def c(x):
        return _c(x, 2)

    lineas = "\n".join(f"| {n} | {m['dias']} | {m['dias_altos']} | {m['avisos']} | {m['aciertos']} | "
                       f"{c(m['sensibilidad'])} | {c(m['precision'])} | {'sí' if (m['sensibilidad'] or 0) >= 0.5 else 'no'} |"
                       for n, m in filas)
    altos = d.loc[d["alto"] == 1].groupby(d.loc[d["alto"] == 1].index.year).size().to_dict()
    texto = f"""# MP2,5 alto en Concepción: alternativas al pronóstico de Open-Meteo (RF-4, TC-12)

Generado con `herramientas/evaluar_mp25.py` (no editar a mano; la conclusión está en `docs/pendientes_informe.md`).
Kingston College, días con promedio sobre {umbral:g} µg/m³; prueba desde el 2024-01-01 hasta el
{d.index.max().date()}. Los métodos B eligen su corte con validación cruzada por año en 2009–2023 (sin 2020 ni
2021), entrenan con esos años y se miden una vez en la prueba. La meteorología del día (temperatura, humedad,
viento y capa de mezcla) es la observada: equivale a un pronóstico del tiempo perfecto, así que B2 a B4 son
algo optimistas. SINCA
se publica con {parametros['descarga']['sinca']['retraso_dias']} días de atraso: la mañana anterior a cada día solo se
conoce hasta {1 + int(parametros['descarga']['sinca']['retraso_dias'])} días antes.

Días sobre 50 por año: {', '.join(f'{a}: {n}' for a, n in sorted(altos.items()))}.

Valor de Open-Meteo (análisis) en los días altos de la prueba (Kingston → Open-Meteo, µg/m³):
{'; '.join(f'{i.date()}: {r.mp25:g} → {r.om:g}' for i, r in altos_om.iterrows())}.

| Método | Días | Días altos | Avisos | Aciertos | Sensibilidad | Precisión | ¿Cumple TC-12? |
|---|---|---|---|---|---|---|---|
{lineas}

El método A usa el análisis de Open-Meteo, no pronósticos emitidos antes de cada día: sirve como cota superior
de lo que daría su pronóstico. Con tan pocos días altos en la prueba, cada acierto mueve mucho la sensibilidad.
"""
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / args.salida).write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
