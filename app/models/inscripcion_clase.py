from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.models.usuarios import utc_now_naive


class InscripcionClase(Base):
    __tablename__ = "inscripciones_clase"

    __table_args__ = (
        UniqueConstraint("id_usuario", "cod_clase", name="uq_inscripcion_usuario_clase"),
        Index("ix_inscripciones_clase_cod_clase", "cod_clase"),
    )

    id_inscripcion: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    id_usuario: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"),
        nullable=False,
    )

    cod_clase: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clases.cod_clase", ondelete="CASCADE"),
        nullable=False,
    )

    fecha_inscripcion: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utc_now_naive,
        server_default=func.current_timestamp(),
    )