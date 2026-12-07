"""Alta, baja, suspensión, centros y búsqueda de cuentas en la base (RF-9, RF-16, RNF-S-1, RNF-S-4)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sart.db.auditoria import registrar_auditoria
from sart.db.modelos import AceptacionFinalidad, CentroSalud, Usuario
from sart.dominio.contrasenas import hashear
from sart.dominio.cuentas import (
    Aceptacion,
    ErrorAltaCuenta,
    normalizar_correo,
    revisar_reactivacion,
    revisar_suspension,
    validar_alta,
    validar_contrasena,
)
from sart.dominio.roles import Rol
from sart.parametros import cargar_parametros


def dar_de_alta(
    sesion: Session,
    *,
    nombre: str,
    correo: str,
    rol: str | Rol,
    contrasena: str,
    aceptacion: Aceptacion | None,
    parametros: dict[str, Any] | None = None,
    centros: Iterable[CentroSalud] = (),
    autor: Usuario | None = None,
) -> Usuario:
    """Crea la cuenta, su constancia de aceptación y sus centros (RF-9) en una sola transacción (RF-16).

    El alta queda en la auditoría solo con el rol, los centros y la versión aceptada: sin nombre ni correo
    (RNF-S-4). Si falta la aceptación o algún dato es inválido, lanza ``ErrorAltaCuenta`` antes de escribir
    nada (TC-16).
    """
    cuentas = (parametros or cargar_parametros())["cuentas"]
    alta = validar_alta(
        nombre=nombre,
        correo=correo,
        rol=rol,
        contrasena=contrasena,
        aceptacion=aceptacion,
        version_vigente=str(cuentas["version_texto_finalidad"]),
        largo_minimo=int(cuentas["largo_minimo_contrasena"]),
    )
    if buscar_por_correo(sesion, alta.correo) is not None:
        raise ErrorAltaCuenta(f"Ya existe una cuenta con el correo {alta.correo}.")

    usuario = Usuario(
        nombre=alta.nombre, correo=alta.correo, rol=alta.rol, hash_contrasena=hashear(contrasena)
    )
    usuario.aceptaciones.append(
        AceptacionFinalidad(
            version_texto=alta.aceptacion.version_texto, aceptada_en=alta.aceptacion.aceptada_en
        )
    )
    usuario.centros.extend(centros)
    sesion.add(usuario)
    try:
        sesion.flush()
        registrar_auditoria(
            sesion,
            autor=autor,
            accion="crear_cuenta",
            entidad="usuario",
            entidad_id=usuario.id,
            nuevo={
                "rol": alta.rol.value,
                "centros": _codigos(usuario),
                "version_finalidad": alta.aceptacion.version_texto,
            },
        )
        sesion.commit()
    except IntegrityError:  # otra alta con el mismo correo entró entre la búsqueda y el commit
        sesion.rollback()
        raise ErrorAltaCuenta(f"Ya existe una cuenta con el correo {alta.correo}.") from None
    return usuario


def buscar_por_correo(sesion: Session, correo: str) -> Usuario | None:
    return sesion.scalar(select(Usuario).where(Usuario.correo == normalizar_correo(correo)))


def restablecer_contrasena(
    sesion: Session,
    correo: str,
    contrasena: str,
    *,
    autor: Usuario | None = None,
    parametros: dict[str, Any] | None = None,
) -> Usuario:
    """Cambia la contraseña de una cuenta (pendientes #23). Queda en la auditoría sin la clave (RNF-S-4)."""
    usuario = buscar_por_correo(sesion, correo)
    if usuario is None:
        raise ErrorAltaCuenta(f"No existe una cuenta con el correo {correo}.")
    largo_minimo = int((parametros or cargar_parametros())["cuentas"]["largo_minimo_contrasena"])
    validar_contrasena(contrasena, largo_minimo)
    usuario.hash_contrasena = hashear(contrasena)
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="restablecer_clave",
        entidad="usuario",
        entidad_id=usuario.id,
        nuevo={"contrasena": "restablecida"},
    )
    sesion.commit()
    return usuario


def _codigos(usuario: Usuario) -> list[int]:
    return sorted(c.codigo_deis for c in usuario.centros)


def buscar_centros(sesion: Session, codigos: Iterable[int]) -> list[CentroSalud]:
    """Centros por su código DEIS; si alguno no existe, ``ErrorAltaCuenta`` sin cambiar nada (RF-9)."""
    codigos = set(codigos)
    centros = list(sesion.scalars(select(CentroSalud).where(CentroSalud.codigo_deis.in_(codigos))))
    faltan = sorted(codigos - {c.codigo_deis for c in centros})
    if faltan:
        raise ErrorAltaCuenta(f"No existen los centros con código DEIS {', '.join(map(str, faltan))}.")
    return centros


def asignar_centros(
    sesion: Session, usuario: Usuario, codigos: Iterable[int], *, autor: Usuario | None = None
) -> Usuario:
    """Reemplaza los centros asignados (RF-9); la auditoría guarda los códigos de antes y de ahora."""
    centros = buscar_centros(sesion, codigos)
    anterior = _codigos(usuario)
    usuario.centros = centros
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="asignar_centros",
        entidad="usuario",
        entidad_id=usuario.id,
        anterior=anterior,
        nuevo=_codigos(usuario),
    )
    sesion.commit()
    return usuario


def dar_de_baja(sesion: Session, usuario: Usuario, *, autor: Usuario | None = None) -> None:
    """RF-16 E2: borra la cuenta, su aceptación y sus centros; la auditoría conserva solo el id y el rol."""
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="baja_cuenta",
        entidad="usuario",
        entidad_id=usuario.id,
        anterior={"rol": usuario.rol.value},
    )
    usuario.aceptaciones.clear()  # sin depender del ON DELETE CASCADE de la base
    sesion.delete(usuario)
    sesion.commit()


def suspender_cuenta(
    sesion: Session, usuario: Usuario, *, autor: Usuario | None = None, ahora: datetime | None = None
) -> Usuario:
    """RF-9 (pendientes #67): suspende la cuenta sin borrar sus datos, sus centros ni su historial.

    Lanza ``ErrorEstadoCuenta`` si es la cuenta del propio autor o si ya está suspendida, sin cambiar nada. La
    auditoría guarda solo el estado y el rol, sin nombre, correo ni motivo (RNF-S-4).
    """
    revisar_suspension(
        ya_suspendida=not usuario.activa, es_la_propia=autor is not None and autor.id == usuario.id
    )
    usuario.suspendida_en = ahora or datetime.now(UTC)
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="suspender_cuenta",
        entidad="usuario",
        entidad_id=usuario.id,
        anterior={"estado": "activa"},
        nuevo={"estado": "suspendida", "rol": usuario.rol.value},
    )
    sesion.commit()
    return usuario


def reactivar_cuenta(sesion: Session, usuario: Usuario, *, autor: Usuario | None = None) -> Usuario:
    """RF-9 (pendientes #67): devuelve el acceso a una cuenta suspendida. No cambia la clave, el MFA ni los
    centros. Lanza ``ErrorEstadoCuenta`` si la cuenta ya está activa."""
    revisar_reactivacion(ya_suspendida=not usuario.activa)
    usuario.suspendida_en = None
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="reactivar_cuenta",
        entidad="usuario",
        entidad_id=usuario.id,
        anterior={"estado": "suspendida"},
        nuevo={"estado": "activa", "rol": usuario.rol.value},
    )
    sesion.commit()
    return usuario


@dataclass(frozen=True)
class AvisoSuspension:
    """Lo que queda sin responsable activo si se suspende una cuenta (pendientes #70). Solo avisa: no bloquea,
    porque el Subdirector recibe todas las alertas y una suspensión puede ser urgente."""

    centros_sin_jefatura: list[int]  # códigos DEIS que se quedan sin otra jefatura activa
    sin_subdirector: bool  # la cuenta es el único Subdirector activo


def aviso_de_suspension(sesion: Session, usuario: Usuario) -> AvisoSuspension:
    """Aviso de continuidad que la web muestra antes de confirmar la suspensión (pendientes #70)."""
    if usuario.rol is Rol.JEFATURA:
        centros_sin_jefatura = sorted(
            centro.codigo_deis
            for centro in usuario.centros
            if not any(
                otra.id != usuario.id and otra.rol is Rol.JEFATURA and otra.activa
                for otra in centro.usuarios
            )
        )
        return AvisoSuspension(centros_sin_jefatura=centros_sin_jefatura, sin_subdirector=False)
    if usuario.rol is Rol.SUBDIRECTOR:
        otros = sesion.scalars(
            select(Usuario.id).where(
                Usuario.rol == Rol.SUBDIRECTOR, Usuario.activa, Usuario.id != usuario.id
            )
        ).first()
        return AvisoSuspension(centros_sin_jefatura=[], sin_subdirector=otros is None)
    return AvisoSuspension(centros_sin_jefatura=[], sin_subdirector=False)
