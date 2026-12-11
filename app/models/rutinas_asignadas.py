from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.models.usuarios import utc_now_naive


class RutinaAsignada(Base):
    """Relación rutina <-> cliente. Una rutina puede asignarse a varios clientes."""

    __tablename__ = "rutinas_asignadas"

    __table_args__ = (
        UniqueConstraint("cod_rutina", "id_cliente", name="uq_rutina_cliente"),
    )

    cod_asignacion: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    cod_rutina: Mapped[int] = mapped_column(
        ForeignKey("rutinas.cod_rutina", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    id_cliente: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    fecha_asignacion: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utc_now_naive,
        server_default=func.current_timestamp(),
    )
