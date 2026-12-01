"""Umbrales de atención y alerta por centro (RB-3, RF-3, RF-9), con historia y auditoría (RNF-S-4).

El cálculo de los percentiles (RB-3) es de la parte 5; aquí solo se guardan. Un umbral fijado a mano por el
administrador se respeta en los recálculos hasta que él mismo lo cambie (pendientes #21).
"""

from __future__ import annotations

import math

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from sart.db.auditoria import registrar_auditoria
from sart.db.modelos import CentroSalud, UmbralCentro, Usuario
from sart.dominio.umbrales import UmbralCalculado
from sart.dominio.valores import OrigenUmbral


class ErrorUmbral(ValueError):
    """El umbral no se puede guardar. El mensaje se puede mostrar al administrador."""


def umbral_vigente(sesion: Session, centro_id: int, *, bloquear: bool = False) -> UmbralCentro | None:
    if bloquear:
        _bloquear_centro(sesion, centro_id)
    return sesion.scalar(
        select(UmbralCentro).where(UmbralCentro.centro_id == centro_id, UmbralCentro.vigente.is_(True))
    )


def _bloquear_centro(sesion: Session, centro_id: int) -> None:
    # La fila del centro existe aun si todavía no hay un umbral vigente que bloquear.
    centro = sesion.scalar(
        select(CentroSalud.id).where(CentroSalud.id == centro_id).with_for_update(key_share=True)
    )
    if centro is None:
        raise ErrorUmbral("No existe el centro que se quiere configurar.")


def _resumen(umbral: UmbralCentro | None) -> dict | None:
    if umbral is None:
        return None
    return {
        "umbral_atencion": umbral.umbral_atencion,
        "umbral_alerta": umbral.umbral_alerta,
        "origen": umbral.origen.value,
    }


def _retirar_vigente(sesion: Session, centro_id: int) -> None:
    sesion.execute(
        update(UmbralCentro)
        .where(UmbralCentro.centro_id == centro_id, UmbralCentro.vigente.is_(True))
        .values(vigente=False)
    )


def guardar_umbrales_calculados(
    sesion: Session, umbrales: dict[int, tuple[float, float]], *, anios_usados: str | dict[int, str],
    confirmar: bool = True, anio_ciclo: int | None = None,
) -> dict[str, int]:
    """Guarda los umbrales calculados por RB-3 ({centro_id: (atención, alerta)}). No pisa los manuales."""
    resumen = {"guardados": 0, "manuales_respetados": 0}
    # Adquirir los bloqueos en el mismo orden si coinciden dos recálculos.
    for centro_id, (atencion, alerta) in sorted(umbrales.items()):
        _bloquear_centro(sesion, centro_id)
        anterior = umbral_vigente(sesion, centro_id)
        if anterior is not None and anterior.origen is OrigenUmbral.MANUAL:
            resumen["manuales_respetados"] += 1
            continue
        _validar_valores(atencion, alerta)
        _retirar_vigente(sesion, centro_id)
        descripcion = anios_usados[centro_id] if isinstance(anios_usados, dict) else anios_usados
        nuevo = UmbralCentro(
            centro_id=centro_id,
            umbral_atencion=atencion,
            umbral_alerta=alerta,
            origen=OrigenUmbral.CALCULADO,
            anios_usados=descripcion,
        )
        sesion.add(nuevo)
        registrar_auditoria(
            sesion,
            autor=None,
            accion="recalculo_umbral",
            entidad="centro_salud",
            entidad_id=centro_id,
            anterior=_resumen(anterior),
            nuevo={
                **_resumen(nuevo),
                "operacion": "recalculo_anual" if anio_ciclo is not None else "recalculo_extraordinario",
                **({"anio_ciclo": anio_ciclo} if anio_ciclo is not None else {}),
            },
            motivo=f"RB-3 con {descripcion}",
        )
        resumen["guardados"] += 1
    if confirmar:
        sesion.commit()
    else:
        sesion.flush()
    return resumen


def guardar_umbral_restablecido(
    sesion: Session, centro_id: int, calculado: UmbralCalculado, *, autor: Usuario, motivo: str
) -> UmbralCentro:
    """RF-9: sustituye explícitamente un manual. El servicio confirma junto con las marcas RB-4."""
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErrorUmbral("El motivo del cambio es obligatorio.")
    _validar_valores(calculado.atencion, calculado.alerta)
    anterior = umbral_vigente(sesion, centro_id, bloquear=True)
    if anterior is None:
        raise ErrorUmbral("El centro no tiene un umbral vigente que restablecer.")
    if anterior.origen is OrigenUmbral.CALCULADO:
        return anterior
    valores_anteriores = _resumen(anterior)
    _retirar_vigente(sesion, centro_id)
    nuevo = UmbralCentro(
        centro_id=centro_id,
        umbral_atencion=calculado.atencion,
        umbral_alerta=calculado.alerta,
        origen=OrigenUmbral.CALCULADO,
        anios_usados=calculado.descripcion,
        autor_id=autor.id,
        motivo=motivo,
    )
    sesion.add(nuevo)
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="recalculo_umbral",
        entidad="centro_salud",
        entidad_id=centro_id,
        anterior=valores_anteriores,
        nuevo={
            **_resumen(nuevo),
            "anios_usados": calculado.descripcion,
            "operacion": "restablecer_calculo_automatico",
        },
        motivo=motivo,
    )
    sesion.flush()
    return nuevo


def _validar_valores(atencion: float, alerta: float) -> None:
    if not math.isfinite(atencion) or not math.isfinite(alerta):
        raise ErrorUmbral("Los umbrales deben ser números finitos.")
    if atencion < 0 or alerta < 0:
        raise ErrorUmbral("Un umbral no puede ser negativo.")
    if atencion > alerta:
        raise ErrorUmbral("El umbral de atención debe ser menor o igual que el de alerta.")


def fijar_umbral_manual(
    sesion: Session, centro_id: int, atencion: float, alerta: float, *, autor: Usuario, motivo: str
) -> UmbralCentro:
    """RF-9: el administrador corrige los umbrales de un centro. Queda auditado (RNF-S-4)."""
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErrorUmbral("El motivo del cambio es obligatorio.")
    _validar_valores(atencion, alerta)

    _bloquear_centro(sesion, centro_id)
    resumen_anterior = _resumen(umbral_vigente(sesion, centro_id))
    _retirar_vigente(sesion, centro_id)
    nuevo = UmbralCentro(
        centro_id=centro_id,
        umbral_atencion=atencion,
        umbral_alerta=alerta,
        origen=OrigenUmbral.MANUAL,
        motivo=motivo,
        autor_id=autor.id,
    )
    sesion.add(nuevo)
    registrar_auditoria(
        sesion,
        autor=autor,
        accion="cambio_umbral",
        entidad="centro_salud",
        entidad_id=centro_id,
        anterior=resumen_anterior,
        nuevo=_resumen(nuevo),
        motivo=motivo,
    )
    sesion.commit()
    return nuevo
