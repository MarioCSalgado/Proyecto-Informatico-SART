"""RF-3/RB-3: control persistente del ciclo anual; no ejecuta recálculos durante la migración."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ciclo_anual_umbrales",
        sa.Column("anio", sa.SmallInteger(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "pendiente",
                "completado",
                name="estado_ciclo_umbral",
                native_enum=False,
                create_constraint=True,
                length=12,
            ),
            nullable=False,
            server_default="pendiente",
        ),
        sa.Column("intentos", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ultimo_intento_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fecha_corte", sa.Date(), nullable=True),
        sa.Column("evidencia_corrida_id", sa.Integer(), nullable=True),
        sa.Column("ultimo_error", sa.String(length=200), nullable=True),
        sa.Column("resumen", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.CheckConstraint("anio BETWEEN 1 AND 9999", name=op.f("ck_ciclo_anual_umbrales_anio_valido")),
        sa.CheckConstraint("intentos >= 0", name=op.f("ck_ciclo_anual_umbrales_intentos_no_negativos")),
        sa.CheckConstraint(
            "(estado = 'completado') = (completado_en IS NOT NULL)",
            name=op.f("ck_ciclo_anual_umbrales_cierre_consistente"),
        ),
        sa.CheckConstraint(
            "estado <> 'completado' OR ((fecha_corte IS NOT NULL OR evidencia_corrida_id IS NOT NULL) "
            "AND intentos > 0)",
            name=op.f("ck_ciclo_anual_umbrales_cierre_con_intento"),
        ),
        sa.PrimaryKeyConstraint("anio", name=op.f("pk_ciclo_anual_umbrales")),
    )


def downgrade() -> None:
    op.drop_table("ciclo_anual_umbrales")
