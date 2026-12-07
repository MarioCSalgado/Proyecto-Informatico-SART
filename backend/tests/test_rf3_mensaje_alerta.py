"""Texto fijo de la alerta de demanda (RF-3, §5.1): dice de dónde sale el umbral (RB-3 o RF-9)."""

import pytest

from sart.dominio.alerta_demanda import mensaje_alerta_demanda

CIFRAS = dict(anio=2026, semana=45, pronostico=235.9, limite_inferior=159.5, limite_superior=312.3,
              umbral_atencion=200, umbral_alerta=250, k=0.4, valor_con_margen=254.1)


@pytest.mark.parametrize(
    ("nivel", "manual", "esperado"),
    [
        ("alerta", False, "sobre el umbral de alerta de 250 (percentil 90)."),
        ("atencion", False, "Supera el umbral de atención de 200 (percentil 75)."),
        # RF-9: un umbral corregido a mano no es un percentil (ensayo de la demo E5, 05/12)
        ("alerta", True, "sobre el umbral de alerta de 250 (fijado por el administrador)."),
        ("atencion", True, "Supera el umbral de atención de 200 (fijado por el administrador)."),
    ],
)
def test_el_mensaje_dice_el_origen_del_umbral(nivel, manual, esperado):
    texto = mensaje_alerta_demanda(nivel=nivel, umbral_manual=manual, **CIFRAS)

    assert texto.startswith(f"Nivel {'ALERTA' if nivel == 'alerta' else 'atención'} para la SE 45 de 2026: ")
    assert texto.endswith(esperado)
