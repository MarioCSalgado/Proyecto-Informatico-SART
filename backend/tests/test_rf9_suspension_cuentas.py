"""Suspensión y reactivación manual de cuentas (RF-9, RF-16, RNF-S-4; pendientes #18, #67 y #70).

La cuenta suspendida conserva sus datos; suspender y reactivar quedan en la auditoría solo con el id, el rol y
el estado, sin nombre, correo ni motivo. Corre en SQLite en memoria.
"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from sart.configuracion import RAIZ_REPOSITORIO
from sart.db.cuentas import (
    asignar_centros,
    aviso_de_suspension,
    reactivar_cuenta,
    suspender_cuenta,
)
from sart.db.modelos import AceptacionFinalidad, Auditoria, Usuario
from sart.dominio.cuentas import ErrorEstadoCuenta, revisar_reactivacion, revisar_suspension
from sart.tareas.carga import cargar_catalogo

ESTABLECIMIENTOS = RAIZ_REPOSITORIO / "datos" / "prueba" / "crudos" / "establecimientos.csv"
AHORA = datetime(2026, 12, 6, 15, tzinfo=UTC)


# ---------------------------------------------------------------------------
# Reglas puras (sart.dominio.cuentas)
# ---------------------------------------------------------------------------
def test_rf9_no_se_suspende_la_propia_cuenta():
    with pytest.raises(ErrorEstadoCuenta, match="propia"):
        revisar_suspension(ya_suspendida=False, es_la_propia=True)


def test_rf9_no_se_suspende_dos_veces():
    with pytest.raises(ErrorEstadoCuenta, match="ya está suspendida"):
        revisar_suspension(ya_suspendida=True, es_la_propia=False)


def test_rf9_no_se_reactiva_una_cuenta_activa():
    with pytest.raises(ErrorEstadoCuenta, match="ya está activa"):
        revisar_reactivacion(ya_suspendida=False)


def test_rf9_casos_validos_no_lanzan_error():
    revisar_suspension(ya_suspendida=False, es_la_propia=False)
    revisar_reactivacion(ya_suspendida=True)


# ---------------------------------------------------------------------------
# Suspender y reactivar en la base (sart.db.cuentas)
# ---------------------------------------------------------------------------
@pytest.fixture
def cuentas(motor_memoria, crear_cuenta):
    """Un administrador, dos jefaturas y un subdirector, con el catálogo de centros de prueba cargado."""
    with Session(motor_memoria) as sesion:
        cargar_catalogo(sesion, ESTABLECIMIENTOS)
    return {
        "admin": crear_cuenta("admin@demo.sart", "administrador"),
        "jefatura": crear_cuenta("jefatura@demo.sart", "jefatura", nombre="Ana Pérez"),
        "otra_jefatura": crear_cuenta("otra@demo.sart", "jefatura"),
        "subdirector": crear_cuenta("sub@demo.sart", "subdirector"),
    }


def _auditoria(sesion, accion):
    return sesion.scalars(select(Auditoria).where(Auditoria.accion == accion)).all()


def test_rf9_suspender_conserva_la_cuenta_y_queda_en_la_auditoria(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        asignar_centros(sesion, jefatura, [100001], autor=admin)

        suspender_cuenta(sesion, jefatura, autor=admin, ahora=AHORA)

    with Session(motor_memoria) as sesion:
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        assert jefatura.activa is False
        assert jefatura.suspendida_en.replace(tzinfo=UTC) == AHORA
        # RF-9 (#18): conserva nombre, correo, centros y aceptación de §5.3
        assert (jefatura.nombre, jefatura.correo) == ("Ana Pérez", "jefatura@demo.sart")
        assert [c.codigo_deis for c in jefatura.centros] == [100001]
        assert sesion.scalars(select(AceptacionFinalidad)).all() != []

        [registro] = _auditoria(sesion, "suspender_cuenta")
        assert registro.autor_id == cuentas["admin"]
        assert registro.entidad_id == str(cuentas["jefatura"])
        assert registro.valor_anterior == {"estado": "activa"}
        assert registro.valor_nuevo == {"estado": "suspendida", "rol": "jefatura"}
        # RNF-S-4 y pendientes #67: sin nombre, correo ni motivo
        texto = f"{registro.valor_anterior} {registro.valor_nuevo} {registro.motivo}"
        assert "Ana" not in texto and "@" not in texto
        assert registro.motivo is None


def test_rf9_reactivar_devuelve_el_estado_activo_sin_tocar_clave_ni_centros(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        asignar_centros(sesion, jefatura, [100001], autor=admin)
        clave_antes = jefatura.hash_contrasena
        suspender_cuenta(sesion, jefatura, autor=admin, ahora=AHORA)

        reactivar_cuenta(sesion, jefatura, autor=admin)

    with Session(motor_memoria) as sesion:
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        assert jefatura.activa is True
        assert jefatura.suspendida_en is None
        assert jefatura.hash_contrasena == clave_antes
        assert [c.codigo_deis for c in jefatura.centros] == [100001]
        [registro] = _auditoria(sesion, "reactivar_cuenta")
        assert registro.valor_anterior == {"estado": "suspendida"}
        assert registro.valor_nuevo == {"estado": "activa", "rol": "jefatura"}


def test_rf9_el_administrador_no_se_suspende_a_si_mismo(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])

        with pytest.raises(ErrorEstadoCuenta):
            suspender_cuenta(sesion, admin, autor=admin)

    with Session(motor_memoria) as sesion:
        assert sesion.get(Usuario, cuentas["admin"]).activa is True
        assert _auditoria(sesion, "suspender_cuenta") == []


def test_rf9_suspender_dos_veces_no_cambia_la_fecha_ni_duplica_la_auditoria(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        suspender_cuenta(sesion, jefatura, autor=admin, ahora=AHORA)

        with pytest.raises(ErrorEstadoCuenta):
            suspender_cuenta(sesion, jefatura, autor=admin, ahora=datetime(2026, 12, 7, tzinfo=UTC))

    with Session(motor_memoria) as sesion:
        assert sesion.get(Usuario, cuentas["jefatura"]).suspendida_en.replace(tzinfo=UTC) == AHORA
        assert len(_auditoria(sesion, "suspender_cuenta")) == 1


def test_rf9_reactivar_una_cuenta_activa_da_error(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])
        jefatura = sesion.get(Usuario, cuentas["jefatura"])

        with pytest.raises(ErrorEstadoCuenta):
            reactivar_cuenta(sesion, jefatura, autor=admin)

    with Session(motor_memoria) as sesion:
        assert _auditoria(sesion, "reactivar_cuenta") == []


# ---------------------------------------------------------------------------
# Aviso de continuidad antes de suspender (pendientes #70)
# ---------------------------------------------------------------------------
def test_rf9_aviso_centros_que_quedan_sin_jefatura_activa(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        otra = sesion.get(Usuario, cuentas["otra_jefatura"])
        asignar_centros(sesion, jefatura, [100001, 100002], autor=admin)
        asignar_centros(sesion, otra, [100002], autor=admin)

        aviso = aviso_de_suspension(sesion, jefatura)

    # 100002 sigue cubierto por la otra jefatura; 100001 queda solo con el Subdirector
    assert aviso.centros_sin_jefatura == [100001]
    assert aviso.sin_subdirector is False


def test_rf9_aviso_no_cuenta_jefaturas_ya_suspendidas(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        admin = sesion.get(Usuario, cuentas["admin"])
        jefatura = sesion.get(Usuario, cuentas["jefatura"])
        otra = sesion.get(Usuario, cuentas["otra_jefatura"])
        asignar_centros(sesion, jefatura, [100002], autor=admin)
        asignar_centros(sesion, otra, [100002], autor=admin)
        suspender_cuenta(sesion, otra, autor=admin)

        assert aviso_de_suspension(sesion, jefatura).centros_sin_jefatura == [100002]


def test_rf9_aviso_al_suspender_al_unico_subdirector_activo(motor_memoria, cuentas):
    with Session(motor_memoria) as sesion:
        subdirector = sesion.get(Usuario, cuentas["subdirector"])

        aviso = aviso_de_suspension(sesion, subdirector)

    assert aviso.sin_subdirector is True
    assert aviso.centros_sin_jefatura == []


def test_rf9_sin_aviso_para_un_administrador(motor_memoria, cuentas, crear_cuenta):
    otro_admin = crear_cuenta("admin2@demo.sart", "administrador")
    with Session(motor_memoria) as sesion:
        aviso = aviso_de_suspension(sesion, sesion.get(Usuario, otro_admin))

    assert aviso.centros_sin_jefatura == [] and aviso.sin_subdirector is False
