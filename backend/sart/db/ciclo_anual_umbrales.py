"""RF-3/RB-3: alta idempotente y bloqueo del registro anual, sin commits intermedios."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as insertar_pg
from sqlalchemy.dialects.sqlite import insert as insertar_sqlite
from sqlalchemy.orm import Session

from sart.db.modelos import CicloAnualUmbrales


def bloquear_ciclo(sesion: Session, anio: int) -> CicloAnualUmbrales:
    dialecto = sesion.get_bind().dialect.name
    if dialecto not in {"postgresql", "sqlite"}:
        raise ValueError("El control anual requiere PostgreSQL o SQLite de pruebas.")
    insertar = insertar_pg if dialecto == "postgresql" else insertar_sqlite
    sesion.execute(
        insertar(CicloAnualUmbrales).values(anio=anio).on_conflict_do_nothing(index_elements=["anio"])
    )
    return sesion.scalars(
        select(CicloAnualUmbrales)
        .where(CicloAnualUmbrales.anio == anio)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()
