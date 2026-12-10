"""Prepara la demo E5 con datos reales (lo llama iniciar_demo.bat; se puede correr solo).

1. (con --descargar) respalda sart_real y descarga los datos del día (DEIS, SINCA, Open-Meteo) en sart_real;
2. recrea la copia sart_ensayo desde sart_real: la demo cambia umbrales y emite alertas sin tocar la
   base real;
3. avisa si el pronóstico de hoy saldría «desactualizado» (RF-3 E2) y elige el día a simular
   (SART_FECHA_DEMO);
4. corre en la copia la corrida del lunes, como a las 06:00 (la web parte con el pronóstico de la semana), y
   vacía Mailpit: en la demo solo llega la alerta que se provoca en vivo.

Con --guardar-fecha RUTA deja en ese archivo el día a simular (vacío si no hace falta): lo lee el .bat.

Uso, desde backend/: .venv/Scripts/python ../herramientas/preparar_demo.py [--descargar]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import urllib.request
from datetime import timedelta
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from sart.configuracion import RAIZ_REPOSITORIO, obtener_configuracion
from sart.db.sesion import crear_motor
from sart.dominio.pronostico_semanal import esta_desactualizado, semana_objetivo
from sart.dominio.semanas import semana_epidemiologica
from sart.parametros import cargar_parametros
from sart.tareas.semanas_y_umbrales import marcar_semanas

BASE_REAL, BASE_ENSAYO = "sart_real", "sart_ensayo"
MAILPIT = "http://127.0.0.1:8025/api/v1/messages"


def _correr(*comando: str, entorno: dict[str, str] | None = None) -> bool:
    return subprocess.run(comando, cwd=RAIZ_REPOSITORIO / "backend", env=entorno).returncode == 0


def _psql_en_docker(script: str) -> None:
    """Corre en el contenedor de la base, con su propio usuario (no se lee la clave del .env)."""
    subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "sh", "-c", script], cwd=RAIZ_REPOSITORIO, check=True
    )


def recrear_ensayo() -> None:
    _psql_en_docker(
        'psql -q -U "$POSTGRES_USER" -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity '
        f"WHERE datname IN ('{BASE_REAL}', '{BASE_ENSAYO}') AND pid <> pg_backend_pid()\" >/dev/null && "
        f'dropdb -U "$POSTGRES_USER" --if-exists --force {BASE_ENSAYO} && '
        # file_copy: con la estrategia por defecto (wal_log) PostgreSQL se cayó al copiar (09/12)
        f'createdb -U "$POSTGRES_USER" -S file_copy -T {BASE_REAL} {BASE_ENSAYO}'
    )


def vaciar_mailpit() -> bool:
    try:
        urllib.request.urlopen(urllib.request.Request(MAILPIT, method="DELETE"), timeout=5)
        return True
    except OSError:
        return False


def fecha_a_simular(url_ensayo: str) -> str:
    """'' si la corrida de hoy pronostica la semana en curso; si no, el lunes de la semana que pronostica."""
    motor = crear_motor(url_ensayo)
    try:
        with Session(motor) as sesion:
            corte = marcar_semanas(sesion, confirmar=False)
            sesion.rollback()
    finally:
        motor.dispose()
    if corte is None:
        print("ATENCIÓN: no hay semanas completas del DEIS en la base.")
        return ""
    objetivo = semana_objetivo(corte)
    hoy = pd.Timestamp.now(tz=cargar_parametros()["zona_horaria"]).date()
    anio, semana = semana_epidemiologica(objetivo)
    if not esta_desactualizado(objetivo, hoy):
        print(f"OK: la corrida de hoy pronostica la SE {semana} de {anio}, la semana en curso.")
        return ""
    lunes = objetivo + timedelta(days=1)
    print(
        f"AVISO: los datos del DEIS llegan hasta la semana del {corte:%d/%m}: la corrida pronosticaría "
        f"la SE {semana} de {anio}, que ya no es la semana en curso. Se simula el lunes {lunes:%d/%m/%Y} "
        "(SART_FECHA_DEMO) para que la web no la marque «desactualizada»."
    )
    return lunes.isoformat()


def main() -> int:
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument(
        "--descargar", action="store_true", help="respaldar y descargar los datos del día"
    )
    analizador.add_argument("--guardar-fecha", type=Path, help="archivo donde dejar el día a simular")
    args = analizador.parse_args()

    url_real = obtener_configuracion().database_url or ""
    if not url_real.endswith(f"/{BASE_REAL}"):
        print(f"El .env debe apuntar a {BASE_REAL}; no se hace nada.", file=sys.stderr)
        return 1

    if args.descargar:
        print("Respaldando sart_real...")
        if not _correr(sys.executable, "-m", "sart.respaldo", "crear"):
            print("No se pudo respaldar: no se descargan datos.", file=sys.stderr)
        else:
            print("Descargando los datos del día (unos 3 minutos)...")
            if not _correr(sys.executable, "-m", "sart.tareas.descarga"):
                print("AVISO: la descarga falló (¿sin internet?). Se sigue con los datos que había.")

    print("Recreando la copia de ensayo desde sart_real...")
    recrear_ensayo()
    url_ensayo = url_real.removesuffix(BASE_REAL) + BASE_ENSAYO
    fecha = fecha_a_simular(url_ensayo)
    print("Corrida del lunes en la copia (pronóstico de la semana)...")
    entorno = {**os.environ, "DATABASE_URL": url_ensayo, "SART_FECHA_DEMO": fecha}
    if not fecha:
        entorno.pop("SART_FECHA_DEMO")
    if not _correr(sys.executable, "-m", "sart.tareas", "semanal", entorno=entorno):
        print("AVISO: la corrida falló; la web mostrará el último pronóstico guardado.")
    print("Mailpit vacío." if vaciar_mailpit() else "AVISO: Mailpit no responde en http://localhost:8025.")
    if args.guardar_fecha:
        args.guardar_fecha.write_text(fecha, encoding="ascii")
    return 0


if __name__ == "__main__":
    sys.exit(main())
