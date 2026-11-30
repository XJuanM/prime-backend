"""creacion modulo inventario

Revision ID: d1c8eae7daba
Revises: e97ebee147e0
Create Date: 2026-11-30 00:08:09.585086

Versión tolerante: solo crea lo que aún no existe en la base de datos.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1c8eae7daba'
down_revision: Union[str, Sequence[str], None] = 'e97ebee147e0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Un inspector nuevo en cada consulta, para ver siempre el estado real.
def _tiene_tabla(nombre: str) -> bool:
    return sa.inspect(op.get_bind()).has_table(nombre)


def _tiene_indice(tabla: str, nombre: str) -> bool:
    if not _tiene_tabla(tabla):
        return False
    return nombre in {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(tabla)}


def _tiene_columna(tabla: str, columna: str) -> bool:
    if not _tiene_tabla(tabla):
        return False
    return columna in {c["name"] for c in sa.inspect(op.get_bind()).get_columns(tabla)}


def upgrade() -> None:
    """Upgrade schema."""
    if not _tiene_tabla('inventario'):
        op.create_table('inventario',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('machine_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('status', sa.Enum('disponible', 'en_mantenimiento', 'fuera_de_servicio', name='ck_inventario_status', native_enum=False, create_constraint=True, length=30), nullable=False),
        sa.Column('quantity', sa.Integer(), server_default='1', nullable=False),
        sa.Column('maintenance_date', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.CheckConstraint('quantity >= 0', name='ck_inventario_quantity_nonnegative'),
        sa.PrimaryKeyConstraint('id')
        )
    if not _tiene_indice('inventario', 'ix_inventario_status'):
        op.create_index('ix_inventario_status', 'inventario', ['status'], unique=False)

    if not _tiene_tabla('dietas'):
        op.create_table('dietas',
        sa.Column('cod_dieta', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('id_usuario', sa.Integer(), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('objetivo', sa.String(length=150), nullable=True),
        sa.Column('tipo_dieta', sa.String(length=100), nullable=True),
        sa.Column('duracion', sa.String(length=50), nullable=True),
        sa.Column('calorias_objetivo', sa.Integer(), nullable=True),
        sa.Column('observaciones', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['id_usuario'], ['usuarios.id_usuario'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('cod_dieta')
        )
    if _tiene_tabla('dietas') and not _tiene_indice('dietas', 'ix_dietas_id_usuario'):
        op.create_index(op.f('ix_dietas_id_usuario'), 'dietas', ['id_usuario'], unique=False)

    if _tiene_tabla('progreso_semanal'):
        if not _tiene_indice('progreso_semanal', 'ix_progreso_semanal_id_usuario'):
            op.create_index(op.f('ix_progreso_semanal_id_usuario'), 'progreso_semanal', ['id_usuario'], unique=False)
        if not _tiene_indice('progreso_semanal', 'ix_progress_user_period'):
            op.create_index('ix_progress_user_period', 'progreso_semanal', ['id_usuario', 'year', 'month'], unique=False)

    if _tiene_tabla('rutinas') and not _tiene_columna('rutinas', 'ejercicios'):
        op.add_column('rutinas', sa.Column('ejercicios', sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('rutinas', 'ejercicios')
    op.drop_index('ix_progress_user_period', table_name='progreso_semanal')
    op.drop_index(op.f('ix_progreso_semanal_id_usuario'), table_name='progreso_semanal')
    op.drop_index(op.f('ix_dietas_id_usuario'), table_name='dietas')
    op.drop_table('dietas')
    op.drop_index('ix_inventario_status', table_name='inventario')
    op.drop_table('inventario')