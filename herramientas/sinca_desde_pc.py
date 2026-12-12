"""Baja el MP2,5 de SINCA en este PC y lo carga en el servidor (RF-1, RF-4, pendientes #74).

SINCA bloquea las IP de servidor (Azure, GitHub, etc.) pero responde a conexiones de hogar. Este script
corre en un PC (Programador de tareas de Windows, una vez al día): baja los últimos
``descarga.sinca.dias_desde_pc`` días de cada estación, los valida, los copia por SSH a
``/opt/sart/datos/sinca_pc`` y los carga con ``python -m sart.tareas.sinca_desde_pc``. Completa lo que
WAQI no trajo y reemplaza sus valores por los oficiales.

Uso (desde la raíz del repo, con el venv del backend):
    backend/.venv/Scripts/python herramientas/sinca_desde_pc.py --vm sart@IP --llave RUTA_LLAVE_SSH
"""

from __future__ import annotations

import argparse
import io
import subprocess
import sys
import tarfile
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from sart.parametros import cargar_parametros
from sart.tareas.descarga import _validar_sinca, descargar_http, url_sinca

CARPETA_VM = "/opt/sart/datos/sinca_pc"  # /app/datos/sinca_pc dentro del contenedor


def bajar(carpeta: Path, hoy: date) -> list[Path]:
    parametros = cargar_parametros()
    cfg = parametros["descarga"]["sinca"]
    hasta = hoy - timedelta(days=int(cfg["retraso_dias"]))
    desde = hoy - timedelta(days=int(cfg["dias_desde_pc"]))
    archivos = []
    for nombre, url in cfg["estaciones"].items():
        ruta = carpeta / f"{nombre}.csv"
        try:
            descargar_http(
                url_sinca(url, desde=desde, hasta=hasta),
                ruta,
                timeout=float(parametros["descarga"]["timeout_segundos"]),
                maximo_bytes=int(parametros["descarga"]["maximo_bytes"]),
            )
            _validar_sinca(ruta)
            archivos.append(ruta)
        except (OSError, ValueError) as error:
            print(f"  {nombre}: no se pudo bajar ({error})")
            ruta.unlink(missing_ok=True)
    return archivos


def enviar_y_cargar(archivos: list[Path], vm: str, llave: str) -> int:
    paquete = io.BytesIO()
    with tarfile.open(fileobj=paquete, mode="w") as tar:
        for ruta in archivos:
            tar.add(ruta, arcname=ruta.name)
    remoto = (
        f"rm -rf {CARPETA_VM} && mkdir -p {CARPETA_VM} && tar -xf - -C {CARPETA_VM} && cd /opt/sart && "
        "sudo docker compose exec -T planificador python -m sart.tareas.sinca_desde_pc /app/datos/sinca_pc"
    )
    ssh = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-i", llave, vm, remoto]
    return subprocess.run(ssh, input=paquete.getvalue(), check=False).returncode


def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("--vm", required=True, help="usuario@IP del servidor")
    analizador.add_argument("--llave", required=True, help="llave SSH privada del servidor")
    args = analizador.parse_args(argv)
    print(f"{datetime.now():%Y-%m-%d %H:%M} · SINCA desde el PC")
    with tempfile.TemporaryDirectory() as temporal:
        archivos = bajar(Path(temporal), date.today())
        if not archivos:
            print("  Ninguna estación respondió; se reintenta en la próxima corrida.")
            return 1
        print(f"  {len(archivos)} estaciones bajadas; enviando al servidor…")
        codigo = enviar_y_cargar(archivos, args.vm, args.llave)
    print("  listo" if codigo == 0 else f"  la carga en el servidor falló (código {codigo})")
    return codigo


if __name__ == "__main__":
    sys.exit(main())
