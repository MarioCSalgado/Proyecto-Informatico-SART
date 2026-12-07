"""RF-3/RF-9/RB-3: ciclo anual durable, sin activar la ingesta ni el planificador."""

import smtplib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from queue import Queue
from time import monotonic, sleep

import pytest
from alembic import command
from sqlalchemy import create_engine, event, func, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session
from test_migraciones import _config as config_migracion
from test_tc17_rf9_configuracion import _autenticar, _crear_centro
from test_tc17_rf9_configuracion import motor_postgres_t7 as motor_postgres_t7

from sart.db.modelos import (
    Alerta,
    Auditoria,
    CentroSalud,
    CicloAnualUmbrales,
    ConsultaSemanal,
    Corrida,
    Pronostico,
    SemanaCarga,
    UmbralCentro,
    Usuario,
)
from sart.db.supuestos import ajustar_parametro
from sart.db.umbrales import fijar_umbral_manual, guardar_umbrales_calculados, umbral_vigente
from sart.dominio.roles import Rol
from sart.dominio.semanas import semana_epidemiologica
from sart.dominio.valores import EstadoCicloUmbral, EstadoCorrida, TipoAlerta
from sart.tareas import ciclo_anual_umbrales as anual
from sart.tareas.semanas_y_umbrales import marcar_semanas, recalcular_umbrales, restablecer_calculo_automatico

CORTE = date(2026, 9, 27)
FECHA = date(2026, 10, 1)


@pytest.fixture(autouse=True)
def sin_smtp(monkeypatch):
    def bloquear(*args, **kwargs):
        pytest.fail("SMTP bloqueado en el control anual de RB-3")

    monkeypatch.setattr(smtplib, "SMTP", bloquear)
    monkeypatch.setattr(smtplib, "SMTP_SSL", bloquear)


@pytest.fixture(params=["sqlite", pytest.param("postgres", marks=pytest.mark.integracion)])
def motor_ciclo(request):
    return request.getfixturevalue("motor_memoria" if request.param == "sqlite" else "motor_postgres_t7")


def _preparar(motor, historias=(60,), manuales=()):
    primero = _crear_centro(motor)
    with Session(motor) as s:
        base = s.get(CentroSalud, primero)
        centros = [base]
        for i in range(1, len(historias)):
            centro = CentroSalud(
                codigo_deis=100001 + i,
                nombre=f"Centro {i}",
                tipo=base.tipo,
                comuna=base.comuna,
                zona_id=base.zona_id,
                estacion_id=base.estacion_id,
            )
            s.add(centro)
            centros.append(centro)
        autor = Usuario(nombre="Admin", correo="admin@demo.sart", rol=Rol.ADMINISTRADOR, hash_contrasena="x")
        s.add(autor)
        s.flush()
        ids = [c.id for c in centros]
        for centro, semanas in zip(centros, historias, strict=True):
            for i in range(semanas):
                anio, semana = semana_epidemiologica(CORTE - timedelta(weeks=i))
                s.add(
                    ConsultaSemanal(
                        centro_id=centro.id,
                        anio=anio,
                        semana=semana,
                        causa="ira_alta",
                        grupo_edad="de_15_a_64",
                        cantidad=100 + i,
                    )
                )
        s.commit()
        for indice in manuales:
            manual = fijar_umbral_manual(s, ids[indice], 70, 90, autor=autor, motivo="Excepción local")
            manual.creado_en = datetime(2015, 1, 1, tzinfo=UTC)
        s.commit()
    return ids


def _numero(s, modelo):
    return s.scalar(select(func.count()).select_from(modelo))


def _legado(motor, ids, defecto=None):
    """Simula los registros que dejaba el comando anterior a la identificación de operaciones."""
    with Session(motor) as s:
        recalcular_umbrales(s)
        momento = datetime(2026, 9, 30, 12, 5, tzinfo=UTC)
        for u in s.scalars(select(UmbralCentro)):
            u.creado_en = momento
        cambios = s.scalars(select(Auditoria).where(Auditoria.accion == "recalculo_umbral")).all()
        for a in cambios:
            a.fecha = momento
            a.valor_nuevo = {k: v for k, v in a.valor_nuevo.items() if k != "operacion"}
        corrida = Corrida(
            tarea="recalculo_umbrales",
            inicio=momento - timedelta(minutes=5),
            fin=momento + timedelta(minutes=5),
            estado=EstadoCorrida.EXITOSA,
            filas=len(ids),
        )
        s.add(corrida)
        if defecto == "parcial":
            s.delete(cambios[-1])
        elif defecto == "fallida":
            corrida.estado = EstadoCorrida.FALLIDA
        elif defecto == "fuera_de_plazo":
            corrida.inicio = datetime(2026, 2, 1, tzinfo=UTC)
            corrida.fin = datetime(2026, 2, 1, 1, tzinfo=UTC)
        elif defecto == "sin_version":
            s.scalars(select(UmbralCentro)).first().creado_en = momento - timedelta(days=1)
        s.commit()
        return corrida.id


def test_rf3_ciclo_unico_durable_y_siguiente_anio(motor_ciclo):
    [centro] = _preparar(motor_ciclo)
    with Session(motor_ciclo) as s:
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO and ciclo.intentos == 1
        assert ciclo.fecha_corte == CORTE and ciclo.completado_en is not None
        assert ciclo.resumen["guardados"] == 1
        anterior = umbral_vigente(s, centro).id
        conteos = (_numero(s, UmbralCentro), _numero(s, Auditoria))
    with Session(motor_ciclo) as s:
        assert anual.procesar_ciclo_anual(s, 2026, fecha=date(2026, 12, 20)).intentos == 1
        assert (_numero(s, UmbralCentro), _numero(s, Auditoria)) == conteos
        assert umbral_vigente(s, centro).id == anterior
        assert (
            anual.procesar_ciclo_anual(s, 2027, fecha=date(2027, 3, 15)).estado
            is EstadoCicloUmbral.COMPLETADO
        )
        assert _numero(s, CicloAnualUmbrales) == 2
        assert s.get(UmbralCentro, anterior).umbral_alerta == 153.1


def test_rf3_antes_del_mes_no_inicia_y_recupera_un_anio_pendiente(motor_ciclo):
    _preparar(motor_ciclo)
    with Session(motor_ciclo) as s:
        assert anual.procesar_ciclo_anual(s, 2026, fecha=date(2026, 2, 28)) is None
        assert _numero(s, CicloAnualUmbrales) == _numero(s, UmbralCentro) == 0
        assert (
            anual.procesar_ciclo_anual(s, 2026, fecha=date(2027, 1, 10)).estado
            is EstadoCicloUmbral.COMPLETADO
        )
        assert s.get(CicloAnualUmbrales, 2027) is None


@pytest.mark.parametrize("semanas", [0, 51])
def test_rf3_sin_elegibles_conserva_anterior_y_reintenta(motor_ciclo, semanas, caplog):
    [centro] = _preparar(motor_ciclo, (semanas,))
    with Session(motor_ciclo) as s:
        guardar_umbrales_calculados(s, {centro: (400, 500)}, anios_usados="Historia anterior")
        previo = umbral_vigente(s, centro).id
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.PENDIENTE and ciclo.completado_en is None
        assert ciclo.resumen["elegibles"] == 0 and ciclo.resumen["sin_historia"] == [centro]
        assert umbral_vigente(s, centro).id == previo
        assert "100001" in caplog.text
        for i in range(semanas, 60):
            anio, semana = semana_epidemiologica(CORTE - timedelta(weeks=i))
            s.add(
                ConsultaSemanal(
                    centro_id=centro,
                    anio=anio,
                    semana=semana,
                    causa="ira_alta",
                    grupo_edad="de_15_a_64",
                    cantidad=100 + i,
                )
            )
        s.commit()
    with Session(motor_ciclo) as s:
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO and ciclo.intentos == 2
        assert umbral_vigente(s, centro).id != previo and not s.get(UmbralCentro, previo).vigente


def test_rf9_manual_antiguo_omisiones_y_parametros_vigentes(motor_ciclo):
    calculado, manual, sin_datos = _preparar(motor_ciclo, (60, 60, 0), manuales=(1,))
    with Session(motor_ciclo) as s:
        autor = s.scalars(select(Usuario)).one()
        ajustar_parametro(s, "umbrales.anios_umbral", 1, autor=autor, motivo="Ventana")
        ajustar_parametro(s, "umbrales.cuantil_atencion", 0.5, autor=autor, motivo="Cuantil")
        anterior_manual = umbral_vigente(s, manual).id
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO
        assert ciclo.resumen["manuales_respetados"] == [manual]
        assert ciclo.resumen["sin_historia"] == [sin_datos]
        assert (umbral_vigente(s, calculado).umbral_atencion, umbral_vigente(s, calculado).umbral_alerta) == (
            125.5,
            145.9,
        )
        assert umbral_vigente(s, calculado).anios_usados.endswith("(52 semanas)")
        assert umbral_vigente(s, manual).id == anterior_manual and umbral_vigente(s, sin_datos) is None


def test_rf3_fallo_parcial_revierte_umbrales_y_guarda_pendiente(motor_ciclo):
    centros = _preparar(motor_ciclo, (60, 60))

    def rechazar(mapper, conexion, registro):
        if registro.accion == "recalculo_umbral" and registro.entidad_id == str(centros[-1]):
            raise RuntimeError("Fallo simulado del segundo centro")

    event.listen(Auditoria, "before_insert", rechazar)
    try:
        with Session(motor_ciclo) as s, pytest.raises(RuntimeError, match="Fallo simulado"):
            anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
    finally:
        event.remove(Auditoria, "before_insert", rechazar)
    with Session(motor_ciclo) as s:
        ciclo = s.get(CicloAnualUmbrales, 2026)
        assert ciclo.estado is EstadoCicloUmbral.PENDIENTE and ciclo.intentos == 1
        assert ciclo.ultimo_error == "RuntimeError" and ciclo.completado_en is None
        assert _numero(s, UmbralCentro) == _numero(s, SemanaCarga) == 0
        assert (
            s.scalar(
                select(func.count()).select_from(Auditoria).where(Auditoria.accion == "recalculo_umbral")
            )
            == 0
        )
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO and ciclo.intentos == 2
        assert ciclo.ultimo_error is None and _numero(s, UmbralCentro) == 2


def test_rf3_interrupcion_antes_del_commit_no_deja_un_cierre_falso(motor_ciclo):
    _preparar(motor_ciclo)
    with Session(motor_ciclo) as s:

        def interrumpir(sesion):
            if not sesion.in_nested_transaction():
                raise RuntimeError("Interrupción antes de confirmar")

        event.listen(s, "before_commit", interrumpir)
        with pytest.raises(RuntimeError, match="Interrupción"):
            anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
    with Session(motor_ciclo) as s:
        assert _numero(s, UmbralCentro) == _numero(s, SemanaCarga) == 0
        assert s.get(CicloAnualUmbrales, 2026) is None
        assert anual.procesar_ciclo_anual(s, 2026, fecha=FECHA).estado is EstadoCicloUmbral.COMPLETADO


def test_rf3_extraordinario_y_restablecimiento_no_cierran_ciclo(motor_ciclo):
    [centro] = _preparar(motor_ciclo, manuales=(0,))
    with Session(motor_ciclo) as s:
        autor = s.scalars(select(Usuario)).one()
        restablecer_calculo_automatico(s, centro, autor=autor, motivo="Volver a RB-3")
        recalcular_umbrales(s)
        assert _numero(s, CicloAnualUmbrales) == 0
        antes = _numero(s, UmbralCentro)
        assert anual.procesar_ciclo_anual(s, 2026, fecha=FECHA).resumen["guardados"] == 1
        assert _numero(s, UmbralCentro) == antes + 1


@pytest.mark.parametrize("defecto", [None, "parcial", "fallida", "fuera_de_plazo", "sin_version"])
def test_rf3_exige_evidencia_completa_para_acreditar_el_legado(motor_ciclo, defecto):
    ids = _preparar(motor_ciclo, (60, 60))
    corrida = _legado(motor_ciclo, ids, defecto)
    with Session(motor_ciclo) as s:
        antes = _numero(s, UmbralCentro)
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO
        if defecto is None:
            assert ciclo.resumen["evidencia_corrida_id"] == corrida
            assert ciclo.evidencia_corrida_id == corrida and ciclo.fecha_corte is None
            assert ciclo.resumen["guardados"] == 0 and _numero(s, UmbralCentro) == antes
        else:
            assert ciclo.resumen["evidencia_corrida_id"] is None
            assert ciclo.resumen["guardados"] == 2 and _numero(s, UmbralCentro) == antes + 2


def test_rf3_corrida_extraordinaria_exitosa_nueva_no_es_evidencia_anual(motor_ciclo):
    ids = _preparar(motor_ciclo)
    _legado(motor_ciclo, ids)
    with Session(motor_ciclo) as s:
        for a in s.scalars(select(Auditoria).where(Auditoria.accion == "recalculo_umbral")):
            a.valor_nuevo = {**a.valor_nuevo, "operacion": "recalculo_extraordinario"}
        s.commit()
        assert anual.procesar_ciclo_anual(s, 2026, fecha=FECHA).resumen["evidencia_corrida_id"] is None


def test_rf3_minimo_exacto_y_todos_manuales_se_procesan_sin_reemplazo(motor_ciclo):
    [centro] = _preparar(motor_ciclo, (52,), manuales=(0,))
    with Session(motor_ciclo) as s:
        manual = umbral_vigente(s, centro).id
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO and ciclo.resumen["elegibles"] == 1
        assert ciclo.resumen["manuales_respetados"] == [centro] and ciclo.resumen["guardados"] == 0
        assert umbral_vigente(s, centro).id == manual


def test_rf3_legado_se_conserva_si_un_centro_paso_despues_a_manual(motor_ciclo):
    ids = _preparar(motor_ciclo, (60, 60))
    corrida = _legado(motor_ciclo, ids)
    with Session(motor_ciclo) as s:
        autor = s.scalars(select(Usuario)).one()
        manual = fijar_umbral_manual(s, ids[1], 70, 90, autor=autor, motivo="Cambio posterior")
        ciclo = anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
        assert ciclo.evidencia_corrida_id == corrida and ciclo.resumen["guardados"] == 0
        assert _numero(s, UmbralCentro) == 3 and umbral_vigente(s, ids[1]).id == manual.id


def test_rf10_el_ciclo_no_reescribe_el_umbral_de_una_alerta(motor_ciclo, cliente):
    from sart.api.app import app
    from sart.api.dependencias import obtener_sesion_db

    [centro] = _preparar(motor_ciclo)
    _autenticar(cliente, motor_ciclo, Rol.ADMINISTRADOR)
    with Session(motor_ciclo) as s:
        guardar_umbrales_calculados(s, {centro: (400, 500)}, anios_usados="Historia anterior")
        umbral_id = umbral_vigente(s, centro).id
        p = Pronostico(
            centro_id=centro,
            anio=2026,
            semana=39,
            valor=700,
            limite_inferior=650,
            limite_superior=750,
            version_modelo="prueba",
            fecha_corte=CORTE - timedelta(weeks=1),
            vigente=True,
            nivel="alerta",
            umbral_id=umbral_id,
            k_margen=0.4,
            valor_con_margen=710,
        )
        s.add(p)
        s.flush()
        s.add(
            Alerta(
                tipo=TipoAlerta.DEMANDA,
                nivel="alerta",
                centro_id=centro,
                pronostico_id=p.id,
                fecha_emision=datetime(2026, 10, 1, tzinfo=UTC),
                mensaje="Histórica",
            )
        )
        s.commit()
        marcar_semanas(s)

    def sesion_prueba():
        with Session(motor_ciclo) as s:
            yield s

    previo = app.dependency_overrides[obtener_sesion_db]
    app.dependency_overrides[obtener_sesion_db] = sesion_prueba
    try:
        antes = cliente.get("/alertas/historial").json()
        assert antes[0]["pronostico"]["umbral_alerta"] == 500
        with Session(motor_ciclo) as s:
            anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
            assert umbral_vigente(s, centro).umbral_alerta == 153.1
            assert not s.get(UmbralCentro, umbral_id).vigente
        assert cliente.get("/alertas/historial").json() == antes
    finally:
        app.dependency_overrides[obtener_sesion_db] = previo


@pytest.mark.integracion
@pytest.mark.parametrize(
    "segunda_operacion", ["anual", "anual_tras_fallo", "manual", "restablecer", "extraordinario", "ingesta"]
)
def test_rf3_concurrencia_transaccional(motor_postgres_t7, monkeypatch, segunda_operacion):
    motor = motor_postgres_t7
    ids = _preparar(motor, (60, 60), manuales=(1,))
    pid_segunda = Queue()

    def segunda_escritura():
        with Session(motor) as s:
            s.execute(text("SET LOCAL lock_timeout = '10s'"))
            pid_segunda.put(s.scalar(text("SELECT pg_backend_pid()")))
            if segunda_operacion.startswith("anual"):
                anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
            elif segunda_operacion == "extraordinario":
                recalcular_umbrales(s)
            elif segunda_operacion == "ingesta":
                s.add(
                    ConsultaSemanal(
                        centro_id=ids[0],
                        anio=2026,
                        semana=40,
                        causa="ira_alta",
                        grupo_edad="de_15_a_64",
                        cantidad=110,
                    )
                )
                s.commit()
            else:
                autor = s.scalars(select(Usuario)).one()
                if segunda_operacion == "manual":
                    fijar_umbral_manual(s, ids[0], 200, 300, autor=autor, motivo="Edición concurrente")
                else:
                    restablecer_calculo_automatico(
                        s, ids[1], autor=autor, motivo="Restablecimiento concurrente"
                    )

    with ThreadPoolExecutor(max_workers=1) as ejecutor, Session(motor) as primera:
        pid_primera = primera.scalar(text("SELECT pg_backend_pid()"))
        guardar_real = anual.guardar_umbrales_calculados
        segunda = None

        def guardar_y_esperar(sesion, *args, **kwargs):
            nonlocal segunda
            resultado = guardar_real(sesion, *args, **kwargs)
            if sesion is primera:
                segunda = ejecutor.submit(segunda_escritura)
                pid = pid_segunda.get(timeout=5)
                limite = monotonic() + 5
                with motor.connect() as observador:
                    while monotonic() < limite:
                        if observador.scalar(
                            text("SELECT :primera = ANY(pg_blocking_pids(:segunda))"),
                            {"primera": pid_primera, "segunda": pid},
                        ):
                            break
                        sleep(0.01)
                    else:
                        pytest.fail("La segunda escritura no esperó el bloqueo de la primera.")
                if segunda_operacion == "anual_tras_fallo":
                    with Session(motor) as ajuste:
                        autor = ajuste.scalars(select(Usuario)).one()
                        ajustar_parametro(
                            ajuste,
                            "umbrales.cuantil_atencion",
                            0.5,
                            autor=autor,
                            motivo="Ajuste mientras espera el segundo intento",
                        )
                    raise RuntimeError("Fallo antes del cierre")
            return resultado

        monkeypatch.setattr(anual, "guardar_umbrales_calculados", guardar_y_esperar)
        if segunda_operacion == "anual_tras_fallo":
            with pytest.raises(RuntimeError, match="Fallo antes"):
                anual.procesar_ciclo_anual(primera, 2026, fecha=FECHA)
        else:
            anual.procesar_ciclo_anual(primera, 2026, fecha=FECHA)
        assert segunda is not None
        segunda.result(timeout=15)
    with Session(motor) as s:
        ciclo = s.get(CicloAnualUmbrales, 2026)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO
        assert ciclo.intentos == (2 if segunda_operacion == "anual_tras_fallo" else 1)
        assert _numero(s, CicloAnualUmbrales) == 1
        assert _numero(s, UmbralCentro) == (
            2 if segunda_operacion.startswith("anual") or segunda_operacion == "ingesta" else 3
        )
        cierres = s.scalar(
            select(func.count()).select_from(Auditoria).where(Auditoria.accion == "ciclo_umbrales_completado")
        )
        assert cierres == 1
        if segunda_operacion == "anual_tras_fallo":
            assert umbral_vigente(s, ids[0]).umbral_atencion == 129.5
        if segunda_operacion == "ingesta":
            assert _numero(s, ConsultaSemanal) == 121 and ciclo.fecha_corte == CORTE
        assert umbral_vigente(s, ids[0]).origen.value == (
            "manual" if segunda_operacion == "manual" else "calculado"
        )
        assert umbral_vigente(s, ids[1]).origen.value == (
            "calculado" if segunda_operacion == "restablecer" else "manual"
        )


@pytest.mark.integracion
def test_rf3_migracion_aditiva_y_restricciones(crear_base_temporal):
    url = crear_base_temporal()
    destino = make_url(url)
    assert destino.get_backend_name() == "postgresql" and destino.database.startswith("sart_prueba_")
    motor = create_engine(url)
    try:
        with motor.connect() as conexion:
            assert conexion.scalar(text("SELECT current_database()")) == destino.database
        config = config_migracion(url)
        # Los datos se crean con el esquema actual y luego se baja a la 0008: el ORM siempre refleja la última
        # migración, así que no puede insertar en una base que se quedó en la 0008 (la 0010 agrega una
        # columna a usuario). La prueba sigue verificando que la 0009 sube y baja sin tocar esos datos.
        command.upgrade(config, "head")
        [centro] = _preparar(motor, manuales=(0,))
        command.downgrade(config, "0008")
        with Session(motor) as s:
            anterior = umbral_vigente(s, centro).id
        command.upgrade(config, "head")
        with Session(motor) as s:
            assert umbral_vigente(s, centro).id == anterior
            assert _numero(s, CicloAnualUmbrales) == 0
            s.add(
                CicloAnualUmbrales(
                    anio=2027,
                    estado=EstadoCicloUmbral.COMPLETADO,
                    intentos=1,
                    completado_en=datetime.now(UTC),
                )
            )
            with pytest.raises(IntegrityError):
                s.commit()
            s.rollback()
            assert anual.procesar_ciclo_anual(s, 2026, fecha=FECHA).resumen["manuales_respetados"] == [centro]
        command.downgrade(config, "0008")
        assert "ciclo_anual_umbrales" not in inspect(motor).get_table_names()
        with Session(motor) as s:
            assert umbral_vigente(s, centro).id == anterior
            assert _numero(s, ConsultaSemanal) == 60
        command.upgrade(config, "head")
    finally:
        motor.dispose()


@pytest.mark.integracion
def test_rf3_perdida_real_de_conexion_no_confirma_el_ciclo(motor_postgres_t7):
    motor = motor_postgres_t7
    _preparar(motor)
    with Session(motor) as s:
        nombre = s.scalar(text("SELECT current_database()"))
        assert nombre.startswith("sart_prueba_")
        pid = s.scalar(text("SELECT pg_backend_pid()"))

        def cortar_antes_del_commit(sesion):
            if not sesion.in_nested_transaction():
                with motor.connect() as observador:
                    assert observador.scalar(text("SELECT pg_terminate_backend(:pid)"), {"pid": pid})

        event.listen(s, "before_commit", cortar_antes_del_commit)
        with pytest.raises(DBAPIError):
            anual.procesar_ciclo_anual(s, 2026, fecha=FECHA)
    with Session(motor) as s:
        assert _numero(s, CicloAnualUmbrales) == _numero(s, UmbralCentro) == _numero(s, SemanaCarga) == 0
        assert anual.procesar_ciclo_anual(s, 2026, fecha=FECHA).estado is EstadoCicloUmbral.COMPLETADO
