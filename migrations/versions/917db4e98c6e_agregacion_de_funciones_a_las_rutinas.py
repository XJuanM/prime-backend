"""agregar dia (1=lunes ... 7=domingo) a detalle_rutina

Revision ID: b8e5d2a41c97
Revises: 4f2aea3a195a
Create Date: 2026-12-03 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b8e5d2a41c97'
down_revision: Union[str, Sequence[str], None] = '4f2aea3a195a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    insp = sa.inspect(bind)

    cols = [c["name"] for c in insp.get_columns("detalle_rutina")]
    if "dia" not in cols:
        op.add_column(
            "detalle_rutina",
            sa.Column("dia", sa.Integer(), server_default="1", nullable=False),
        )

    idx = [i["name"] for i in insp.get_indexes("detalle_rutina")]
    if "uq_detalle_rutina_dia_ejercicio" not in idx:
        # Primero el nuevo: sirve de soporte a la FK de cod_rutina
        op.create_unique_constraint(
            "uq_detalle_rutina_dia_ejercicio",
            "detalle_rutina",
            ["cod_rutina", "dia", "id_ejercicio"],
        )

    if "uq_detalle_rutina_ejercicio" in idx:
        op.drop_index("uq_detalle_rutina_ejercicio", table_name="detalle_rutina")

    op.create_check_constraint(
        "ck_detalle_rutina_dia", "detalle_rutina", "dia BETWEEN 1 AND 7"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("ck_detalle_rutina_dia", "detalle_rutina", type_="check")
    # Primero el viejo: así la FK de cod_rutina siempre tiene índice de soporte
    op.create_index(
        op.f("uq_detalle_rutina_ejercicio"),
        "detalle_rutina",
        ["cod_rutina", "id_ejercicio"],
        unique=True,
    )
    op.drop_constraint("uq_detalle_rutina_dia_ejercicio", "detalle_rutina", type_="unique")
    op.drop_column("detalle_rutina", "dia")