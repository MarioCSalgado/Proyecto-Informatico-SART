"""RF-8, TC-18, RNF-S-5: el boletín se redacta con Claude Haiku 5.5 (decisión de la entrega, pendientes #63).

Sin red: el cliente de Anthropic se reemplaza por uno falso. El LLM solo recibe el texto de ``prompt_boletin``
(cifras agregadas) y, si falla, se niega o devuelve algo vacío, sale la plantilla con las mismas cifras.
"""

from types import SimpleNamespace

import pytest

from sart.dominio.boletin import FilaBoletin, redactar_boletin
from sart.parametros import cargar_parametros
from sart.tareas.redactor_llm import ErrorRedactor, crear_redactor, redactor_desde_configuracion

FILAS = [FilaBoletin(centro="Centro de prueba 01", nivel="alerta", pronostico=820, limite_superior=900,
                     profesionales=3)]


class ClienteFalso:
    def __init__(self, respuesta):
        self.respuesta, self.pedidos = respuesta, []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **pedido):
        self.pedidos.append(pedido)
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta


def _respuesta(texto, stop_reason="end_turn"):
    return SimpleNamespace(stop_reason=stop_reason, content=[
        SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=texto)])


def test_tc18_usa_el_modelo_y_el_limite_del_yaml_y_solo_manda_el_prompt():
    cliente = ClienteFalso(_respuesta("Boletín"))
    config = cargar_parametros()["boletin"]["llm"]
    redactor = crear_redactor(config, cliente=cliente)

    assert redactor("cifras agregadas") == "Boletín"
    pedido = cliente.pedidos[0]
    assert pedido["model"] == config["modelo"] == "claude-haiku-5-5"
    assert pedido["max_tokens"] == config["max_tokens"]
    assert pedido["messages"] == [{"role": "user", "content": "cifras agregadas"}]


def test_tc18_una_negativa_del_modelo_es_un_error():
    cliente = ClienteFalso(_respuesta("", "refusal"))
    redactor = crear_redactor(cargar_parametros()["boletin"]["llm"], cliente=cliente)
    with pytest.raises(ErrorRedactor):
        redactor("cifras")


def test_tc18_sin_clave_de_api_no_hay_redactor(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert redactor_desde_configuracion(cargar_parametros(), clave=None) is None


def test_tc18_con_llm_desactivado_en_el_yaml_no_hay_redactor():
    parametros = cargar_parametros()
    parametros = {**parametros, "boletin": {"llm": None}}
    assert redactor_desde_configuracion(parametros, clave="clave-de-prueba") is None


@pytest.mark.parametrize("falla", [ErrorRedactor("negativa"), ConnectionError("sin red"), ""])
def test_tc18_si_el_llm_falla_sale_la_plantilla(falla):
    def redactor(_prompt):
        if isinstance(falla, Exception):
            raise falla
        return falla

    texto, origen = redactar_boletin(2026, 40, FILAS, redactor=redactor, cuentas=[])
    assert origen == "plantilla" and "820" in texto
