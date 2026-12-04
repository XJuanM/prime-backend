from typing import Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.models.detalle_rutina import DetalleRutina


class Rutinas(Base):
    __tablename__ = "rutinas"

    cod_rutina: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_usuario: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id_usuario"), nullable=True
    )
    nombre: Mapped[Optional[str]] = mapped_column(String(30))
    objetivo: Mapped[Optional[str]] = mapped_column(String(30))

    usuario: Mapped[Optional["User"]] = relationship(back_populates="rutinas")

    # Vínculos con los ejercicios del catálogo. Borrar la rutina borra solo
    # los vínculos (la base de datos aplica ON DELETE CASCADE), no los ejercicios.
    detalles: Mapped[list[DetalleRutina]] = relationship(
        order_by=[DetalleRutina.dia, DetalleRutina.orden],
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )

    @property
    def ejercicios(self) -> list[dict]:
        """Lista de ejercicios de la rutina, con los datos actuales del catálogo."""
        return [detalle.como_dict() for detalle in self.detalles]
