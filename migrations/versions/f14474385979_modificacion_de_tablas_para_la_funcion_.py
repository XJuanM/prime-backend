"""Modificacion de tablas para la funcion de renovaciones 3

Revision ID: f14474385979
Revises: fac5720051a2
Create Date: 2026-12-04 01:00:49.398914

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f14474385979'
down_revision: Union[str, Sequence[str], None] = 'f98740dd38be'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None




TABLE_NAME = "asignaciones_membresia"
CONSTRAINT_NAME = "ck_asignaciones_membresia_status"

OLD_STATUSES = ("ACTIVA", "VENCIDA", "CANCELADA", "SUSPENDIDA", "CONGELADA")
NEW_STATUSES = (*OLD_STATUSES, "REEMPLAZADA")


def _in_clause(values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"`status` IN ({quoted})"


def upgrade() -> None:
    op.drop_constraint(CONSTRAINT_NAME, TABLE_NAME, type_="check")
    op.create_check_constraint(
        CONSTRAINT_NAME,
        TABLE_NAME,
        _in_clause(NEW_STATUSES),
    )


def downgrade() -> None:
    # Asegúrate de que no existan registros con status = 'REEMPLAZADA' antes de bajar,
    # o MySQL fallará al recrear el CHECK anterior.
    op.drop_constraint(CONSTRAINT_NAME, TABLE_NAME, type_="check")
    op.create_check_constraint(
        CONSTRAINT_NAME,
        TABLE_NAME,
        _in_clause(OLD_STATUSES),
    )
