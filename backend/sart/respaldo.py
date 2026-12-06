"""Comando de respaldo y restauración de la base (RNF-D-2, TC-14).

Uso, desde ``backend/``::

    .venv/Scripts/python -m sart.respaldo crear                          # diario, 04:30 (horarios.respaldo)
    .venv/Scripts/python -m sart.respaldo listar
    .venv/Scripts/python -m sart.respaldo restaurar ARCHIVO --confirmar  # REEMPLAZA el contenido de la base

Después de restaurar hay que volver a cargar las fuentes públicas (``python -m sart.catalogo cargar …``).
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from sart.configuracion import RAIZ_REPOSITORIO, obtener_configuracion
from sart.db.sesion import SinBaseDeDatos, crear_motor, url_base_de_datos
from sart.parametros import ErrorParametros, cargar_parametros
from sart.tareas.corridas import registrar_corrida
from sart.tareas.notificaciones import enviar_correo_smtp
from sart.tareas.respaldo import ErrorRespaldo, crear_respaldo, podar_respaldos, respaldos, restaurar_respaldo
from sart.tareas.respaldo_externo import (
    ErrorRespaldoExterno,
    descargar_respaldo_remoto,
    podar_respaldos_remotos,
    subir_respaldo,
)


def _restaurar_r2(objeto: str, confirmado: bool) -> int:
    base = make_url(url_base_de_datos()).database

    if not confirmado:
        print(
            f"Esto descargará y descifrará un respaldo remoto y REEMPLAZARÁ "
            f"todo el contenido de la base «{base}». "
            "Repita el comando con --confirmar si está seguro.",
            file=sys.stderr,
        )
        return 2

    inicio = time.monotonic()
    carpeta = _carpeta()
    carpeta.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix="restauracion-r2-",
        dir=carpeta,
    ) as temporal:
        archivo = Path(temporal) / "restauracion.dump"

        descargar_respaldo_remoto(objeto, archivo)
        restaurar_respaldo(url_base_de_datos(), archivo)

    print(
        f"Base «{base}» restaurada desde R2 en "
        f"{time.monotonic() - inicio:.0f} s. "
        "Falta volver a cargar las fuentes públicas: "
        "python -m sart.catalogo cargar …"
    )
    return 0


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    analizador = argparse.ArgumentParser(prog="python -m sart.respaldo", description="Respaldo de la base.")
    acciones = analizador.add_subparsers(dest="accion", required=True)
    acciones.add_parser("crear", help="respalda la base y borra los respaldos más antiguos")
    acciones.add_parser("listar", help="muestra los respaldos guardados")
    restaurar = acciones.add_parser(
        "restaurar", help="restaura un respaldo (reemplaza el contenido de la base)"
    )
    restaurar.add_argument("archivo", type=Path)
    restaurar.add_argument("--confirmar", action="store_true", help="confirma que se reemplaza la base")

    restauracion_r2 = acciones.add_parser(
        "restaurar-r2",
        help="descarga y restaura un respaldo cifrado de Cloudflare R2",
    )
    restauracion_r2.add_argument(
        "objeto",
        help="clave del objeto remoto, por ejemplo sart/respaldos/archivo.dump.enc",
    )
    restauracion_r2.add_argument(
        "--confirmar",
        action="store_true",
        help="confirma que se reemplaza el contenido de la base",
    )

    return analizador.parse_args(argv)


def _carpeta() -> Path:
    return RAIZ_REPOSITORIO / cargar_parametros()["respaldo"]["carpeta"]


def _notificar_fallo_respaldo(etapa: str, error: Exception) -> None:
    """Avisa por correo si falla el proceso de respaldo, sin ocultar el error original."""
    try:
        destinatario = obtener_configuracion().respaldo_alerta_email

        if not destinatario:
            print(
                "No se envió aviso de respaldo: falta configurar "
                "RESPALDO_ALERTA_EMAIL en .env.",
                file=sys.stderr,
            )
            return

        cuerpo = (
            "El proceso de respaldo diario de SART no se completó.\n\n"
            f"Etapa: {etapa}\n"
            f"Error: {type(error).__name__}: {str(error)[:1000]}\n\n"
            "Se requiere revisar el proceso y verificar que exista "
            "una copia de respaldo válida."
        )

        enviar_correo_smtp(
            destinatario,
            "SART: fallo en respaldo diario",
            cuerpo,
        )

        print("Aviso de fallo de respaldo enviado por correo.")

    except Exception as error_correo:
        print(
            "No se pudo enviar el aviso de fallo de respaldo: "
            f"{type(error_correo).__name__}: {error_correo}",
            file=sys.stderr,
        )

def _crear() -> int:
    etapa = "cargar parámetros del respaldo"
    motor = None

    try:
        parametros = cargar_parametros()["respaldo"]

        etapa = "conectar con la base de datos"
        motor = crear_motor()

        try:
            etapa = "abrir sesión de respaldo"

            with Session(motor) as sesion, registrar_corrida(
                sesion, "respaldo"
            ) as corrida:
                etapa = "crear respaldo local"

                archivo = crear_respaldo(
                    url_base_de_datos(),
                    _carpeta(),
                    parametros["tablas_sin_datos"],
                )

                objeto_remoto = None
                borrados_remotos = []


                if parametros.get("externo", False):
                    etapa = "cifrar, transferir y verificar respaldo en R2"

                    try:
                        objeto_remoto = subir_respaldo(archivo)
                    except ErrorRespaldoExterno as error:
                        if str(error).startswith("Falta configurar: R2_"):
                            print(
                                "ADVERTENCIA: faltan credenciales de R2. "
                                "Se omitirá el respaldo externo y se "
                                "conservará el respaldo local. "
                                f"Detalle: {error}"
                            )
                        else:
                            raise
                    else:
                        etapa = "aplicar retención de respaldos remotos"
                        borrados_remotos = podar_respaldos_remotos(
                            int(parametros["conservar"])
                        )
                else:
                    print(
                        "Almacenamiento externo desactivado: "
                        "se conservará únicamente el respaldo local."
                    )

                etapa = "aplicar retención de respaldos locales"
                borrados_locales = podar_respaldos(
                    _carpeta(),
                    int(parametros["conservar"]),
                )

                corrida.mensaje = (
                    f"local={archivo.name}; remoto={objeto_remoto}"
                )

        finally:
            motor.dispose()

    except Exception as error:
        _notificar_fallo_respaldo(etapa, error)
        raise

    print(
        f"Respaldo local creado: {archivo} "
        f"({archivo.stat().st_size / 1e6:.2f} MB)."
    )
    if objeto_remoto:
        print(f"Respaldo externo verificado: {objeto_remoto}")

    if borrados_remotos:
        print(f"Respaldos remotos eliminados: {len(borrados_remotos)}.")

    if borrados_locales:
        print(
            f"Respaldos locales eliminados: {len(borrados_locales)} "
            f"(se conservan {parametros['conservar']})."
        )

    return 0



def _listar() -> int:
    encontrados = respaldos(_carpeta())
    if not encontrados:
        print(f"No hay respaldos en {_carpeta()}.")
    for archivo in encontrados:
        print(f"{archivo.name}  {archivo.stat().st_size / 1e6:.1f} MB")
    return 0


def _restaurar(archivo: Path, confirmado: bool) -> int:
    base = make_url(url_base_de_datos()).database
    if not archivo.is_file():
        print(f"No existe el archivo {archivo}.", file=sys.stderr)
        return 1
    if not confirmado:
        print(
            f"Esto REEMPLAZA todo el contenido de la base «{base}» por el de {archivo.name}. "
            "Si está seguro, repita el comando con --confirmar.",
            file=sys.stderr,
        )
        return 2
    inicio = time.monotonic()
    restaurar_respaldo(url_base_de_datos(), archivo)
    print(
        f"Base «{base}» restaurada en {time.monotonic() - inicio:.0f} s. Falta volver a cargar las fuentes "
        "públicas: python -m sart.catalogo cargar … (TC-14: todo en 2 h o menos)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    try:
        if args.accion == "restaurar-r2":
            return _restaurar_r2(args.objeto, args.confirmar)
        if args.accion == "crear":
            return _crear()
        if args.accion == "listar":
            return _listar()
        return _restaurar(args.archivo, args.confirmar)
    except (ErrorRespaldo, ErrorParametros, SinBaseDeDatos, ErrorRespaldoExterno) as error:
        print(f"No se completó: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
