"""Optimizacion de funciones y gestion de renovaciones de membresias

Revision ID: 8d137b4f6e83
Revises: 215037b14dda
Create Date: 2026-12-04 00:20:19.854508

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8d137b4f6e83'
down_revision: Union[str, Sequence[str], None] = '215037b14dda'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ESTADOS_NUEVOS = "'ACTIVA','VENCIDA','CANCELADA','SUSPENDIDA','CONGELADA','REEMPLAZADA'"
ESTADOS_ANTERIORES = "'ACTIVA','VENCIDA','CANCELADA','SUSPENDIDA','CONGELADA'"


def upgrade() -> None:
    # 1) Nuevo estado REEMPLAZADA en asignaciones_membresia
    op.drop_constraint(
        "ck_asignaciones_membresia_status", "asignaciones_membresia", type_="check"
    )
    op.create_check_constraint(
        "ck_asignaciones_membresia_status",
        "asignaciones_membresia",
        f"status IN ({ESTADOS_NUEVOS})",
    )

    # 2) Tabla de solicitudes
    op.create_table(
        "renewal_requests",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("membership_id", sa.Integer(), nullable=False),
        sa.Column("plan_name", sa.String(150), nullable=False),
        sa.Column("plan_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("plan_duration_days", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("resolved_by", sa.Integer(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("payment_method", sa.String(30), nullable=True),
        sa.Column("payment_reference", sa.String(100), nullable=True),
        sa.Column("amount_paid", sa.Numeric(10, 2), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("assignment_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at", sa.DateTime(), nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["usuarios.id_usuario"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["membership_id"], ["membresias.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"], ["usuarios.id_usuario"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["assignment_id"], ["asignaciones_membresia.id"], ondelete="SET NULL"
        ),
        sa.CheckConstraint(
            "status IN ('PENDIENTE','APROBADA','RECHAZADA','CANCELADA')",
            name="ck_renewal_requests_status",
        ),
        sa.CheckConstraint(
            "plan_price >= 0", name="ck_renewal_requests_price_nonnegative"
        ),
        sa.CheckConstraint(
            "plan_duration_days > 0", name="ck_renewal_requests_duration_positive"
        ),
    )
    op.create_index(
        "ix_renewal_requests_user_status", "renewal_requests", ["user_id", "status"]
    )
    op.create_index(
        "ix_renewal_requests_status_created",
        "renewal_requests",
        ["status", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_renewal_requests_status_created", table_name="renewal_requests")
    op.drop_index("ix_renewal_requests_user_status", table_name="renewal_requests")
    op.drop_table("renewal_requests")

    # Las REEMPLAZADA no existen en el esquema anterior.
    op.execute(
        "UPDATE asignaciones_membresia SET status = 'VENCIDA' WHERE status = 'REEMPLAZADA'"
    )
    op.drop_constraint(
        "ck_asignaciones_membresia_status", "asignaciones_membresia", type_="check"
    )
    op.create_check_constraint(
        "ck_asignaciones_membresia_status",
        "asignaciones_membresia",
        f"status IN ({ESTADOS_ANTERIORES})",
    )