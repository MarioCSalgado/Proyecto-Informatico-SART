"""Reglas del alta y del estado de las cuentas (RF-16, RF-9, §5.1, RNF-S-1, RNF-S-2). Lógica pura: no toca la
base de datos.

La versión vigente del texto de §5.3 y el largo mínimo de la contraseña se reciben como argumentos; vienen de
``config/parametros.yaml`` (sección ``cuentas``, RNF-M-4).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from sart.dominio.roles import Rol

# Validación de forma, no de existencia: algo@dominio.tld, sin espacios ni dos arrobas.
_FORMA_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ErrorAltaCuenta(ValueError):
    """Los datos no permiten crear la cuenta. El mensaje se puede mostrar al administrador."""


class SinAceptacion(ErrorAltaCuenta):
    """RF-16 E1: el funcionario no aceptó la finalidad vigente; no se crea la cuenta ni se guarda nada."""


@dataclass(frozen=True)
class Aceptacion:
    """Constancia de que el funcionario aceptó el texto de §5.3: versión, fecha y hora (RF-16)."""

    version_texto: str
    aceptada_en: datetime


@dataclass(frozen=True)
class AltaValidada:
    """Datos de una cuenta listos para guardar (la contraseña se hashea al guardar, no aquí)."""

    nombre: str
    correo: str
    rol: Rol
    aceptacion: Aceptacion


def normalizar_correo(correo: str) -> str:
    """Correo sin espacios en los bordes y en minúsculas: el correo único (§5.1) no depende de mayúsculas."""
    return correo.strip().lower()


def validar_alta(
    *,
    nombre: str,
    correo: str,
    rol: str | Rol,
    contrasena: str,
    aceptacion: Aceptacion | None,
    version_vigente: str,
    largo_minimo: int,
) -> AltaValidada:
    """Revisa los datos de una cuenta nueva y lanza ``ErrorAltaCuenta`` con el primer problema.

    La aceptación se revisa primero (RF-16 E1, TC-16): sin ella no se sigue mirando nada.
    """
    if aceptacion is None:
        raise SinAceptacion(
            "El funcionario no ha aceptado la finalidad del tratamiento de datos (§5.3): "
            "no se crea la cuenta."
        )
    if aceptacion.version_texto != version_vigente:
        raise SinAceptacion(
            f"La aceptación es de la versión {aceptacion.version_texto} del texto, pero la vigente es la "
            f"{version_vigente}: el funcionario debe aceptar la versión vigente."
        )

    nombre = nombre.strip()
    if not nombre:
        raise ErrorAltaCuenta("El nombre es obligatorio.")

    correo = normalizar_correo(correo)
    if not _FORMA_CORREO.match(correo):
        raise ErrorAltaCuenta(f"El correo «{correo}» no es válido.")

    try:
        rol = Rol(rol)
    except ValueError:
        validos = ", ".join(r.value for r in Rol)
        raise ErrorAltaCuenta(f"El rol «{rol}» no existe; debe ser uno de: {validos}.") from None

    validar_contrasena(contrasena, largo_minimo)

    return AltaValidada(nombre=nombre, correo=correo, rol=rol, aceptacion=aceptacion)


def validar_contrasena(contrasena: str, largo_minimo: int) -> None:
    """RNF-S-1: largo mínimo de ``cuentas.largo_minimo_contrasena``. Se usa al crear y al restablecer."""
    if len(contrasena) < largo_minimo:
        raise ErrorAltaCuenta(f"La contraseña debe tener al menos {largo_minimo} caracteres.")


class ErrorEstadoCuenta(ValueError):
    """La cuenta no admite ese cambio de estado (RF-9, #67). El mensaje se puede mostrar al administrador."""


def revisar_suspension(*, ya_suspendida: bool, es_la_propia: bool) -> None:
    """RF-9 (#67): el administrador no se suspende a sí mismo, así siempre queda uno activo; tampoco se
    suspende dos veces, para no perder la fecha original de la suspensión."""
    if es_la_propia:
        raise ErrorEstadoCuenta("No puede suspender su propia cuenta.")
    if ya_suspendida:
        raise ErrorEstadoCuenta("La cuenta ya está suspendida.")


def revisar_reactivacion(*, ya_suspendida: bool) -> None:
    """RF-9 (#67): solo se reactiva una cuenta suspendida."""
    if not ya_suspendida:
        raise ErrorEstadoCuenta("La cuenta ya está activa.")
