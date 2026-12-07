"""TC-09 (parte RF-9) y TC-16 en la API · Administración de cuentas y centros (RF-9, RF-16, RNF-S-2, RNF-S-4).

Solo el administrador (que siempre entra con MFA) lista, crea, da de baja y asigna centros. La jefatura y el
subdirector reciben 403 y sin sesión 401: 0 accesos indebidos. La sesión del administrador se arma con el
token directamente (el MFA ya está probado en ``test_auth_mfa.py``).
"""

from datetime import timedelta

import pytest
from conftest import SECRETO_DE_PRUEBA
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sart.api.tokens import NOMBRE_COOKIE, emitir_token
from sart.configuracion import RAIZ_REPOSITORIO
from sart.db.modelos import AceptacionFinalidad, Auditoria, Usuario
from sart.dominio.roles import Rol
from sart.parametros import cargar_parametros
from sart.tareas.carga import cargar_catalogo

ESTABLECIMIENTOS = RAIZ_REPOSITORIO / "datos" / "prueba" / "crudos" / "establecimientos.csv"
CLAVE = "una clave suficientemente larga"
RUTAS = [
    ("get", "/administracion/usuarios"),
    ("post", "/administracion/usuarios"),
    ("put", "/administracion/usuarios/1/centros"),
    ("delete", "/administracion/usuarios/1"),
    # Suspensión y reactivación (RF-9, pendientes #67)
    ("get", "/administracion/usuarios/1/aviso-suspension"),
    ("post", "/administracion/usuarios/1/suspension"),
    ("delete", "/administracion/usuarios/1/suspension"),
]


@pytest.fixture
def catalogo(motor_memoria):
    with Session(motor_memoria) as sesion:
        cargar_catalogo(sesion, ESTABLECIMIENTOS)


def _como(cliente, usuario_id: int, rol: Rol):
    token = emitir_token(
        usuario_id=usuario_id, rol=rol, secreto=SECRETO_DE_PRUEBA, duracion=timedelta(hours=1)
    )
    cliente.cookies.set(NOMBRE_COOKIE, token)
    return cliente


@pytest.fixture
def admin(cliente, crear_cuenta, catalogo):
    return _como(cliente, crear_cuenta("admin@demo.sart", "administrador"), Rol.ADMINISTRADOR)


def _alta(**cambios) -> dict:
    datos = {
        "nombre": "Ana Pérez",
        "correo": "ana@demo.sart",
        "rol": "jefatura",
        "contrasena": CLAVE,
        "acepta_finalidad": True,
        "version_texto": cargar_parametros()["cuentas"]["version_texto_finalidad"],
    }
    return {**datos, **cambios}


# ---------------------------------------------------------------------------
# TC-09: 0 accesos indebidos
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(("metodo", "ruta"), RUTAS)
def test_tc09_rf9_sin_sesion_401(cliente, metodo, ruta):
    assert cliente.request(metodo, ruta, json={}).status_code == 401


@pytest.mark.parametrize("rol", [Rol.JEFATURA, Rol.SUBDIRECTOR])
@pytest.mark.parametrize(("metodo", "ruta"), RUTAS)
def test_tc09_rf9_otro_rol_403(cliente, crear_cuenta, metodo, ruta, rol):
    _como(cliente, crear_cuenta(f"{rol.value}@demo.sart", rol.value), rol)

    assert cliente.request(metodo, ruta, json=_alta()).status_code == 403


# ---------------------------------------------------------------------------
# RF-16 por la API
# ---------------------------------------------------------------------------
def test_tc16_api_sin_aceptacion_no_crea_ni_guarda_nada(admin, motor_memoria):
    respuesta = admin.post("/administracion/usuarios", json=_alta(acepta_finalidad=False))

    assert respuesta.status_code == 422
    assert "finalidad" in respuesta.json()["detail"]
    with Session(motor_memoria) as sesion:
        assert sesion.scalar(select(func.count()).select_from(Usuario)) == 1  # solo el administrador
        assert sesion.scalar(select(Usuario).where(Usuario.correo == "ana@demo.sart")) is None


def test_tc16_api_version_antigua_no_crea(admin):
    assert admin.post("/administracion/usuarios", json=_alta(version_texto="1999-1")).status_code == 422


def test_rf16_alta_con_centros_y_auditoria_sin_datos_personales(admin, motor_memoria):
    respuesta = admin.post("/administracion/usuarios", json=_alta(centros=[100001]))

    assert respuesta.status_code == 201
    cuenta = respuesta.json()
    assert cuenta["correo"] == "ana@demo.sart"
    assert [c["codigo_deis"] for c in cuenta["centros"]] == [100001]
    assert "contrasena" not in cuenta and "hash_contrasena" not in cuenta
    with Session(motor_memoria) as sesion:
        registro = sesion.scalar(
            select(Auditoria).where(
                Auditoria.accion == "crear_cuenta", Auditoria.entidad_id == str(cuenta["id"])
            )
        )
        assert registro.autor_rol == "administrador"
        assert "ana" not in str(registro.valor_nuevo).lower()


def test_rf16_correo_repetido_409(admin):
    assert admin.post("/administracion/usuarios", json=_alta()).status_code == 201
    assert admin.post("/administracion/usuarios", json=_alta(correo="ANA@demo.sart")).status_code == 409


def test_rf9_lista_las_cuentas_con_sus_centros(admin):
    admin.post("/administracion/usuarios", json=_alta(centros=[100002, 100001]))

    cuentas = admin.get("/administracion/usuarios").json()

    assert [c["correo"] for c in cuentas] == ["admin@demo.sart", "ana@demo.sart"]
    assert [c["codigo_deis"] for c in cuentas[1]["centros"]] == [100001, 100002]
    assert cuentas[0]["mfa_activo"] is False


# ---------------------------------------------------------------------------
# RF-9: centros asignados
# ---------------------------------------------------------------------------
def test_rf9_reemplaza_los_centros_y_queda_en_la_auditoria(admin, motor_memoria):
    id_ana = admin.post("/administracion/usuarios", json=_alta(centros=[100001])).json()["id"]

    respuesta = admin.put(f"/administracion/usuarios/{id_ana}/centros", json={"centros": [100002, 100003]})

    assert respuesta.status_code == 200
    assert [c["codigo_deis"] for c in respuesta.json()["centros"]] == [100002, 100003]
    with Session(motor_memoria) as sesion:
        registro = sesion.scalar(select(Auditoria).where(Auditoria.accion == "asignar_centros"))
        assert registro.valor_anterior == [100001]
        assert registro.valor_nuevo == [100002, 100003]


def test_rf9_centro_inexistente_422_sin_cambios(admin):
    id_ana = admin.post("/administracion/usuarios", json=_alta(centros=[100001])).json()["id"]

    assert (
        admin.put(f"/administracion/usuarios/{id_ana}/centros", json={"centros": [999999]}).status_code == 422
    )
    assert admin.get("/administracion/usuarios").json()[1]["centros"][0]["codigo_deis"] == 100001


def test_rf9_cuenta_inexistente_404(admin):
    assert admin.put("/administracion/usuarios/999/centros", json={"centros": []}).status_code == 404
    assert admin.delete("/administracion/usuarios/999").status_code == 404


# ---------------------------------------------------------------------------
# RF-16 E2: baja
# ---------------------------------------------------------------------------
def test_rf16_e2_baja_borra_contacto_y_deja_auditoria_sin_datos_personales(admin, motor_memoria):
    id_ana = admin.post("/administracion/usuarios", json=_alta(centros=[100001])).json()["id"]

    assert admin.delete(f"/administracion/usuarios/{id_ana}").status_code == 204

    with Session(motor_memoria) as sesion:
        assert sesion.get(Usuario, id_ana) is None
        assert sesion.scalar(select(func.count()).select_from(AceptacionFinalidad)) == 1  # la del admin
        registro = sesion.scalar(select(Auditoria).where(Auditoria.accion == "baja_cuenta"))
        assert registro.entidad_id == str(id_ana)
        assert "ana" not in f"{registro.valor_anterior}{registro.valor_nuevo}".lower()


def test_rf16_e2_el_administrador_no_se_da_de_baja_a_si_mismo(admin):
    id_admin = admin.get("/administracion/usuarios").json()[0]["id"]

    assert admin.delete(f"/administracion/usuarios/{id_admin}").status_code == 409


# ---------------------------------------------------------------------------
# RF-9: suspensión y reactivación (pendientes #67 y #70)
# ---------------------------------------------------------------------------
def _cuenta(cliente, cuenta_id):
    return next(c for c in cliente.get("/administracion/usuarios").json() if c["id"] == cuenta_id)


def test_rf9_la_lista_muestra_el_estado_de_cada_cuenta(admin):
    id_ana = admin.post("/administracion/usuarios", json=_alta()).json()["id"]

    cuenta = _cuenta(admin, id_ana)

    assert cuenta["estado"] == "activa" and cuenta["suspendida_en"] is None


def test_rf9_suspender_y_reactivar_por_la_api(admin, motor_memoria):
    id_ana = admin.post("/administracion/usuarios", json=_alta(centros=[100001])).json()["id"]

    suspendida = admin.post(f"/administracion/usuarios/{id_ana}/suspension")
    assert suspendida.status_code == 200
    assert suspendida.json()["estado"] == "suspendida" and suspendida.json()["suspendida_en"] is not None
    assert _cuenta(admin, id_ana)["estado"] == "suspendida"
    assert [c["codigo_deis"] for c in _cuenta(admin, id_ana)["centros"]] == [100001]  # conserva sus centros

    reactivada = admin.delete(f"/administracion/usuarios/{id_ana}/suspension")
    assert reactivada.status_code == 200
    assert reactivada.json()["estado"] == "activa" and reactivada.json()["suspendida_en"] is None

    with Session(motor_memoria) as sesion:
        acciones = sesion.scalars(
            select(Auditoria.accion).where(Auditoria.entidad_id == str(id_ana)).order_by(Auditoria.id)
        ).all()
    assert acciones[-2:] == ["suspender_cuenta", "reactivar_cuenta"]


def test_rf9_suspender_dos_veces_o_reactivar_una_activa_da_409(admin):
    id_ana = admin.post("/administracion/usuarios", json=_alta()).json()["id"]

    assert admin.delete(f"/administracion/usuarios/{id_ana}/suspension").status_code == 409
    assert admin.post(f"/administracion/usuarios/{id_ana}/suspension").status_code == 200
    repetida = admin.post(f"/administracion/usuarios/{id_ana}/suspension")
    assert repetida.status_code == 409 and "ya está suspendida" in repetida.json()["detail"]


def test_rf9_el_administrador_no_se_suspende_a_si_mismo(admin):
    id_admin = admin.get("/administracion/usuarios").json()[0]["id"]

    respuesta = admin.post(f"/administracion/usuarios/{id_admin}/suspension")

    assert respuesta.status_code == 409 and "propia" in respuesta.json()["detail"]
    assert _cuenta(admin, id_admin)["estado"] == "activa"


def test_rf9_suspension_de_cuenta_inexistente_404(admin):
    assert admin.post("/administracion/usuarios/999/suspension").status_code == 404
    assert admin.delete("/administracion/usuarios/999/suspension").status_code == 404
    assert admin.get("/administracion/usuarios/999/aviso-suspension").status_code == 404


def test_rf9_aviso_de_suspension_con_los_centros_que_quedan_sin_jefatura(admin):
    id_ana = admin.post("/administracion/usuarios", json=_alta(centros=[100001, 100002])).json()["id"]
    admin.post("/administracion/usuarios", json=_alta(correo="otra@demo.sart", centros=[100002]))

    aviso = admin.get(f"/administracion/usuarios/{id_ana}/aviso-suspension")

    assert aviso.status_code == 200
    assert [c["codigo_deis"] for c in aviso.json()["centros_sin_jefatura"]] == [100001]
    assert aviso.json()["centros_sin_jefatura"][0]["nombre"]
    assert aviso.json()["sin_subdirector"] is False


def test_rf9_aviso_al_suspender_al_unico_subdirector(admin):
    id_sub = admin.post(
        "/administracion/usuarios", json=_alta(correo="sub@demo.sart", rol="subdirector")
    ).json()["id"]

    aviso = admin.get(f"/administracion/usuarios/{id_sub}/aviso-suspension").json()

    assert aviso == {"centros_sin_jefatura": [], "sin_subdirector": True}
