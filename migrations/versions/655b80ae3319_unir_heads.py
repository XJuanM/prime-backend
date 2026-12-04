"""unir heads

Revision ID: 655b80ae3319
Revises: a3c5e7b91d24, b63fd87036be, f14474385979
Create Date: 2026-12-04 01:12:13.128252

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '655b80ae3319'
down_revision: Union[str, Sequence[str], None] = ('a3c5e7b91d24', 'b63fd87036be', 'f14474385979')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
