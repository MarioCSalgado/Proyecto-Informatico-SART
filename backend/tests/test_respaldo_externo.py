
import base64
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from sart.tareas import respaldo_externo as externo


@pytest.fixture
def clave(monkeypatch):
    valor = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    monkeypatch.setattr(
        externo,
        "obtener_configuracion",
        lambda: SimpleNamespace(respaldo_encryption_key=valor),
    )


def test_cifrar_y_descifrar_recupera_el_archivo(tmp_path, clave):
    original = tmp_path / "original.dump"
    cifrado = tmp_path / "original.dump.enc"
    recuperado = tmp_path / "recuperado.dump"

    contenido = b"Contenido de prueba del respaldo SART." * 100
    original.write_bytes(contenido)

    externo.cifrar_archivo(original, cifrado)
    externo.descifrar_archivo(cifrado, recuperado)

    assert cifrado.read_bytes() != original.read_bytes()
    assert recuperado.read_bytes() == contenido


def test_dos_cifrados_del_mismo_archivo_son_distintos(tmp_path, clave):
    original = tmp_path / "original.dump"
    primero = tmp_path / "primero.enc"
    segundo = tmp_path / "segundo.enc"

    original.write_bytes(b"mismo contenido")
    externo.cifrar_archivo(original, primero)
    externo.cifrar_archivo(original, segundo)

    assert primero.read_bytes() != segundo.read_bytes()


def test_rechaza_una_clave_de_longitud_incorrecta(tmp_path, monkeypatch):
    monkeypatch.setattr(
        externo,
        "obtener_configuracion",
        lambda: SimpleNamespace(
            respaldo_encryption_key=base64.b64encode(b"clave corta").decode()
        ),
    )

    with pytest.raises(externo.ErrorRespaldoExterno):
        externo._clave_cifrado()


def test_rechaza_archivo_alterado(tmp_path, clave):
    original = tmp_path / "original.dump"
    cifrado = tmp_path / "original.enc"
    recuperado = tmp_path / "recuperado.dump"

    original.write_bytes(b"contenido que debe protegerse")
    externo.cifrar_archivo(original, cifrado)

    datos = bytearray(cifrado.read_bytes())
    datos[-1] ^= 1
    cifrado.write_bytes(datos)

    with pytest.raises(externo.ErrorRespaldoExterno):
        externo.descifrar_archivo(cifrado, recuperado)

    assert not recuperado.exists()


def test_rechaza_formato_desconocido(tmp_path, clave):
    cifrado = tmp_path / "invalido.enc"
    recuperado = tmp_path / "recuperado.dump"
    cifrado.write_bytes(b"archivo que no es un respaldo SART")

    with pytest.raises(externo.ErrorRespaldoExterno):
        externo.descifrar_archivo(cifrado, recuperado)


class ClienteR2Simulado:
    def __init__(self, objetos):
        self.objetos = objetos
        self.eliminados = []

    def get_paginator(self, operacion):
        assert operacion == "list_objects_v2"
        return self

    def paginate(self, **kwargs):
        return [{"Contents": self.objetos}]

    def delete_object(self, **kwargs):
        self.eliminados.append(kwargs["Key"])


def test_retencion_remota_conserva_los_mas_recientes(monkeypatch):
    objetos = [
        {
            "Key": f"sart/respaldos/respaldo_{dia:02d}.dump.enc",
            "LastModified": datetime(2026, 12, dia, tzinfo=UTC),
        }
        for dia in range(1, 18)
    ]
    cliente = ClienteR2Simulado(objetos)

    monkeypatch.setattr(
        externo,
        "_cliente_r2",
        lambda: (cliente, "sart-respaldos"),
    )

    eliminados = externo.podar_respaldos_remotos(conservar=14)

    assert len(eliminados) == 3
    assert len(cliente.eliminados) == 3
    assert all("respaldo_01" in clave or
               "respaldo_02" in clave or
               "respaldo_03" in clave
               for clave in eliminados)


def test_retencion_remota_no_elimina_si_hay_menos_respaldos(monkeypatch):
    objetos = [
        {
            "Key": "sart/respaldos/respaldo_01.dump.enc",
            "LastModified": datetime(2026, 12, 1, tzinfo=UTC),
        }
    ]
    cliente = ClienteR2Simulado(objetos)

    monkeypatch.setattr(
        externo,
        "_cliente_r2",
        lambda: (cliente, "sart-respaldos"),
    )

    eliminados = externo.podar_respaldos_remotos(conservar=14)

    assert eliminados == []
    assert cliente.eliminados == []


def test_retencion_remota_rechaza_cero_respaldos():
    with pytest.raises(ValueError, match="al menos un respaldo"):
        externo.podar_respaldos_remotos(conservar=0)
