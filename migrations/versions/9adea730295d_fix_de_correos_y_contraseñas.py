"""actualizar correos y hashes de contrasena de usuarios seed

Revision ID: 9adea730295d
Revises: fc1ee2eb658f
Create Date: 2026-12-04 02:25:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.core.security import password_hasher


# revision identifiers, used by Alembic.
revision: str = '9adea730295d'
down_revision: Union[str, Sequence[str], None] = 'fc1ee2eb658f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    conn = op.get_bind()

    # Genera un hash 100% compatible con pwdlib / security.py para "Prime1234*"
    valid_hash = password_hasher.hash("Prime1234*")

    # 1. Cambiar @primegym.local a @primegym.com si quedaron registros con .local
    conn.execute(
        sa.text(
            """
            UPDATE usuarios
            SET correo = REPLACE(correo, '@primegym.local', '@primegym.com')
            WHERE correo LIKE '%@primegym.local'
            """
        )
    )

    # 2. Actualizar password_hash y reiniciar intentos fallidos para los usuarios del seed
    conn.execute(
        sa.text(
            """
            UPDATE usuarios
            SET password_hash = :valid_hash,
                failed_login_attempts = 0
            WHERE correo LIKE '%@primegym.com'
            """
        ),
        {"valid_hash": valid_hash},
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
