"""aplicar pk autoincrement en ejercicios

Revision ID: f98740dd38be
Revises: e96d3f811c32
Create Date: 2026-12-02 18:10:05.189230

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f98740dd38be'
down_revision: Union[str, Sequence[str], None] = 'e96d3f811c32'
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
