"""Redactor del boletín con la API de Anthropic (RF-8, TC-18, RNF-S-5; entrega, pendientes #63).

Recibe solo el texto de ``prompt_boletin`` (cifras agregadas por centro, sin usuarios) y devuelve el texto
redactado. ``redactar_boletin`` revisa cifras y niveles y, ante cualquier falla, usa la plantilla.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

SISTEMA = (
    "Redactas boletines breves para jefaturas de servicios de urgencia en Chile. Usa solo las cifras que "
    "recibes, no cambies ningún nivel y no agregues recomendaciones clínicas."
)


class ErrorRedactor(RuntimeError):
    """El modelo no entregó un texto utilizable (negativa o respuesta sin texto)."""


def crear_redactor(config: dict[str, Any], *, cliente: Any = None) -> Callable[[str], str]:
    """``config``: ``boletin.llm`` del YAML (modelo y max_tokens). ``cliente``: Anthropic o uno falso."""
    if cliente is None:
        import anthropic

        cliente = anthropic.Anthropic()

    def redactar(prompt: str) -> str:
        respuesta = cliente.messages.create(
            model=config["modelo"],
            max_tokens=int(config["max_tokens"]),
            system=SISTEMA,
            messages=[{"role": "user", "content": prompt}],
        )
        if respuesta.stop_reason == "refusal":
            raise ErrorRedactor("El modelo se negó a redactar el boletín.")
        texto = "".join(b.text for b in respuesta.content if b.type == "text").strip()
        if not texto:
            raise ErrorRedactor("El modelo no devolvió texto.")
        return texto

    return redactar


def redactor_desde_configuracion(
    parametros: dict[str, Any], *, clave: str | None
) -> Callable[[str], str] | None:
    """Redactor si ``boletin.llm`` está configurado y hay clave de API; si no, ``None`` (plantilla)."""
    config = (parametros.get("boletin") or {}).get("llm")
    if not config or not clave:
        return None
    import anthropic

    return crear_redactor(config, cliente=anthropic.Anthropic(api_key=clave))
