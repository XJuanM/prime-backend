"""crear inscripciones_clase

Revision ID: a3c5e7b91d24
Revises: 4f2aea3a195a
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a3c5e7b91d24"
down_revision: Union[str, Sequence[str], None] = "4f2aea3a195a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE = "inscripciones_clase"


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table(TABLE):
        return  # ya existe en este entorno

    op.create_table(
        TABLE,
        sa.Column("id_inscripcion", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("cod_clase", sa.Integer(), nullable=False),
        sa.Column(
            "fecha_inscripcion",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
        sa.ForeignKeyConstraint(
            ["id_usuario"], ["usuarios.id_usuario"],
            name="fk_inscripciones_usuario", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["cod_clase"], ["clases.cod_clase"],
            name="fk_inscripciones_clase", ondelete="CASCADE",
        ),
        sa.UniqueConstraint("id_usuario", "cod_clase", name="uq_inscripcion_usuario_clase"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("ix_inscripciones_clase_cod_clase", TABLE, ["cod_clase"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table(TABLE):
        op.drop_table(TABLE)