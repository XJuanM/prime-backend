"""actualizar correos de primegym.local a primegym.com

Revision ID: fc1ee2eb658f
Revises: 41bc2c042baa
Create Date: 2026-12-04 02:18:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fc1ee2eb658f'
down_revision: Union[str, Sequence[str], None] = '41bc2c042baa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text(
            """
            UPDATE usuarios
            SET correo = REPLACE(correo, '@primegym.local', '@primegym.com')
            WHERE correo LIKE '%@primegym.local'
            """
        )
    )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text(
            """
            UPDATE usuarios
            SET correo = REPLACE(correo, '@primegym.com', '@primegym.local')
            WHERE correo LIKE '%@primegym.com'
            """
        )
    )