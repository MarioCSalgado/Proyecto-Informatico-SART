"""RF-9 (pendientes #18): suspensión y reactivación manual de cuentas.

Agrega ``usuario.suspendida_en``: nula = cuenta activa. Las cuentas existentes quedan activas.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("usuario", sa.Column("suspendida_en", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("usuario", "suspendida_en")
