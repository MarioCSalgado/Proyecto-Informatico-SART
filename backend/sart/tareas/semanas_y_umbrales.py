"""Tareas sobre las consultas cargadas: marca de semana incompleta (RB-4, RF-1 paso 4, TC-01) y recálculo
anual de umbrales (RB-3, RF-3 paso 1). Leen los parámetros vigentes: YAML + ajustes del administrador
(opción a, #31).

Las consultas que cuentan son las 6 causas J00–J98 de ``ingesta.causas_en_consultas``; el COVID-19 se guarda
como señal viral pero no suma (RF-1, pendientes #26).
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sart.db.modelos import ConsultaSemanal, SemanaCarga, UmbralCentro, Usuario
from sart.db.supuestos import parametros_vigentes
from sart.db.umbrales import (
    ErrorUmbral,
    guardar_umbral_restablecido,
    guardar_umbrales_calculados,
    umbral_vigente,
)
from sart.dominio.semana_completa import evaluar_semanas, ultima_semana_completa
from sart.dominio.semanas import inicio_semana, semana_epidemiologica
from sart.dominio.umbrales import UmbralCalculado, calcular_umbrales, semanas_de_la_ventana
from sart.dominio.valores import OrigenUmbral


class SinSemanasCompletas(ValueError):
    """RB-4: no hay un corte válido; el ciclo anual debe quedar pendiente por falta de datos."""


def totales_semanales(sesion: Session, causas: list[str]) -> dict[int, dict[date, float]]:
    """{centro: {inicio de semana: consultas respiratorias}} a partir de ``consulta_semanal``."""
    filas = sesion.execute(
        select(
            ConsultaSemanal.centro_id,
            ConsultaSemanal.anio,
            ConsultaSemanal.semana,
            func.sum(ConsultaSemanal.cantidad),
        )
        .where(ConsultaSemanal.causa.in_(causas))
        .group_by(ConsultaSemanal.centro_id, ConsultaSemanal.anio, ConsultaSemanal.semana)
    )
    series: dict[int, dict[date, float]] = defaultdict(dict)
    for centro, anio, semana, total in filas:
        series[centro][inicio_semana(anio, semana)] = float(total)
    return dict(series)


def _por_semana(series: dict[int, dict[date, float]]) -> dict[date, dict[int, float]]:
    reportes: dict[date, dict[int, float]] = defaultdict(dict)
    for centro, serie in series.items():
        for semana, total in serie.items():
            reportes[semana][centro] = total
    return dict(reportes)


def marcar_semanas(
    sesion: Session, parametros: dict[str, Any] | None = None, *, confirmar: bool = True
) -> date | None:
    """Evalúa RB-4 y deja la marca en ``semana_carga``. Devuelve la última semana completa."""
    from sart.tareas.carga import _insertar_o_actualizar  # evita la importación circular con carga.py

    parametros = parametros or parametros_vigentes(sesion)
    ingesta = parametros["ingesta"]
    reportes = _por_semana(totales_semanales(sesion, ingesta["causas_en_consultas"]))
    evaluacion = evaluar_semanas(
        reportes,
        cobertura_minima=float(ingesta["cobertura_minima_semana"]),
        semanas_centros_activos=int(ingesta["semanas_centros_activos"]),
        factor_caida_total=float(ingesta["factor_caida_total"]),
        semanas_mediana_previa=int(ingesta["semanas_mediana_previa"]),
    )
    filas = []
    for inicio, completa in evaluacion.items():
        anio, semana = semana_epidemiologica(inicio)
        filas.append(
            {
                "anio": anio,
                "semana": semana,
                "centros_reportados": len(reportes[inicio]),
                "completa": completa,
            }
        )
    _insertar_o_actualizar(
        sesion, SemanaCarga, filas, claves=["anio", "semana"], actualizar=["centros_reportados", "completa"]
    )
    if confirmar:
        sesion.commit()
    return ultima_semana_completa(evaluacion)


def recalcular_umbrales(
    sesion: Session, *, hasta: date | None = None, parametros: dict[str, Any] | None = None
) -> dict[str, Any]:
    """RB-3: p75 y p90 de las últimas 156 semanas válidas de cada centro hasta ``hasta`` (por defecto, la
    última semana completa). No pisa los umbrales fijados a mano (pendientes #32).

    Primero vuelve a marcar las semanas (RB-4): así una semana a medias nunca entra a un umbral, aunque nadie
    haya marcado antes.
    """
    parametros = parametros or parametros_vigentes(sesion)
    umbrales, hasta, centros = _calcular_desde_la_base(sesion, parametros, hasta=hasta)
    resumen = guardar_umbrales_calculados(
        sesion, {c: (u.atencion, u.alerta) for c, u in umbrales.items()},
        anios_usados={c: u.descripcion for c, u in umbrales.items()},
    )
    return {**resumen, "sin_historia": centros - len(umbrales), "hasta": hasta}


def _calcular_desde_la_base(
    sesion: Session, parametros: dict[str, Any], *, hasta: date | None = None, centro_id: int | None = None
) -> tuple[dict[int, UmbralCalculado], date, int]:
    """Prepara RB-3 sin confirmar: marcas y umbrales pertenecen a la misma transacción."""
    ultima_completa = marcar_semanas(sesion, parametros, confirmar=False)
    if hasta is None:
        if ultima_completa is None:
            raise SinSemanasCompletas("No hay semanas completas: primero cargue las consultas.")
        hasta = ultima_completa
    series = totales_semanales(sesion, parametros["ingesta"]["causas_en_consultas"])
    if centro_id is not None:
        series = {centro_id: series[centro_id]} if centro_id in series else {}
    invalidas = {
        inicio_semana(s.anio, s.semana)
        for s in sesion.scalars(select(SemanaCarga).where(SemanaCarga.completa.is_(False)))
    }

    umbrales = calcular_umbrales(
        series,
        hasta=hasta,
        semanas=semanas_de_la_ventana(parametros["umbrales"]["anios_umbral"]),
        anios_excluidos=parametros["modelo"]["anios_excluidos"],
        cuantil_atencion=float(parametros["umbrales"]["cuantil_atencion"]),
        cuantil_alerta=float(parametros["umbrales"]["cuantil_alerta"]),
        minimo_semanas=int(parametros["modelo"]["min_semanas_historia"]),
        semanas_invalidas=invalidas,
    )
    return umbrales, hasta, len(series)


def restablecer_calculo_automatico(
    sesion: Session, centro_id: int, *, autor: Usuario, motivo: str
) -> UmbralCentro:
    """RF-9/RB-3: vuelve al cálculo vigente; no ejecuta ni completa un ciclo anual (#32)."""
    try:
        motivo = (motivo or "").strip()
        if not motivo:
            raise ErrorUmbral("El motivo del cambio es obligatorio.")
        anterior = umbral_vigente(sesion, centro_id)
        if anterior is None:
            raise ErrorUmbral("El centro no tiene un umbral vigente que restablecer.")
        if anterior.origen is OrigenUmbral.CALCULADO:
            return anterior
        parametros = parametros_vigentes(sesion)
        try:
            umbrales, _, _ = _calcular_desde_la_base(sesion, parametros, centro_id=centro_id)
        except ValueError as error:
            raise ErrorUmbral(str(error)) from error
        if centro_id not in umbrales:
            raise ErrorUmbral("El centro no tiene suficientes semanas válidas para restablecer el cálculo.")
        # Como el recálculo general, primero las marcas RB-4 y después el centro.
        # El guardado vuelve a leer el vigente bajo bloqueo para respetar escrituras concurrentes.
        nuevo = guardar_umbral_restablecido(
            sesion, centro_id, umbrales[centro_id], autor=autor, motivo=motivo
        )
        sesion.commit()
        return nuevo
    except Exception:
        sesion.rollback()
        raise
