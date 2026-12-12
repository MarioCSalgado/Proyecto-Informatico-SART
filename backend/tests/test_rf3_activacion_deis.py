"""RF-1/RF-3/RB-3: ingesta real simulada, ciclo anual y orden de T11, sin red ni SMTP."""

import smtplib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from io import BytesIO
from queue import Queue
from time import monotonic, sleep
from zoneinfo import ZoneInfo

import pandas as pd
import pytest
from sqlalchemy import event, func, select, text
from sqlalchemy.orm import Session
from test_rf3_ciclo_anual_umbrales import motor_ciclo as motor_ciclo
from test_tc02_descarga import _cliente
from test_tc02_descarga import parametros as parametros
from test_tc02_descarga import respuestas as respuestas
from test_tc02_descarga import sesion as sesion
from test_tc17_rf9_configuracion import motor_postgres_t7 as motor_postgres_t7

from sart import planificador
from sart.db.modelos import Auditoria, CicloAnualUmbrales, ConsultaSemanal, Corrida, UmbralCentro
from sart.db.umbrales import umbral_vigente
from sart.dominio.planificador import ErrorHorarios, tareas_programadas
from sart.dominio.valores import EstadoCicloUmbral, EstadoCorrida
from sart.tareas import ciclo_anual_umbrales as anual
from sart.tareas import descarga
from sart.tareas.carga import cargar_catalogo
from sart.tareas.umbrales_tras_ingesta import activar_tras_deis


@pytest.fixture(autouse=True)
def sin_red_smtp(monkeypatch):
    def bloquear(*args, **kwargs):
        pytest.fail("Red/SMTP externo bloqueado en la integración anual de DEIS")

    monkeypatch.setattr(smtplib, "SMTP", bloquear)
    monkeypatch.setattr(smtplib, "SMTP_SSL", bloquear)
    monkeypatch.setattr(descarga, "urlopen", bloquear)


def _historia(respuestas):
    # Archivo sintético de 60 semanas; el cargador hace la normalización.
    tabla = pd.read_parquet(BytesIO(respuestas["deis"]))
    filas = []
    for anio, semanas in [(2025, range(1, 53)), (2026, range(1, 9))]:
        for semana in semanas:
            fila = tabla.iloc[0].to_dict()
            fila.update(
                Anio=anio,
                SemanaEstadistica=semana,
                NumTotal=100 + semana,
                NumMenor1Anio=100 + semana,
                Num1a4Anios=0,
                Num5a14Anios=0,
                Num15a64Anios=0,
                Num65oMas=0,
            )
            filas.append(fila)
    salida = BytesIO()
    pd.DataFrame(filas).to_parquet(salida, index=False)
    return {**respuestas, "deis": salida.getvalue()}


def _correr(s, ruta, parametros, respuestas, fecha, fallos=None):
    return descarga.correr_descarga(
        s,
        carpeta=ruta / "crudos",
        fecha=fecha,
        parametros=parametros,
        obtener=_cliente(respuestas, parametros, [], fallos),
        esperar=lambda _: None,
    )


def test_rf3_deis_activa_desde_marzo_y_no_duplica(sesion, tmp_path, parametros, respuestas):
    datos = _historia(respuestas)
    _correr(sesion, tmp_path, parametros, datos, date(2026, 2, 28))
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0
    _correr(sesion, tmp_path, parametros, datos, date(2026, 3, 1))
    ciclo = sesion.get(CicloAnualUmbrales, 2026)
    assert ciclo is not None and ciclo.estado is EstadoCicloUmbral.COMPLETADO
    assert ciclo.intentos == 1
    cuantos = sesion.scalar(select(func.count()).select_from(UmbralCentro))
    _correr(sesion, tmp_path, parametros, datos, date(2026, 12, 1))
    sesion.expire_all()
    assert sesion.get(CicloAnualUmbrales, 2026).intentos == 1
    assert sesion.scalar(select(func.count()).select_from(UmbralCentro)) == cuantos


@pytest.mark.parametrize("fallo", ["deis", "invalido", "vacio"])
def test_rf3_sin_deis_valido_no_activa_con_datos_anteriores(sesion, tmp_path, parametros, respuestas, fallo):
    datos = _historia(respuestas)
    _correr(sesion, tmp_path, parametros, datos, date(2026, 2, 28))
    if fallo == "invalido":
        datos = {**datos, "deis": b"archivo corrupto"}
    elif fallo == "vacio":
        salida = BytesIO()
        pd.read_parquet(BytesIO(datos["deis"])).iloc[:0].to_parquet(salida)
        datos = {**datos, "deis": salida.getvalue()}

    def caer():
        raise OSError("DEIS no disponible")

    r = _correr(
        sesion, tmp_path, parametros, datos, date(2026, 4, 1), {"deis": caer} if fallo == "deis" else None
    )
    assert "DEIS" in r.fallidas and "Open-Meteo/clima" in r.cargadas
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0
    assert sesion.scalar(select(func.count()).select_from(ConsultaSemanal)) > 0


@pytest.mark.parametrize("fuentes", [("sinca",), ("clima", "pronostico"), ("sinca", "clima", "pronostico")])
def test_rf3_fallas_ambientales_no_impiden_recalculo(sesion, tmp_path, parametros, respuestas, fuentes):
    def caer():
        raise OSError("Fuente ambiental no disponible")

    r = _correr(
        sesion, tmp_path, parametros, _historia(respuestas), date(2026, 5, 1), dict.fromkeys(fuentes, caer)
    )
    assert r.fallidas and "DEIS" in r.cargadas
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO


def test_rf3_interrupcion_despues_de_deis_se_recupera(sesion, tmp_path, parametros, respuestas, monkeypatch):
    real = anual.procesar_ciclo_anual

    def interrumpir(*args, **kwargs):
        raise RuntimeError("Interrupción después de confirmar DEIS")

    monkeypatch.setattr(anual, "procesar_ciclo_anual", interrumpir)
    r = _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 3, 2))
    assert "DEIS" in r.cargadas and "recalculo_anual" in r.fallidas
    assert "Open-Meteo/clima" in r.cargadas
    assert (
        sesion.scalars(select(Corrida.estado).where(Corrida.fuente == "DEIS")).one() is EstadoCorrida.EXITOSA
    )
    monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
    _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 11, 1))
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO


def test_rf3_reintenta_pendiente_en_enero_sin_anticipar_el_nuevo_anio(
    sesion, tmp_path, parametros, respuestas
):
    _correr(sesion, tmp_path, parametros, respuestas, date(2026, 12, 31))
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.PENDIENTE
    _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2027, 1, 10))
    sesion.expire_all()
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO
    assert sesion.get(CicloAnualUmbrales, 2027) is None


@pytest.mark.parametrize("falla_ambiental", [False, True])
def test_rf3_orden_del_planificador_y_uso_en_pronostico(
    sesion, tmp_path, parametros, respuestas, monkeypatch, falla_ambiental
):
    from sart.dominio.pronostico_semanal import PronosticoCentro, ResultadoPronostico
    from sart.tareas import semanal

    monkeypatch.setattr(planificador, "cargar_parametros", lambda: parametros)
    datos = _historia(respuestas)
    orden = []
    observado = []
    monkeypatch.setattr(semanal, "panel_desde_la_base", lambda *a, **k: None)
    monkeypatch.setattr(
        semanal,
        "pronosticar_semana",
        lambda *a, **k: ResultadoPronostico([PronosticoCentro(1, 200, 190, 210)]),
    )

    def ejecutar(tarea):
        orden.append(tarea.nombre)
        if tarea.nombre == "ingesta":

            def caer():
                raise OSError("SINCA no disponible")

            r = _correr(
                sesion,
                tmp_path,
                parametros,
                datos,
                date(2026, 3, 2),
                {"sinca": caer} if falla_ambiental else None,
            )
            return 1 if r.fallidas else 0
        elif tarea.nombre == "pronostico":
            ciclo = sesion.get(CicloAnualUmbrales, 2026)
            assert ciclo is not None and ciclo.estado is EstadoCicloUmbral.COMPLETADO
            umbral = umbral_vigente(sesion, 1)
            semanal.correr_semanal(sesion, fecha=date(2026, 3, 2))
            from sart.db.modelos import Pronostico

            observado.append((umbral.id, sesion.scalars(select(Pronostico.umbral_id)).one()))
        return 1 if tarea.nombre == "alerta_ambiental" else 0

    desde = datetime(2026, 3, 2, 4, 0, tzinfo=ZoneInfo("America/Santiago"))
    planificador.una_vuelta(desde, desde + timedelta(hours=4), ejecutar)
    assert [n for n in orden if n not in {"seguimiento", "mp25_waqi"}] == [
        "respaldo",
        "ingesta",
        "pronostico",
        "alerta_ambiental",
        "boletin",
    ]
    assert observado[0][0] == observado[0][1]


def test_rf3_horario_de_ingesta_no_puede_quedar_despues_del_pronostico(parametros):
    with pytest.raises(ErrorHorarios):
        tareas_programadas({**parametros["horarios"], "ingesta": "06:01"})


def test_rf3_interrupcion_entre_commit_deis_y_calculo_se_recupera_en_enero(
    sesion,
    tmp_path,
    parametros,
    respuestas,
    monkeypatch,
):
    real = anual.procesar_ciclo_anual

    def apagar(*args, **kwargs):
        raise KeyboardInterrupt("Proceso interrumpido")

    monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
    with pytest.raises(KeyboardInterrupt):
        _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
    sesion.rollback()
    ciclo = sesion.get(CicloAnualUmbrales, 2026)
    assert ciclo.estado is EstadoCicloUmbral.PENDIENTE and ciclo.intentos == 0
    assert (
        sesion.scalars(select(Corrida.estado).where(Corrida.fuente == "DEIS")).one() is EstadoCorrida.EXITOSA
    )
    monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
    _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2027, 1, 10))
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO
    assert sesion.get(CicloAnualUmbrales, 2027) is None


def test_rf3_fallo_al_confirmar_activacion_no_dispara_el_ciclo(
    sesion,
    tmp_path,
    parametros,
    respuestas,
    monkeypatch,
):
    registrar = descarga.registrar_activacion_deis

    def fallar(s, **kwargs):
        registrar(s, **kwargs)
        raise RuntimeError("No se pudo confirmar la corrida DEIS")

    monkeypatch.setattr(descarga, "registrar_activacion_deis", fallar)
    r = _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 3, 2))
    assert "DEIS" in r.fallidas and "Open-Meteo/clima" in r.cargadas
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0
    assert sesion.scalar(select(func.count()).select_from(ConsultaSemanal)) > 0


@pytest.mark.parametrize(
    "fuente,estado,filas",
    [
        ("SINCA", EstadoCorrida.EXITOSA, 60),
        ("DEIS", EstadoCorrida.FALLIDA, 60),
        ("DEIS", EstadoCorrida.EXITOSA, 0),
        ("DEIS", EstadoCorrida.EN_CURSO, 60),
    ],
)
def test_rf3_el_disparador_rechaza_evidencia_no_valida(sesion, fuente, estado, filas):
    c = Corrida(
        tarea="descarga_y_carga",
        fuente=fuente,
        estado=estado,
        filas=filas,
        inicio=datetime(2026, 3, 2, tzinfo=UTC),
        fin=datetime(2026, 3, 2, 1, tzinfo=UTC),
    )
    sesion.add(c)
    sesion.commit()
    assert activar_tras_deis(sesion, c.id, fecha=date(2026, 3, 2)) == []
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0


def test_rf3_sinca_mal_configurada_no_bloquea_el_ciclo_deis(sesion, tmp_path, parametros, respuestas):
    parametros["descarga"]["sinca"]["estaciones"] = {}
    with pytest.raises(ValueError, match="URLs SINCA"):
        _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 3, 2))
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO


@pytest.mark.integracion
@pytest.mark.parametrize("pendiente_previo", [False, True])
def test_rf3_ingestas_deis_concurrentes_no_duplican_ciclo(
    motor_postgres_t7,
    sesion,
    tmp_path,
    parametros,
    respuestas,
    monkeypatch,
    pendiente_previo,
):
    motor = motor_postgres_t7
    with Session(motor) as s:
        cargar_catalogo(s, tmp_path / "establecimientos.csv", parametros)
    datos = _historia(respuestas)
    fecha = date(2027, 3, 2) if pendiente_previo else date(2026, 3, 2)
    if pendiente_previo:
        real = anual.procesar_ciclo_anual

        def apagar(*args, **kwargs):
            raise KeyboardInterrupt()

        monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
        with Session(motor) as s, pytest.raises(KeyboardInterrupt):
            _correr(s, tmp_path / "previa", parametros, datos, date(2026, 12, 31))
        monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
    pid_segunda = Queue()

    def segunda_carga():
        with Session(motor) as s:
            s.execute(text("SET LOCAL lock_timeout = '10s'"))
            pid_segunda.put(s.scalar(text("SELECT pg_backend_pid()")))
            return _correr(s, tmp_path / "segunda", parametros, datos, fecha)

    with ThreadPoolExecutor(max_workers=1) as ejecutor:
        guardar_real = anual.guardar_umbrales_calculados
        futura = None

        def guardar_y_esperar(s, *args, **kwargs):
            nonlocal futura
            resultado = guardar_real(s, *args, **kwargs)
            if futura is None:
                pid_primera = s.scalar(text("SELECT pg_backend_pid()"))
                futura = ejecutor.submit(segunda_carga)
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
                        pytest.fail("La ingesta concurrente no esperó al cálculo anual.")
            return resultado

        monkeypatch.setattr(anual, "guardar_umbrales_calculados", guardar_y_esperar)
        with Session(motor) as s:
            primero = _correr(s, tmp_path / "primera", parametros, datos, fecha)
        assert futura is not None and not primero.fallidas and not futura.result(timeout=15).fallidas
    with Session(motor) as s:
        ciclo = s.get(CicloAnualUmbrales, fecha.year)
        assert ciclo.estado is EstadoCicloUmbral.COMPLETADO and ciclo.intentos == 1
        if pendiente_previo:
            assert s.get(CicloAnualUmbrales, 2026).resumen["cubierto_por_anio"] == 2027
        assert s.scalar(select(func.count()).select_from(UmbralCentro)) == 1
        assert list(s.scalars(select(Corrida.estado).where(Corrida.fuente == "DEIS"))) == [
            EstadoCorrida.EXITOSA
        ] * (3 if pendiente_previo else 2)


def test_rf3_carga_local_deis_tambien_activa_el_ciclo(sesion, tmp_path, parametros, respuestas, monkeypatch):
    from sqlalchemy import create_engine

    from sart import catalogo
    from sart.db.modelos import Base
    from sart.tareas import umbrales_tras_ingesta

    class Reloj(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 3, 2, 5, tzinfo=tz)

    monkeypatch.setattr(umbrales_tras_ingesta, "datetime", Reloj)
    ruta = tmp_path / "historia.parquet"
    ruta.write_bytes(_historia(respuestas)["deis"])
    motor = create_engine(f"sqlite:///{(tmp_path / 'cli.sqlite').as_posix()}")
    Base.metadata.create_all(motor)
    monkeypatch.setattr(catalogo, "crear_motor", lambda: motor)
    try:
        assert (
            catalogo.main(
                [
                    "cargar",
                    "--establecimientos",
                    str(tmp_path / "establecimientos.csv"),
                    "--consultas",
                    str(ruta),
                ]
            )
            == 0
        )
        with Session(motor) as s:
            assert s.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO
    finally:
        motor.dispose()


@pytest.mark.integracion
def test_rf3_no_usa_una_corrida_deis_sin_confirmar(motor_postgres_t7):
    from sart.tareas.umbrales_tras_ingesta import registrar_activacion_deis

    with Session(motor_postgres_t7) as s:
        c = Corrida(
            tarea="descarga_y_carga",
            fuente="DEIS",
            estado=EstadoCorrida.EXITOSA,
            filas=60,
            inicio=datetime(2026, 3, 2, tzinfo=UTC),
            fin=datetime(2026, 3, 2, 1, tzinfo=UTC),
        )
        s.add(c)
        s.flush()
        registrar_activacion_deis(s, fecha=date(2026, 3, 2))
        assert activar_tras_deis(s, c.id, fecha=date(2026, 3, 2)) == []
        s.rollback()
    with Session(motor_postgres_t7) as s:
        assert s.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0


def test_rf3_fallo_anual_no_cancela_el_pronostico_con_umbral_anterior(
    sesion,
    tmp_path,
    parametros,
    respuestas,
    monkeypatch,
):
    from sart.db.modelos import Pronostico
    from sart.db.umbrales import guardar_umbrales_calculados
    from sart.dominio.pronostico_semanal import PronosticoCentro, ResultadoPronostico
    from sart.tareas import semanal

    guardar_umbrales_calculados(sesion, {1: (40, 50)}, anios_usados="Configuración anterior")
    anterior = umbral_vigente(sesion, 1).id

    def fallar(*args, **kwargs):
        raise RuntimeError("Fallo del ciclo")

    monkeypatch.setattr(anual, "guardar_umbrales_calculados", fallar)
    monkeypatch.setattr(planificador, "cargar_parametros", lambda: parametros)
    monkeypatch.setattr(semanal, "panel_desde_la_base", lambda *a, **k: None)
    monkeypatch.setattr(
        semanal,
        "pronosticar_semana",
        lambda *a, **k: ResultadoPronostico([PronosticoCentro(1, 200, 190, 210)]),
    )
    orden = []

    def ejecutar(tarea):
        orden.append(tarea.nombre)
        if tarea.nombre == "ingesta":
            r = _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 3, 2))
            return 1 if r.fallidas else 0
        if tarea.nombre == "pronostico":
            semanal.correr_semanal(sesion, fecha=date(2026, 3, 2))
        return 0

    d = datetime(2026, 3, 2, 4, tzinfo=ZoneInfo("America/Santiago"))
    resultados = planificador.una_vuelta(d, d + timedelta(hours=4), ejecutar)
    assert ("ingesta", 1) in resultados and ("pronostico", 0) in resultados
    assert "boletin" in orden and "alerta_ambiental" in orden and "seguimiento" in orden
    assert sesion.scalars(select(Pronostico.umbral_id)).one() == anterior
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.PENDIENTE
    fallo = sesion.scalars(select(Auditoria).where(Auditoria.accion == "ciclo_umbrales_fallido")).one()
    assert fallo.valor_nuevo["causa"] == {"tipo": "RuntimeError", "etapa": "persistencia_umbrales"}
    corrida = sesion.scalars(select(Corrida).where(Corrida.tarea == "pronostico_semanal")).one()
    assert "2026" in corrida.mensaje and "RuntimeError" in corrida.mensaje
    assert "umbral anterior" in corrida.mensaje
    assert "Fallo del ciclo" not in corrida.mensaje and "Fallo del ciclo" not in str(fallo.valor_nuevo)


def test_rf3_fallo_final_de_corrida_no_publica_exito_ni_activa(
    sesion,
    tmp_path,
    parametros,
    respuestas,
    monkeypatch,
):
    registrar = descarga.registrar_corrida

    @contextmanager
    def rechazar(s, tarea, fuente):
        with registrar(s, tarea, fuente) as corrida:
            yield corrida
            if fuente == "DEIS":
                raise RuntimeError("No se confirmó el éxito de DEIS")

    monkeypatch.setattr(descarga, "registrar_corrida", rechazar)
    r = _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 3, 2))
    assert "DEIS" in r.fallidas and "DEIS" not in r.cargadas
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0


@pytest.mark.parametrize("hora,esperado", [(2, 0), (4, 1)])
def test_rf3_el_inicio_de_marzo_se_evalua_en_hora_chilena(sesion, monkeypatch, hora, esperado):
    from sart.tareas import umbrales_tras_ingesta

    class Reloj(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 3, 1, hora, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(umbrales_tras_ingesta, "datetime", Reloj)
    umbrales_tras_ingesta.registrar_activacion_deis(sesion)
    sesion.commit()
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == esperado


def test_rf3_reinicio_recupera_sin_nueva_ingesta(sesion, tmp_path, parametros, respuestas, monkeypatch):
    from sart.tareas.umbrales_tras_ingesta import recuperar_pendientes

    real = anual.procesar_ciclo_anual

    def apagar(*args, **kwargs):
        raise KeyboardInterrupt("Corte tras el commit del DEIS")

    monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
    with pytest.raises(KeyboardInterrupt):
        _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
    sesion.rollback()
    corridas = sesion.scalar(select(func.count()).select_from(Corrida))
    monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
    assert recuperar_pendientes(sesion, fecha=date(2027, 1, 10)) == [{"anio": 2026, "estado": "completado"}]
    assert sesion.get(CicloAnualUmbrales, 2027) is None
    assert sesion.scalar(select(func.count()).select_from(Corrida)) == corridas
    assert recuperar_pendientes(sesion, fecha=date(2027, 1, 10)) == []
    assert sesion.scalar(select(func.count()).select_from(UmbralCentro)) == 1


def test_rf3_arranque_sin_activacion_no_inicia_ciclo(sesion):
    from sart.tareas.umbrales_tras_ingesta import recuperar_pendientes

    assert recuperar_pendientes(sesion, fecha=date(2027, 3, 10)) == []
    assert sesion.scalar(select(func.count()).select_from(CicloAnualUmbrales)) == 0


def test_rf3_dos_anios_pendientes_se_cubren_con_un_solo_calculo(
    motor_ciclo, sesion, tmp_path, parametros, respuestas, monkeypatch
):
    real = anual.procesar_ciclo_anual
    calculo = anual._calcular_desde_la_base
    llamadas = []

    def apagar(*args, **kwargs):
        raise KeyboardInterrupt()

    def contar(*args, **kwargs):
        llamadas.append(True)
        return calculo(*args, **kwargs)

    with Session(motor_ciclo) as s:
        if motor_ciclo.dialect.name == "postgresql":
            cargar_catalogo(s, tmp_path / "establecimientos.csv", parametros)
        monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
        with pytest.raises(KeyboardInterrupt):
            _correr(s, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
        s.rollback()
        monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
        monkeypatch.setattr(anual, "_calcular_desde_la_base", contar)
        _correr(s, tmp_path, parametros, _historia(respuestas), date(2027, 3, 10))
        assert len(llamadas) == 1
        assert s.scalar(select(func.count()).select_from(UmbralCentro)) == 1
        anterior, actual = (s.get(CicloAnualUmbrales, a) for a in (2026, 2027))
        assert anterior.estado is actual.estado is EstadoCicloUmbral.COMPLETADO
        assert anterior.resumen["cubierto_por_anio"] == 2027
        assert anterior.resumen["guardados"] == 0
        assert anterior.fecha_corte == actual.fecha_corte
        assert (
            s.scalar(
                select(func.count())
                .select_from(Auditoria)
                .where(Auditoria.accion == "ciclo_umbrales_cubierto")
            )
            == 1
        )
        from sart.tareas.umbrales_tras_ingesta import recuperar_pendientes

        assert recuperar_pendientes(s, fecha=date(2027, 3, 11)) == []
        assert len(llamadas) == 1


def test_rf3_planificador_recupera_antes_del_ciclo_de_horarios(monkeypatch):
    orden = []

    def ejecutar(tarea):
        orden.append(tarea.comando)
        return 1  # Un fallo de recuperación tampoco impide entrar al ciclo normal.

    def primera_espera(*args):
        assert orden == [("sart.tareas.umbrales_tras_ingesta",)]
        raise KeyboardInterrupt()

    monkeypatch.setattr(planificador.reloj, "sleep", primera_espera)
    with pytest.raises(KeyboardInterrupt):
        planificador.correr(ejecutar)


def test_rf3_fallo_al_cubrir_no_cierra_anios_ni_guarda_umbrales(
    motor_ciclo, sesion, tmp_path, parametros, respuestas, monkeypatch
):
    from sart.tareas.umbrales_tras_ingesta import recuperar_pendientes

    real = anual.procesar_ciclo_anual

    def apagar(*args, **kwargs):
        raise KeyboardInterrupt()

    def rechazar(mapper, conexion, registro):
        if registro.accion == "ciclo_umbrales_cubierto":
            raise RuntimeError("Fallo al registrar los años cubiertos")

    with Session(motor_ciclo) as s:
        if motor_ciclo.dialect.name == "postgresql":
            cargar_catalogo(s, tmp_path / "establecimientos.csv", parametros)
        monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
        with pytest.raises(KeyboardInterrupt):
            _correr(s, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
        s.rollback()
        monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
        event.listen(Auditoria, "before_insert", rechazar)
        try:
            r = _correr(s, tmp_path, parametros, _historia(respuestas), date(2027, 3, 10))
        finally:
            event.remove(Auditoria, "before_insert", rechazar)
        assert "recalculo_anual" in r.fallidas
        assert all(s.get(CicloAnualUmbrales, a).estado is EstadoCicloUmbral.PENDIENTE for a in (2026, 2027))
        assert s.scalar(select(func.count()).select_from(UmbralCentro)) == 0
        assert s.get(CicloAnualUmbrales, 2027).resumen["causa"]["etapa"] == "cierre_ciclos_pendientes"
        recuperar_pendientes(s, fecha=date(2027, 3, 11))
        assert all(s.get(CicloAnualUmbrales, a).estado is EstadoCicloUmbral.COMPLETADO for a in (2026, 2027))
        assert s.get(CicloAnualUmbrales, 2027).intentos == 2
        assert s.scalar(select(func.count()).select_from(UmbralCentro)) == 1


def test_rf3_sin_elegibles_no_se_cubren_ciclos_anteriores(sesion, tmp_path, parametros, respuestas):
    _correr(sesion, tmp_path, parametros, respuestas, date(2026, 12, 31))
    _correr(sesion, tmp_path, parametros, respuestas, date(2027, 3, 10))
    assert all(sesion.get(CicloAnualUmbrales, a).estado is EstadoCicloUmbral.PENDIENTE for a in (2026, 2027))
    assert sesion.get(CicloAnualUmbrales, 2026).intentos == 1
    assert sesion.get(CicloAnualUmbrales, 2027).intentos == 1
    assert sesion.scalar(select(func.count()).select_from(UmbralCentro)) == 0


def test_rf3_reinicio_rechaza_prueba_deis_no_valida(sesion, tmp_path, parametros, respuestas, monkeypatch):
    from sart.tareas.umbrales_tras_ingesta import recuperar_pendientes

    real = anual.procesar_ciclo_anual

    def apagar(*args, **kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
    with pytest.raises(KeyboardInterrupt):
        _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
    sesion.rollback()
    prueba = sesion.get(CicloAnualUmbrales, 2026).resumen["activacion_deis_id"]
    sesion.get(Corrida, prueba).estado = EstadoCorrida.FALLIDA
    sesion.commit()
    monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
    assert recuperar_pendientes(sesion, fecha=date(2026, 12, 31)) == []
    assert sesion.scalar(select(func.count()).select_from(UmbralCentro)) == 0
    # Una nueva ingesta válida puede aportar evidencia nueva sin perder la activación original.
    _correr(sesion, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
    assert sesion.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO


def test_rf3_comando_de_recuperacion_usa_base_aislada(sesion, tmp_path, parametros, respuestas, monkeypatch):
    from sqlalchemy import create_engine

    from sart.db.modelos import Base
    from sart.tareas import umbrales_tras_ingesta

    motor = create_engine(f"sqlite:///{(tmp_path / 'reinicio.sqlite').as_posix()}")
    Base.metadata.create_all(motor)
    real = anual.procesar_ciclo_anual

    def apagar(*args, **kwargs):
        raise KeyboardInterrupt()

    try:
        with Session(motor) as s:
            cargar_catalogo(s, tmp_path / "establecimientos.csv", parametros)
            monkeypatch.setattr(anual, "procesar_ciclo_anual", apagar)
            with pytest.raises(KeyboardInterrupt):
                _correr(s, tmp_path, parametros, _historia(respuestas), date(2026, 12, 31))
        monkeypatch.setattr(anual, "procesar_ciclo_anual", real)
        monkeypatch.setattr(umbrales_tras_ingesta, "crear_motor", lambda: motor)
        assert umbrales_tras_ingesta.main(["--fecha", "2027-01-10"]) == 0
        with Session(motor) as s:
            assert s.get(CicloAnualUmbrales, 2026).estado is EstadoCicloUmbral.COMPLETADO
            assert s.scalar(select(func.count()).select_from(Corrida)) == 1
    finally:
        motor.dispose()
