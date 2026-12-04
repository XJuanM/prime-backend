"""aplicar pk autoincrement en ejercicios

Revision ID: f98740dd38be
Revises: e96d3f811c32
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f98740dd38be'
down_revision: Union[str, Sequence[str], None] = 'e96d3f811c32'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE = "ejercicios"
COLUMN = "id_ejercicio"


def upgrade() -> None:
    """Idempotente: solo aplica lo que falte."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Columnas que forman la PK actual (lista vacía si no hay PK)
    pk_cols = inspector.get_pk_constraint(TABLE).get("constrained_columns") or []

    # Si la PK existe pero está en otra columna, no tocamos nada: es riesgoso.
    if pk_cols and pk_cols != [COLUMN]:
        raise RuntimeError(
            f"La tabla '{TABLE}' ya tiene una PK sobre {pk_cols}, no sobre "
            f"'{COLUMN}'. Revisa el esquema manualmente antes de continuar."
        )

    # ¿La columna ya es AUTO_INCREMENT?
    extra = bind.execute(
        sa.text(
            "SELECT EXTRA FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() "
            "AND TABLE_NAME = :t AND COLUMN_NAME = :c"
        ),
        {"t": TABLE, "c": COLUMN},
    ).scalar()

    if extra is None:
        raise RuntimeError(f"No existe la columna '{COLUMN}' en '{TABLE}'.")

    has_auto_increment = "auto_increment" in extra.lower()

    if not pk_cols:
        # Caso 1: no hay PK -> agregarla junto con AUTO_INCREMENT
        op.execute(
            f"ALTER TABLE {TABLE} "
            f"ADD PRIMARY KEY ({COLUMN}), "
            f"MODIFY {COLUMN} INT NOT NULL AUTO_INCREMENT"
        )
    elif not has_auto_increment:
        # Caso 2: hay PK pero falta AUTO_INCREMENT
        op.execute(
            f"ALTER TABLE {TABLE} "
            f"MODIFY {COLUMN} INT NOT NULL AUTO_INCREMENT"
        )
    # Caso 3: ya tiene PK y AUTO_INCREMENT -> no hace nada


def downgrade() -> None:
    """No-op intencional.

    Como upgrade() es idempotente, no se sabe si esta migración creó la PK o
    ya existía. Quitarla podría destruir el esquema en entornos donde ya
    venía de antes.
    """
    pass