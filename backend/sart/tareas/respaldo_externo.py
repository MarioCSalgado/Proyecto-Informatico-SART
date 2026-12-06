
"""Cifrado y almacenamiento externo de respaldos en R2 (RNF-D-2).

El formato cifrado contiene:
- Identificador de formato y versión.
- Nonce aleatorio de 12 bytes.
- Contenido cifrado AES-256-GCM.
- Etiqueta de autenticación GCM de 16 bytes.

La clave nunca se almacena en R2.
"""

from __future__ import annotations

import base64
import hashlib
import os
import tempfile
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from sart.configuracion import obtener_configuracion

MAGIA = b"SART-R2-AESGCM\x01"
LARGO_NONCE = 12
LARGO_TAG = 16
TAMANO_BLOQUE = 1024 * 1024
PREFIJO_OBJETOS = "sart/respaldos/"


class ErrorRespaldoExterno(RuntimeError):
    """Error de cifrado, conexión, transferencia o verificación de R2."""


def _clave_cifrado() -> bytes:
    """Obtiene y valida la clave AES-256 codificada en Base64."""
    valor = obtener_configuracion().respaldo_encryption_key
    if not valor:
        raise ErrorRespaldoExterno(
            "Falta RESPALDO_ENCRYPTION_KEY en el archivo .env."
        )

    try:
        clave = base64.b64decode(valor, validate=True)
    except ValueError as error:
        raise ErrorRespaldoExterno(
            "RESPALDO_ENCRYPTION_KEY no contiene Base64 válido."
        ) from error

    if len(clave) != 32:
        raise ErrorRespaldoExterno(
            "RESPALDO_ENCRYPTION_KEY debe representar exactamente 32 bytes."
        )
    return clave


def cifrar_archivo(origen: Path, destino: Path) -> Path:
    """Cifra un respaldo por bloques y escribe un archivo AES-256-GCM."""
    origen = Path(origen)
    destino = Path(destino)

    if not origen.is_file():
        raise ErrorRespaldoExterno(f"No existe el respaldo local: {origen}")

    nonce = os.urandom(LARGO_NONCE)
    cifrador = Cipher(
        algorithms.AES(_clave_cifrado()),
        modes.GCM(nonce),
    ).encryptor()

    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(f"{destino.name}.temporal")

    try:
        with origen.open("rb") as entrada, temporal.open("wb") as salida:
            salida.write(MAGIA)
            salida.write(nonce)

            while bloque := entrada.read(TAMANO_BLOQUE):
                salida.write(cifrador.update(bloque))

            salida.write(cifrador.finalize())
            salida.write(cifrador.tag)

        temporal.replace(destino)
        return destino
    except Exception:
        temporal.unlink(missing_ok=True)
        raise


def descifrar_archivo(origen: Path, destino: Path) -> Path:
    """Descifra y autentica un respaldo. No deja un archivo parcial si falla."""
    origen = Path(origen)
    destino = Path(destino)

    if not origen.is_file():
        raise ErrorRespaldoExterno(f"No existe el archivo cifrado: {origen}")

    temporal = destino.with_name(f"{destino.name}.temporal")
    tamano = origen.stat().st_size
    largo_cabecera = len(MAGIA) + LARGO_NONCE

    if tamano < largo_cabecera + LARGO_TAG:
        raise ErrorRespaldoExterno("El archivo cifrado está incompleto.")

    try:
        with origen.open("rb") as entrada:
            if entrada.read(len(MAGIA)) != MAGIA:
                raise ErrorRespaldoExterno(
                    "Formato de respaldo cifrado desconocido o incompatible."
                )

            nonce = entrada.read(LARGO_NONCE)
            entrada.seek(-LARGO_TAG, os.SEEK_END)
            etiqueta = entrada.read(LARGO_TAG)

            descifrador = Cipher(
                algorithms.AES(_clave_cifrado()),
                modes.GCM(nonce, etiqueta),
            ).decryptor()

            entrada.seek(largo_cabecera)
            bytes_cifrados = tamano - largo_cabecera - LARGO_TAG

            destino.parent.mkdir(parents=True, exist_ok=True)
            with temporal.open("wb") as salida:
                restantes = bytes_cifrados
                while restantes:
                    bloque = entrada.read(min(TAMANO_BLOQUE, restantes))
                    if not bloque:
                        raise ErrorRespaldoExterno(
                            "El archivo cifrado terminó antes de lo esperado."
                        )
                    salida.write(descifrador.update(bloque))
                    restantes -= len(bloque)

                salida.write(descifrador.finalize())

        temporal.replace(destino)
        return destino

    except InvalidTag as error:
        temporal.unlink(missing_ok=True)
        raise ErrorRespaldoExterno(
            "Falló la autenticación del respaldo: clave incorrecta o archivo alterado."
        ) from error
    except Exception:
        temporal.unlink(missing_ok=True)
        raise


def _cliente_r2():
    """Construye el cliente S3 compatible con Cloudflare R2."""
    configuracion = obtener_configuracion()
    requeridas = {
        "R2_ACCESS_KEY_ID": configuracion.r2_access_key_id,
        "R2_SECRET_ACCESS_KEY": configuracion.r2_secret_access_key,
        "R2_ENDPOINT_URL": configuracion.r2_endpoint_url,
        "R2_BUCKET_NAME": configuracion.r2_bucket_name,
    }
    faltantes = [nombre for nombre, valor in requeridas.items() if not valor]
    if faltantes:
        raise ErrorRespaldoExterno(
            "Falta configurar: " + ", ".join(faltantes)
        )

    cliente = boto3.client(
        "s3",
        endpoint_url=configuracion.r2_endpoint_url,
        aws_access_key_id=configuracion.r2_access_key_id,
        aws_secret_access_key=configuracion.r2_secret_access_key,
        region_name="auto",
    )
    return cliente, configuracion.r2_bucket_name


def _sha256(archivo: Path) -> str:
    """Calcula SHA-256 por bloques sin cargar el archivo completo en memoria."""
    resumen = hashlib.sha256()
    with Path(archivo).open("rb") as entrada:
        while bloque := entrada.read(TAMANO_BLOQUE):
            resumen.update(bloque)
    return resumen.hexdigest()


def subir_respaldo(archivo: Path) -> str:
    """Cifra, sube y verifica el respaldo. Devuelve la clave del objeto remoto."""
    archivo = Path(archivo)
    if not archivo.is_file():
        raise ErrorRespaldoExterno(f"No existe el respaldo local: {archivo}")

    cliente, bucket = _cliente_r2()
    nombre_cifrado = f"{archivo.name}.enc"
    clave_objeto = f"{PREFIJO_OBJETOS}{nombre_cifrado}"

    descriptor, ruta_temporal = tempfile.mkstemp(
        prefix="sart-respaldo-",
        suffix=".enc",
        dir=archivo.parent,
    )
    os.close(descriptor)
    cifrado = Path(ruta_temporal)

    try:
        cifrar_archivo(archivo, cifrado)
        hash_cifrado = _sha256(cifrado)
        tamano_cifrado = cifrado.stat().st_size

        cliente.upload_file(
            str(cifrado),
            bucket,
            clave_objeto,
            ExtraArgs={
                "ContentType": "application/octet-stream",
                "Metadata": {
                    "sha256": hash_cifrado,
                    "archivo-original": archivo.name,
                },
            },
        )

        remoto = cliente.head_object(Bucket=bucket, Key=clave_objeto)
        metadata = remoto.get("Metadata", {})

        if remoto.get("ContentLength") != tamano_cifrado:
            raise ErrorRespaldoExterno(
                "La verificación de R2 falló: el tamaño remoto no coincide."
            )

        if metadata.get("sha256") != hash_cifrado:
            raise ErrorRespaldoExterno(
                "La verificación de R2 falló: SHA-256 remoto no coincide."
            )

        return clave_objeto

    except (BotoCoreError, ClientError) as error:
        raise ErrorRespaldoExterno(
            f"No se pudo transferir o verificar el respaldo en R2: {error}"
        ) from error
    finally:
        cifrado.unlink(missing_ok=True)


def listar_respaldos_remotos() -> list[dict]:
    """Devuelve los respaldos cifrados remotos, ordenados del más antiguo al más reciente."""
    cliente, bucket = _cliente_r2()
    objetos: list[dict] = []
    paginador = cliente.get_paginator("list_objects_v2")

    try:
        for pagina in paginador.paginate(Bucket=bucket, Prefix=PREFIJO_OBJETOS):
            for objeto in pagina.get("Contents", []):
                clave = objeto.get("Key", "")
                if clave.endswith(".dump.enc"):
                    objetos.append(objeto)
    except (BotoCoreError, ClientError) as error:
        raise ErrorRespaldoExterno(
            f"No se pudieron listar los respaldos remotos: {error}"
        ) from error

    return sorted(
        objetos,
        key=lambda objeto: objeto["LastModified"],
    )


def podar_respaldos_remotos(conservar: int) -> list[str]:
    """Conserva los respaldos remotos más recientes y elimina los anteriores."""
    if conservar < 1:
        raise ValueError("Debe conservarse al menos un respaldo remoto.")

    cliente, bucket = _cliente_r2()
    objetos = listar_respaldos_remotos()
    borrar = objetos[: max(0, len(objetos) - conservar)]
    eliminados: list[str] = []

    try:
        for objeto in borrar:
            clave = objeto["Key"]
            cliente.delete_object(Bucket=bucket, Key=clave)
            eliminados.append(clave)
    except (BotoCoreError, ClientError) as error:
        raise ErrorRespaldoExterno(
            f"No se pudo completar la retención de respaldos remotos: {error}"
        ) from error

    return eliminados


def descargar_respaldo_remoto(clave_objeto: str, destino: Path) -> Path:
    """Descarga un objeto cifrado, verifica su SHA-256 y lo descifra."""
    if not clave_objeto.startswith(PREFIJO_OBJETOS) or not clave_objeto.endswith(".dump.enc"):
        raise ErrorRespaldoExterno("La clave del objeto remoto no corresponde a un respaldo SART.")

    cliente, bucket = _cliente_r2()
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)

    descriptor, ruta_temporal = tempfile.mkstemp(
        prefix="sart-descarga-",
        suffix=".enc",
        dir=destino.parent,
    )
    os.close(descriptor)
    cifrado = Path(ruta_temporal)

    try:
        try:
            cliente.download_file(bucket, clave_objeto, str(cifrado))
            remoto = cliente.head_object(Bucket=bucket, Key=clave_objeto)
        except (BotoCoreError, ClientError) as error:
            raise ErrorRespaldoExterno(
                f"No se pudo descargar el respaldo desde R2: {error}"
            ) from error

        if remoto.get("ContentLength") != cifrado.stat().st_size:
            raise ErrorRespaldoExterno(
                "La descarga no coincide con el tamaño informado por R2."
            )

        hash_esperado = remoto.get("Metadata", {}).get("sha256")
        if not hash_esperado or _sha256(cifrado) != hash_esperado:
            raise ErrorRespaldoExterno(
                "La descarga no supera la verificación SHA-256."
            )

        return descifrar_archivo(cifrado, destino)

    finally:
        cifrado.unlink(missing_ok=True)
