"""Una cuenta suspendida no entra ni usa la sesión que tenía abierta (RF-9, RNF-S-1, TC-09; pendientes #69).

- Con la clave correcta recibe 403 «suspendida» y ninguna cookie; con la clave incorrecta, el mismo 401 de
  siempre, para no revelar el estado de una cuenta a quien no conoce su clave.
- El administrador suspendido recibe el 403 antes del código MFA, sin gastar intentos.
- Una sesión abierta deja de servir en la solicitud siguiente (401), también para confirmar un acuse (RF-15).
- Al reactivar, vuelve a entrar con la misma clave.
"""

from datetime import UTC, datetime, timedelta

import pyotp
import pytest
from conftest import CLAVE_DE_PRUEBA
from sqlalchemy.orm import Session

from sart.api.tokens import NOMBRE_COOKIE
from sart.db.cuentas import reactivar_cuenta, suspender_cuenta
from sart.db.mfa import confirmar_activacion, iniciar_activacion
from sart.db.modelos import Usuario

JEFATURA = "jefatura@demo.sart"
ADMIN = "admin@demo.sart"


def _entrar(cliente, correo=JEFATURA, clave=CLAVE_DE_PRUEBA, codigo=None):
    datos = {"correo": correo, "contrasena": clave}
    if codigo is not None:
        datos["codigo"] = codigo
    return cliente.post("/auth/sesion", json=datos)


def _suspender(motor, usuario_id):
    with Session(motor) as sesion:
        suspender_cuenta(sesion, sesion.get(Usuario, usuario_id))


def _reactivar(motor, usuario_id):
    with Session(motor) as sesion:
        reactivar_cuenta(sesion, sesion.get(Usuario, usuario_id))


@pytest.fixture
def jefatura(crear_cuenta):
    return crear_cuenta(JEFATURA, "jefatura")


def test_rf9_suspendida_con_clave_correcta_recibe_403_sin_cookie(cliente, jefatura, motor_memoria):
    _suspender(motor_memoria, jefatura)

    respuesta = _entrar(cliente)

    assert respuesta.status_code == 403
    assert "suspendida" in respuesta.json()["detail"]
    assert "set-cookie" not in respuesta.headers


def test_rf9_suspendida_con_clave_incorrecta_recibe_el_401_de_siempre(cliente, jefatura, motor_memoria):
    """No se revela que la cuenta existe ni que está suspendida a quien no conoce la clave."""
    _suspender(motor_memoria, jefatura)

    respuesta = _entrar(cliente, clave="otra clave cualquiera de prueba")

    assert respuesta.status_code == 401
    assert "suspendida" not in respuesta.json()["detail"]


def test_rf9_la_sesion_abierta_deja_de_servir_al_suspender(cliente, jefatura, motor_memoria):
    assert _entrar(cliente).status_code == 200
    assert cliente.get("/auth/yo").status_code == 200

    _suspender(motor_memoria, jefatura)

    assert cliente.get("/auth/yo").status_code == 401
    assert cliente.get("/centros/estado").status_code == 401


def test_rf9_rf15_la_cuenta_suspendida_no_confirma_acuses(cliente, jefatura, motor_memoria):
    """RF-15: el acuse exige una sesión válida; la de una cuenta suspendida ya no lo es."""
    assert _entrar(cliente).status_code == 200
    _suspender(motor_memoria, jefatura)

    assert cliente.post("/acuse/cualquier-token/confirmar").status_code == 401


def test_rf9_al_reactivar_vuelve_a_entrar_con_la_misma_clave(cliente, jefatura, motor_memoria):
    _suspender(motor_memoria, jefatura)
    assert _entrar(cliente).status_code == 403

    _reactivar(motor_memoria, jefatura)

    respuesta = _entrar(cliente)
    assert respuesta.status_code == 200
    assert respuesta.headers["set-cookie"].startswith(f"{NOMBRE_COOKIE}=")
    assert cliente.get("/auth/yo").status_code == 200


@pytest.fixture
def admin_con_mfa(crear_cuenta, motor_memoria):
    """Administrador con MFA activado (como en test_auth_mfa.py); devuelve su id y su secreto TOTP."""
    admin_id = crear_cuenta(ADMIN, "administrador")
    with Session(motor_memoria) as sesion:
        secreto, _ = iniciar_activacion(sesion, ADMIN, emisor="SART")
        hace_un_paso = datetime.now(UTC) - timedelta(seconds=30)
        confirmar_activacion(
            sesion, ADMIN, pyotp.TOTP(secreto).at(hace_un_paso), ahora=hace_un_paso, tolerancia=0
        )
    return admin_id, secreto


def test_rf9_administrador_suspendido_recibe_403_antes_del_mfa(cliente, admin_con_mfa, motor_memoria):
    admin_id, _ = admin_con_mfa
    _suspender(motor_memoria, admin_id)

    sin_codigo = _entrar(cliente, correo=ADMIN)
    con_codigo_malo = _entrar(cliente, correo=ADMIN, codigo="000000")

    assert sin_codigo.status_code == 403 and "suspendida" in sin_codigo.json()["detail"]
    assert con_codigo_malo.status_code == 403
    with Session(motor_memoria) as sesion:
        assert sesion.get(Usuario, admin_id).mfa_intentos_fallidos == 0  # no gastó intentos de MFA


def test_rf9_administrador_reactivado_vuelve_a_pedir_el_mfa(cliente, admin_con_mfa, motor_memoria):
    admin_id, secreto = admin_con_mfa
    _suspender(motor_memoria, admin_id)
    _reactivar(motor_memoria, admin_id)

    assert _entrar(cliente, correo=ADMIN).json() == {"mfa_requerido": True}
    assert _entrar(cliente, correo=ADMIN, codigo=pyotp.TOTP(secreto).now()).status_code == 200
