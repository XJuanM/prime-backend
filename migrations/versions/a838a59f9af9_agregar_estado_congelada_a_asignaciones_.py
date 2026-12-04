"""agregar estado congelada a asignaciones_membresia

Revision ID: a838a59f9af9
Revises: b8e5d2a41c97
Create Date: 2026-12-03 23:01:15.527514

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a838a59f9af9'
down_revision: Union[str, Sequence[str], None] = 'b8e5d2a41c97'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLA = "asignaciones_membresia"
CK = "ck_asignaciones_membresia_status"

VIEJOS = ("ACTIVA", "VENCIDA", "CANCELADA", "SUSPENDIDA")
NUEVOS = VIEJOS + ("CONGELADA",)


def _in(valores):
    return "status IN (" + ", ".join(f"'{v}'" for v in valores) + ")"


def upgrade() -> None:
    op.drop_constraint(CK, TABLA, type_="check")
    op.create_check_constraint(CK, TABLA, _in(NUEVOS))


def downgrade() -> None:
    # Sin esto, recrear el CHECK viejo fallaría si hay filas congeladas.
    op.execute(
        f"UPDATE {TABLA} SET status = 'SUSPENDIDA' WHERE status = 'CONGELADA'"
    )
    op.drop_constraint(CK, TABLA, type_="check")
    op.create_check_constraint(CK, TABLA, _in(VIEJOS))