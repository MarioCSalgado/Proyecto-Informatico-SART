"""Búsqueda de un modelo de demanda mejor que el GLM actual y que la semana anterior (CI-1, RF-2, RNF-Q-1, Q-2).

Mismas reglas que ``comparar_modelos.py``: mismas filas de prueba (2024 hasta la última semana completa), y todo
lo que se elige (hiperparámetros, peso del ensamble, margen k) se calibra entrenando hasta 2022 y validando en
2023. Cada candidato entrega un pronóstico y una desviación; la alerta es pronóstico + k·desviación > umbral.

Uso (desde backend/, con el extra «analisis»):
    python ../herramientas/explorar_modelos.py --panel ../datos/procesados/panel_sistema.parquet --hasta 2026-11-15
Escribe ``docs/resultados/exploracion_modelos.md`` y ``.csv``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from comparar_modelos import KS, PRECISION_MINIMA, umbrales_de  # noqa: E402

from sart.configuracion import RAIZ_REPOSITORIO  # noqa: E402
from sart.dominio.modelo import (  # noqa: E402
    ajustar,
    ajustar_binomial_negativa,
    dividir,
    elegir_k,
    evaluar_alertas,
    metricas,
    predecir,
    terminos_del_modelo,
    terminos_disponibles,
    variables,
)
from sart.parametros import cargar_parametros  # noqa: E402

SALIDA = RAIZ_REPOSITORIO / "docs" / "resultados"
Z = 1.6448536


def _con_extras(panel: pd.DataFrame) -> pd.DataFrame:
    """Variables que solo usan el pasado: tendencia corta, año anterior y su crecimiento."""
    p = panel.sort_values(["estab", "inicio_semana"]).copy()
    p["log_y_l52"] = np.log1p(p["y_l52"])
    p["crec_l1"] = np.log1p(p["y_l1"]) - np.log1p(p["y_l2"])
    g = p.groupby("estab")["y"]
    p["y_l3"] = g.shift(3)
    p["log_media4"] = np.log1p((p["y_l1"] + p["y_l2"] + p["y_l3"] + g.shift(4)) / 4)
    return p


# ---- candidatos: cada uno ajusta con (entrenamiento) y devuelve f(datos) -> DataFrame con pred y pred_sup ----

def glm(terminos):
    def ajustar_y_predecir(entr, datos, nivel):
        return predecir(ajustar(entr, terminos), datos, terminos, nivel)
    return ajustar_y_predecir


def binomial_negativa(terminos, alfa):
    def ajustar_y_predecir(entr, datos, nivel):
        return predecir(ajustar_binomial_negativa(entr, terminos, alfa), datos, terminos, nivel)
    return ajustar_y_predecir


def gbm(columnas, **hiper):
    """Gradient boosting con pérdida de Poisson; desviación = √(φ·μ) con φ estimado en el entrenamiento."""
    from sklearn.ensemble import HistGradientBoostingRegressor

    def ajustar_y_predecir(entr, datos, nivel):
        e = entr.dropna(subset=[*columnas, "y"])
        modelo = HistGradientBoostingRegressor(loss="poisson", random_state=0, categorical_features=[0], **hiper)
        modelo.fit(_matriz(e, columnas), e["y"])
        mu_e = modelo.predict(_matriz(e, columnas))
        phi = float(np.mean((e["y"] - mu_e) ** 2 / np.maximum(mu_e, 1)))
        d = datos.dropna(subset=columnas).copy()
        d["pred"] = modelo.predict(_matriz(d, columnas))
        d["pred_sup"] = d["pred"] + Z * np.sqrt(phi * d["pred"])
        d["pred_inf"] = (d["pred"] - Z * np.sqrt(phi * d["pred"])).clip(lower=0)
        return d
    return ajustar_y_predecir


def _matriz(d, columnas):
    x = d[columnas].copy()
    x["estab"] = x["estab"].astype("category").cat.codes
    return x.to_numpy(dtype=float)


def ensamble(a, b, peso):
    """Promedio ponderado de dos candidatos; la desviación es la del primero escalada al promedio."""
    def ajustar_y_predecir(entr, datos, nivel):
        da, db = a(entr, datos, nivel), b(entr, datos, nivel)
        comunes = da.index.intersection(db.index)
        d = da.loc[comunes].copy()
        mezcla = peso * da.loc[comunes, "pred"] + (1 - peso) * db.loc[comunes, "pred"]
        escala = mezcla / da.loc[comunes, "pred"]
        d["pred_sup"] = mezcla + (da.loc[comunes, "pred_sup"] - da.loc[comunes, "pred"]) * np.sqrt(escala)
        d["pred_inf"] = (2 * mezcla - d["pred_sup"]).clip(lower=0)
        d["pred"] = mezcla
        return d
    return ajustar_y_predecir


def semana_anterior(entr, datos, nivel):
    """Línea base como candidato: y_l1, con la dispersión de Poisson del entrenamiento para el margen."""
    d = datos.dropna(subset=["y_l1"]).copy()
    e = entr.dropna(subset=["y_l1", "y"])
    phi = float(np.mean((e["y"] - e["y_l1"]) ** 2 / np.maximum(e["y_l1"], 1)))
    d["pred"] = d["y_l1"].astype(float)
    d["pred_sup"] = d["pred"] + Z * np.sqrt(phi * d["pred"])
    d["pred_inf"] = (d["pred"] - Z * np.sqrt(phi * d["pred"])).clip(lower=0)
    return d


def candidatos(panel: pd.DataFrame, armonicos: int) -> dict:
    base = terminos_disponibles(panel, terminos_del_modelo("solo_rezagos", armonicos))
    extra = base + [t for t in ("log_y_l52", "crec_l1", "log_media4") if t in panel]
    estacion = [f"{t}{k}" for k in range(1, armonicos + 1) for t in ("s", "c")]
    columnas = ["estab", "semana", *estacion, "tendencia", "y_l1", "y_l2", "y_l3", "y_l52", "viral_l1",
                "mp25_l1", "temp_l1"]
    columnas = [c for c in columnas if c in panel]
    gbm_a = gbm(columnas, max_iter=300, learning_rate=0.05, max_leaf_nodes=31)
    return {
        "GLM quasi-Poisson (actual)": glm(base),
        "GLM + año anterior y tendencia corta": glm(extra),
        "Binomial Negativa + extras (α = 0,03)": binomial_negativa(extra, 0.03),
        "Gradient boosting Poisson": gbm_a,
        "Gradient boosting Poisson (más regularizado)": gbm(columnas, max_iter=200, learning_rate=0.05,
                                                            max_leaf_nodes=15, min_samples_leaf=40),
        "Ensamble GLM + semana anterior": None,   # el peso se calibra en 2023 (abajo)
        "Ensamble GLM + gradient boosting": None,
        "Línea base: semana anterior": semana_anterior,
    }, glm(base), gbm_a


def evaluar(nombre, f, entr_in, valid, entr, prueba, nivel):
    v = f(entr_in, valid, nivel)
    k, _ = elegir_k(v, KS, precision_minima=PRECISION_MINIMA, nivel_intervalo=nivel)
    p = f(entr, prueba, nivel)
    return p, k


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--panel", type=Path, required=True)
    a.add_argument("--hasta", required=True)
    args = a.parse_args()
    parametros = cargar_parametros()
    modelo = parametros["modelo"]
    nivel, desde = modelo["nivel_intervalo"], modelo["anio_inicio_prueba"]
    kw = {"anios_excluidos": modelo["anios_excluidos"], "min_semanas": modelo["min_semanas_historia"]}
    panel = _con_extras(pd.read_parquet(args.panel))

    entr_in, valid = dividir(panel, anio_inicio_prueba=desde - 1, hasta=pd.Timestamp(f"{desde - 1}-12-31"), **kw)
    valid = valid[valid["anio"] == desde - 1].merge(umbrales_de(entr_in, parametros), on="estab")
    entr, prueba = dividir(panel, anio_inicio_prueba=desde, hasta=pd.Timestamp(args.hasta), **kw)
    prueba = prueba.merge(umbrales_de(entr, parametros), on="estab")

    lista, f_glm, f_gbm = candidatos(panel, modelo["armonicos"])
    # pesos de los ensambles: el de menor WAPE en la validación 2023
    for nombre, (fa, fb) in {"Ensamble GLM + semana anterior": (f_glm, semana_anterior),
                             "Ensamble GLM + gradient boosting": (f_glm, f_gbm)}.items():
        mejores = []
        for w in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            v = ensamble(fa, fb, w)(entr_in, valid, nivel)
            mejores.append((metricas(v["y"], v["pred"])["WAPE_%"], w))
        peso = min(mejores)[1]
        lista[nombre] = ensamble(fa, fb, peso)
        lista[f"{nombre} (peso {peso:g})".replace(".", ",")] = lista.pop(nombre)

    resultados, predicciones = [], {}
    for nombre, f in lista.items():
        p, k = evaluar(nombre, f, entr_in, valid, entr, prueba, nivel)
        predicciones[nombre] = (p, k)
        print("listo:", nombre, "k =", k, flush=True)
    comunes = set.intersection(*(set(p.index) for p, _ in predicciones.values()))
    for nombre, (p, k) in predicciones.items():
        d = p.loc[sorted(comunes)]
        a_ = evaluar_alertas(d.assign(m=d["pred"] + k * (d["pred_sup"] - d["pred"]) / Z), "m")
        cobertura = float(((d["y"] >= d["pred_inf"]) & (d["y"] <= d["pred_sup"])).mean())
        resultados.append({"modelo": nombre, "k": k, "WAPE_%": metricas(d["y"], d["pred"])["WAPE_%"],
                           "precision": a_["precision"], "sensibilidad": a_["sensibilidad"], "F1": a_["F1"],
                           "alertas": a_["alertas_emitidas"], "cobertura_90": cobertura})
    tabla = pd.DataFrame(resultados).sort_values("WAPE_%")
    SALIDA.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(SALIDA / "exploracion_modelos.csv", index=False)

    def c(x, d=3):
        return "—" if pd.isna(x) else f"{x:.{d}f}".replace(".", ",")

    filas = "\n".join(
        f"| {r['modelo']} | {c(r['k'], 1)} | {c(r['WAPE_%'], 2)} % | {c(r['precision'])} | {c(r['sensibilidad'])} "
        f"| {c(r['F1'])} | {r['alertas']} | {c(r['cobertura_90'])} |" for r in tabla.to_dict("records"))
    ejemplo = next(iter(predicciones.values()))[0].loc[sorted(comunes)]
    (SALIDA / "exploracion_modelos.md").write_text(f"""# Exploración de modelos de demanda (CI-1, RF-2, RNF-Q-1, Q-2)

Generado con `herramientas/explorar_modelos.py` (no editar a mano; la conclusión está en
`docs/pendientes_informe.md`). Mismas {len(comunes)} semanas-centro de prueba para todos ({ejemplo['estab'].nunique()}
centros, del {ejemplo['inicio_semana'].min().date()} al {ejemplo['inicio_semana'].max().date()}). Hiperparámetros, pesos
y k se eligen entrenando hasta 2022 y validando en 2023; la prueba se mide una vez. k: el de mayor sensibilidad
con precisión ≥ {c(PRECISION_MINIMA, 2)} en la validación.

| Modelo | k | WAPE | Precisión | Sensibilidad | F1 | Alertas | Cobertura 90 % |
|---|---|---|---|---|---|---|---|
{filas}
""", encoding="utf-8")
    print(tabla.to_string(index=False))


if __name__ == "__main__":
    main()
