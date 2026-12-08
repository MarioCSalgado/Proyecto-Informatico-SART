"""Efecto del MP2,5 sobre las consultas, como lo calculaba el notebook (CI-1, RF-2; pendientes #58).

Ajusta la especificación ``con_pronostico`` (agrega el MP2,5 y la temperatura de la misma semana) con el
entrenamiento del sistema (años anteriores a ``anio_inicio_prueba``, sin los excluidos) y traduce cada
coeficiente a cambio porcentual por cada 10 µg/m³ o 10 °C, con IC 95 %. Es una asociación, no causal.

Con el panel del prototipo (27/10) reproduce el +3,0 % por cada 10 µg/m³ del notebook; con el panel corregido
(22/11) da +1,0 % (informe §2.3, §2.5, §8.3 y Anexo J).

Uso (desde backend/, con el venv):
    python ../herramientas/efecto_mp25.py      # panel del sistema que guarda comparar_modelos.py
    python ../herramientas/efecto_mp25.py ../datos/procesados/panel_semanal_2026-10-27.parquet otro.parquet
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from sart.configuracion import RAIZ_REPOSITORIO
from sart.dominio.modelo import ajustar, dividir, terminos_del_modelo, terminos_disponibles
from sart.parametros import cargar_parametros

PANEL_SISTEMA = RAIZ_REPOSITORIO / "datos" / "procesados" / "panel_sistema.parquet"
TERMINOS = ["mp25", "mp25_l1", "temp", "temp_l1"]


def cambio(coeficiente: float, delta: float = 10) -> float:
    """Cambio porcentual en las consultas esperadas cuando la variable sube ``delta`` unidades."""
    return 100 * (np.exp(delta * coeficiente) - 1)


def informar(ruta: Path, modelo: dict) -> None:
    panel = pd.read_parquet(ruta)
    hasta = panel["inicio_semana"].max()
    entrenamiento, _ = dividir(
        panel,
        anio_inicio_prueba=modelo["anio_inicio_prueba"],
        anios_excluidos=modelo["anios_excluidos"],
        min_semanas=modelo["min_semanas_historia"],
        hasta=hasta,
    )
    terminos = terminos_disponibles(entrenamiento, terminos_del_modelo("con_pronostico", modelo["armonicos"]))
    resultado = ajustar(entrenamiento, terminos)
    ic = resultado.conf_int()
    filas = int(resultado.nobs)
    print(f"\n== {ruta.name} (hasta {hasta.date()}, {filas:,} semanas-centro, φ = {resultado.scale:.2f})")
    for t in TERMINOS:
        if t in resultado.params:
            print(
                f"   {t:8s} {cambio(resultado.params[t]):+5.1f} % por cada 10"
                f"  IC 95 % [{cambio(ic.loc[t, 0]):+5.1f}, {cambio(ic.loc[t, 1]):+5.1f}]"
                f"  p = {resultado.pvalues[t]:.3g}"
            )
    # MP2,5 sostenido dos semanas (misma y anterior), de una semana limpia (10) a una mala (40): fig. 5
    pares = ["mp25", "mp25_l1"]
    b = resultado.params[pares].sum()
    ee = np.sqrt(resultado.cov_params().loc[pares, pares].to_numpy().sum())
    centro, inferior, superior = (cambio(x, 30) for x in (b, b - 1.96 * ee, b + 1.96 * ee))
    print(f"   10 → 40 µg/m³ dos semanas: {centro:+.1f} %  IC 95 % [{inferior:+.1f}, {superior:+.1f}]")


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("paneles", nargs="*", type=Path, default=[PANEL_SISTEMA])
    modelo = cargar_parametros()["modelo"]
    for ruta in argumentos.parse_args().paneles:
        informar(ruta, modelo)


if __name__ == "__main__":
    main()
