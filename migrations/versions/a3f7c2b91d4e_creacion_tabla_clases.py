"""creacion tabla clases

Revision ID: a3f7c2b91d4e
Revises: 95ca94ab9662
Create Date: 2026-11-30 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3f7c2b91d4e'
down_revision: Union[str, Sequence[str], None] = '95ca94ab9662'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema. Solo crea la tabla si todavía no existe."""
    if sa.inspect(op.get_bind()).has_table('clases'):
        return
    op.create_table('clases',
    sa.Column('cod_clase', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('nombre', sa.String(length=100), nullable=False),
    sa.Column('salon', sa.String(length=50), nullable=False),
    sa.Column('estado', sa.String(length=20), server_default='Activa', nullable=False),
    sa.Column('entrenador_encargado', sa.String(length=100), nullable=False),
    sa.Column('categoria', sa.String(length=50), nullable=False),
    sa.PrimaryKeyConstraint('cod_clase')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('clases')