"""agregar frozen_at a asignaciones_membresia

Revision ID: 215037b14dda
Revises: a838a59f9af9
Create Date: 2026-12-03 23:16:29.054055

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '215037b14dda'
down_revision: Union[str, Sequence[str], None] = 'a838a59f9af9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "asignaciones_membresia",
        sa.Column("frozen_at", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("asignaciones_membresia", "frozen_at")
