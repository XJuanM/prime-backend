"""fix ejercicios primary key autoincrement

Revision ID: e96d3f811c32
Revises: e4292cfa8d4c
Create Date: 2026-12-02 18:03:59.290381

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e96d3f811c32'
down_revision: Union[str, Sequence[str], None] = 'e4292cfa8d4c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "ALTER TABLE ejercicios "
        "ADD PRIMARY KEY (id_ejercicio), "
        "MODIFY id_ejercicio INT NOT NULL AUTO_INCREMENT"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "ALTER TABLE ejercicios "
        "MODIFY id_ejercicio INT NOT NULL, "
        "DROP PRIMARY KEY"
    )
