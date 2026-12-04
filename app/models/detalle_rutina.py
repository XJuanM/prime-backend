from typing import Optional

from sqlalchemy import CheckConstraint, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.models.ejercicios import Ejercicio


class DetalleRutina(Base):
    """Vincula un ejercicio del catálogo con una rutina.

    - Al borrar la rutina se borran estos vínculos, NUNCA los ejercicios.
    - Un ejercicio que esté en alguna rutina no se puede borrar del catálogo.
    - Cada vínculo pertenece a un día de la semana (1 = lunes ... 7 = domingo).
      El mismo ejercicio puede repetirse en días distintos, no dos veces el mismo día.
    """

    __tablename__ = "detalle_rutina"

    __table_args__ = (
        UniqueConstraint(
            "cod_rutina", "dia", "id_ejercicio", name="uq_detalle_rutina_dia_ejercicio"
        ),
        CheckConstraint("dia BETWEEN 1 AND 7", name="ck_detalle_rutina_dia"),
    )

    cod_detalle: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    cod_rutina: Mapped[int] = mapped_column(
        ForeignKey("rutinas.cod_rutina", ondelete="CASCADE"),
        nullable=False,
    )

    id_ejercicio: Mapped[int] = mapped_column(
        ForeignKey("ejercicios.id_ejercicio", ondelete="RESTRICT"),
        nullable=False,
    )

    dia: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )

    series: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    repeticiones: Mapped[str] = mapped_column(String(30), nullable=False, default="12")
    descanso_segundos: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    peso: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    notas: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    ejercicio: Mapped[Ejercicio] = relationship(lazy="joined")

    def como_dict(self) -> dict:
        """Misma forma que ya consume el frontend (RutinaEjercicioResponse)."""
        return {
            "cod_detalle": self.cod_detalle,
            "dia": self.dia,
            "ejercicio_id": self.id_ejercicio,
            "nombre_ejercicio": self.ejercicio.nombre if self.ejercicio else None,
            "grupo_muscular": self.ejercicio.musculo_enfoque if self.ejercicio else None,
            "series": self.series,
            "repeticiones": self.repeticiones,
            "descanso_segundos": self.descanso_segundos,
            "peso": self.peso,
            "orden": self.orden,
            "notas": self.notas,
        }
