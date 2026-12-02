"""RF-9, RB-3 y RF-10: restablecer el cálculo sin perder la excepción manual ni el historial."""

import smtplib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from queue import Queue
from time import monotonic, sleep

import pytest
from sqlalchemy import event, func, select, text
from sqlalchemy.orm import Session
from test_tc17_rf9_configuracion import _autenticar, _crear_centro
from test_tc17_rf9_configuracion import motor_postgres_t7 as motor_postgres_t7

from sart.db.modelos import (
    Alerta,
    Auditoria,
    CentroSalud,
    ConsultaSemanal,
    Corrida,
    Pronostico,
    SemanaCarga,
    UmbralCentro,
    Usuario,
)
from sart.db.supuestos import ajustar_parametro
from sart.db.umbrales import fijar_umbral_manual, umbral_vigente
from sart.dominio.pronostico_semanal import PronosticoCentro, ResultadoPronostico
from sart.dominio.roles import Rol
from sart.dominio.semanas import semana_epidemiologica
from sart.dominio.valores import TipoAlerta
from sart.tareas import semanal
from sart.tareas.semanas_y_umbrales import (
    marcar_semanas,
    recalcular_umbrales,
    restablecer_calculo_automatico,
)

RUTA = "/administracion/umbrales/100001/restablecer-automatico"
CORTE = date(2026, 9, 27)


@pytest.fixture(autouse=True)
def sin_smtp(monkeypatch):
    def bloquear(*args, **kwargs):
        pytest.fail("SMTP real bloqueado en las pruebas de restablecimiento RF-9")

    monkeypatch.setattr(smtplib, "SMTP", bloquear)
    monkeypatch.setattr(smtplib, "SMTP_SSL", bloquear)


def _preparar(cliente, motor, *, semanas=60):
    centro = _crear_centro(motor)
    _autenticar(cliente, motor, Rol.ADMINISTRADOR)
    with Session(motor) as sesion:
        autor = sesion.scalars(select(Usuario)).one()
        manual = fijar_umbral_manual(sesion, centro, 70, 90, autor=autor, motivo="Excepción local")
        manual_id = manual.id
        # El origen manual no caduca por antigüedad.
        manual.creado_en = datetime(2015, 1, 1, tzinfo=UTC)
        for i in range(semanas):
            anio, semana = semana_epidemiologica(CORTE - timedelta(weeks=i))
            sesion.add(
                ConsultaSemanal(
                    centro_id=centro,
                    anio=anio,
                    semana=semana,
                    causa="ira_alta",
                    grupo_edad="de_15_a_64",
                    cantidad=100 + i,
                )
            )
        sesion.commit()
    return centro, manual_id


def _conteos(motor):
    with Session(motor) as sesion:
        return tuple(
            sesion.scalar(select(func.count()).select_from(m))
            for m in (UmbralCentro, Auditoria, SemanaCarga, Corrida)
        )


def test_rf9_restablece_con_parametros_vigentes_y_auditoria(cliente, motor_memoria):
    centro, anterior_id = _preparar(cliente, motor_memoria)
    with Session(motor_memoria) as sesion:
        autor = sesion.scalars(select(Usuario)).one()
        ajustar_parametro(sesion, "umbrales.anios_umbral", 1, autor=autor, motivo="Ventana vigente")
        ajustar_parametro(sesion, "umbrales.cuantil_atencion", 0.5, autor=autor, motivo="Cuantil vigente")
    respuesta = cliente.post(RUTA, json={"motivo": "  Fin de la excepción  "})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["centro"]["codigo_deis"] == 100001
    assert datos["umbral"] == {
        "umbral_atencion": 125.5,
        "umbral_alerta": 145.9,
        "origen": "calculado",
        "anios_usados": "2025-SE41 a 2026-SE39 (52 semanas)",
    }
    with Session(motor_memoria) as sesion:
        anterior = sesion.get(UmbralCentro, anterior_id)
        nuevo = umbral_vigente(sesion, centro)
        assert not anterior.vigente and anterior.origen.value == "manual"
        assert (anterior.umbral_atencion, anterior.umbral_alerta) == (70, 90)
        assert nuevo.id != anterior_id and nuevo.autor_id is not None
        cambio = sesion.scalars(select(Auditoria).where(Auditoria.accion == "recalculo_umbral")).one()
        assert cambio.autor_id == nuevo.autor_id and cambio.autor_rol == "administrador"
        assert cambio.motivo == "Fin de la excepción"
        assert cambio.valor_anterior == {"umbral_atencion": 70, "umbral_alerta": 90, "origen": "manual"}
        assert cambio.valor_nuevo["origen"] == "calculado"
        assert cambio.valor_nuevo["umbral_alerta"] == 145.9
        assert cambio.valor_nuevo["anios_usados"] == datos["umbral"]["anios_usados"]
        assert cambio.valor_nuevo["operacion"] == "restablecer_calculo_automatico"
        assert sesion.scalar(select(func.count()).select_from(Corrida)) == 0
    assert cliente.get("/administracion/historial").json()[0]["accion"] == "recalculo_umbral"
    antes = _conteos(motor_memoria)
    assert cliente.post(RUTA, json={"motivo": "Solicitud repetida"}).json() == datos
    assert _conteos(motor_memoria) == antes
    with Session(motor_memoria) as sesion:
        assert recalcular_umbrales(sesion)["guardados"] == 1  # vuelve a participar en RB-3


@pytest.mark.parametrize("rol", [None, Rol.JEFATURA, Rol.SUBDIRECTOR])
def test_rf9_restablecer_solo_administrador(cliente, motor_memoria, rol):
    _preparar(cliente, motor_memoria)
    cliente.cookies.clear()
    if rol is not None:
        _autenticar(cliente, motor_memoria, rol)
    antes = _conteos(motor_memoria)
    assert cliente.post(RUTA, json={"motivo": "Intento"}).status_code == (401 if rol is None else 403)
    assert _conteos(motor_memoria) == antes


@pytest.mark.parametrize(
    "datos", [{}, {"motivo": "  "}, {"motivo": 4}, {"motivo": "Intento", "origen": "calculado"}]
)
def test_rf9_entrada_invalida_no_modifica(cliente, motor_memoria, datos):
    _preparar(cliente, motor_memoria)
    antes = _conteos(motor_memoria)
    assert cliente.post(RUTA, json=datos).status_code == 422
    assert _conteos(motor_memoria) == antes


@pytest.mark.parametrize("semanas", [0, 51])
def test_rf9_sin_historia_conserva_manual_y_no_confirma_marcas(cliente, motor_memoria, semanas):
    centro, manual = _preparar(cliente, motor_memoria, semanas=semanas)
    antes = _conteos(motor_memoria)
    respuesta = cliente.post(RUTA, json={"motivo": "Restablecer"})
    assert respuesta.status_code == 409
    assert _conteos(motor_memoria) == antes
    with Session(motor_memoria) as sesion:
        assert umbral_vigente(sesion, centro).id == manual


def test_rf9_centro_inexistente_y_sin_umbral(cliente, motor_memoria):
    _crear_centro(motor_memoria)
    _autenticar(cliente, motor_memoria, Rol.ADMINISTRADOR)
    antes = _conteos(motor_memoria)
    assert cliente.post(RUTA.replace("100001", "999999"), json={"motivo": "Prueba"}).status_code == 404
    assert cliente.post(RUTA, json={"motivo": "Prueba"}).status_code == 409
    assert _conteos(motor_memoria) == antes


def test_rf9_fallo_de_auditoria_revierte_toda_la_operacion(cliente, motor_memoria):
    centro, manual = _preparar(cliente, motor_memoria)
    antes = _conteos(motor_memoria)

    def rechazar(mapper, conexion, registro):
        if registro.accion == "recalculo_umbral":
            raise RuntimeError("Fallo simulado de auditoría")

    event.listen(Auditoria, "before_insert", rechazar)
    try:
        with pytest.raises(RuntimeError, match="Fallo simulado"):
            cliente.post(RUTA, json={"motivo": "Prueba atómica"})
    finally:
        event.remove(Auditoria, "before_insert", rechazar)
    assert _conteos(motor_memoria) == antes
    with Session(motor_memoria) as sesion:
        assert umbral_vigente(sesion, centro).id == manual


def test_rf10_restablecer_no_reescribe_alerta_anterior(cliente, motor_memoria, monkeypatch):
    centro, manual = _preparar(cliente, motor_memoria)
    with Session(motor_memoria) as sesion:
        p = Pronostico(
            centro_id=centro,
            anio=2026,
            semana=39,
            valor=120,
            limite_inferior=110,
            limite_superior=130,
            version_modelo="prueba",
            fecha_corte=CORTE - timedelta(weeks=1),
            vigente=True,
            nivel="alerta",
            umbral_id=manual,
            k_margen=0.4,
            valor_con_margen=122.4,
        )
        sesion.add(p)
        sesion.flush()
        sesion.add(
            Alerta(
                tipo=TipoAlerta.DEMANDA,
                nivel="alerta",
                centro_id=centro,
                pronostico_id=p.id,
                fecha_emision=datetime(2026, 9, 28, tzinfo=UTC),
                mensaje="Alerta histórica",
            )
        )
        sesion.commit()
    # La primera corrida marca semanas, como ya lo hace la ingesta.
    with Session(motor_memoria) as sesion:
        marcar_semanas(sesion)
    antes = cliente.get("/alertas/historial").json()
    assert antes[0]["pronostico"]["umbral_alerta"] == 90
    assert cliente.post(RUTA, json={"motivo": "Volver al cálculo"}).status_code == 200
    assert cliente.get("/alertas/historial").json() == antes
    monkeypatch.setattr(semanal, "panel_desde_la_base", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        semanal,
        "pronosticar_semana",
        lambda *args, **kwargs: ResultadoPronostico([PronosticoCentro(centro, 170, 160, 180)]),
    )
    with Session(motor_memoria) as sesion:
        nueva = semanal.correr_semanal(sesion, fecha=date(2026, 10, 5))
        assert nueva.alertas == 1
    historial = cliente.get("/alertas/historial").json()
    assert len(historial) == 2
    assert next(f for f in historial if f["id"] == antes[0]["id"]) == antes[0]
    assert next(f for f in historial if f["id"] != antes[0]["id"])["pronostico"]["umbral_alerta"] == 153.1


def test_rb3_manual_antiguo_y_minimo_de_52_semanas(cliente, motor_memoria):
    centro, manual = _preparar(cliente, motor_memoria, semanas=52)
    with Session(motor_memoria) as sesion:
        assert recalcular_umbrales(sesion)["manuales_respetados"] == 1
        assert umbral_vigente(sesion, centro).id == manual
    assert cliente.post(RUTA, json={"motivo": "Fin de excepción antigua"}).status_code == 200
    with Session(motor_memoria) as sesion:
        assert umbral_vigente(sesion, centro).origen.value == "calculado"


def test_rb3_recalculo_conserva_descripcion_por_centro(cliente, motor_memoria):
    centro, _ = _preparar(cliente, motor_memoria, semanas=60)
    with Session(motor_memoria) as sesion:
        base = sesion.get(CentroSalud, centro)
        otro = CentroSalud(
            codigo_deis=100002,
            nombre="Otro centro",
            tipo=base.tipo,
            comuna=base.comuna,
            zona_id=base.zona_id,
            estacion_id=base.estacion_id,
        )
        sesion.add(otro)
        sesion.flush()
        otro_id = otro.id
        for i in range(52):
            anio, semana = semana_epidemiologica(CORTE - timedelta(weeks=i))
            sesion.add(
                ConsultaSemanal(
                    centro_id=otro_id,
                    anio=anio,
                    semana=semana,
                    causa="ira_alta",
                    grupo_edad="de_15_a_64",
                    cantidad=100 + i,
                )
            )
        sesion.commit()
    assert cliente.post(RUTA, json={"motivo": "Restablecer solo el primero"}).status_code == 200
    with Session(motor_memoria) as sesion:
        assert umbral_vigente(sesion, otro_id) is None  # no restablece ni calcula otros centros
        recalcular_umbrales(sesion)
        primero, segundo = umbral_vigente(sesion, centro), umbral_vigente(sesion, otro_id)
        assert primero.anios_usados.endswith("(60 semanas)")
        assert segundo.anios_usados.endswith("(52 semanas)")
        assert primero.anios_usados != segundo.anios_usados


@pytest.mark.integracion
def test_rf9_restablecer_en_postgresql(cliente, motor_postgres_t7):
    from sart.api.app import app
    from sart.api.dependencias import obtener_sesion_db

    motor = motor_postgres_t7  # fixture verifica sart_prueba_* y current_database antes de migrar
    anterior_override = app.dependency_overrides[obtener_sesion_db]

    def sesion_pg():
        with Session(motor) as sesion:
            yield sesion

    app.dependency_overrides[obtener_sesion_db] = sesion_pg
    try:
        centro, anterior = _preparar(cliente, motor)
        assert cliente.post(RUTA, json={"motivo": "Restablecer PG"}).status_code == 200
        antes = _conteos(motor)
        assert cliente.post(RUTA, json={"motivo": "Repetir PG"}).status_code == 200
        assert _conteos(motor) == antes
        with Session(motor) as sesion:
            assert not sesion.get(UmbralCentro, anterior).vigente
            assert umbral_vigente(sesion, centro).origen.value == "calculado"
            assert sesion.scalar(select(func.count()).select_from(Corrida)) == 0
    finally:
        app.dependency_overrides[obtener_sesion_db] = anterior_override


@pytest.mark.integracion
@pytest.mark.parametrize("segunda_operacion", ["restablecimiento", "edicion_manual", "recalculo"])
def test_rf9_restablecimiento_concurrente(cliente, motor_postgres_t7, segunda_operacion):
    motor = motor_postgres_t7
    centro, _ = _preparar(cliente, motor)
    pid_segunda = Queue()

    def segunda_escritura():
        with Session(motor) as sesion:
            sesion.execute(text("SET LOCAL lock_timeout = '10s'"))
            pid_segunda.put(sesion.scalar(text("SELECT pg_backend_pid()")))
            autor = sesion.scalars(select(Usuario)).one()
            if segunda_operacion == "edicion_manual":
                fijar_umbral_manual(sesion, centro, 200, 300, autor=autor, motivo="Edición concurrente")
            elif segunda_operacion == "recalculo":
                recalcular_umbrales(sesion)
            else:
                restablecer_calculo_automatico(sesion, centro, autor=autor, motivo="Repetición concurrente")

    with ThreadPoolExecutor(max_workers=1) as ejecutor, Session(motor) as primera:
        pid_primera = primera.scalar(text("SELECT pg_backend_pid()"))
        autor = primera.scalars(select(Usuario)).one()
        segunda = None

        def esperar_segunda(sesion):
            nonlocal segunda
            segunda = ejecutor.submit(segunda_escritura)
            pid = pid_segunda.get(timeout=5)
            limite = monotonic() + 5
            with motor.connect() as observador:
                while monotonic() < limite:
                    if observador.scalar(
                        text("SELECT :primera = ANY(pg_blocking_pids(:segunda))"),
                        {"primera": pid_primera, "segunda": pid},
                    ):
                        return
                    sleep(0.01)
            pytest.fail("La segunda escritura no esperó al restablecimiento.")

        event.listen(primera, "before_commit", esperar_segunda, once=True)
        restablecer_calculo_automatico(primera, centro, autor=autor, motivo="Primer restablecimiento")
        assert segunda is not None
        segunda.result(timeout=10)
    with Session(motor) as sesion:
        assert (
            sesion.scalar(
                select(func.count()).select_from(Auditoria).where(Auditoria.accion == "recalculo_umbral")
            )
            == (2 if segunda_operacion == "recalculo" else 1)
        )
        assert umbral_vigente(sesion, centro).origen.value == (
            "manual" if segunda_operacion == "edicion_manual" else "calculado"
        )
