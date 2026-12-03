from sqlalchemy import Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class DetalleDieta(Base):
    """Alimentos que componen una dieta (un alimento aparece una sola vez por dieta)."""

    __tablename__ = "detalle_dieta"

    __table_args__ = (
        UniqueConstraint("cod_dieta", "id_alimento", name="uq_detalle_dieta_alimento"),
    )

    cod_detalled: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    cod_dieta: Mapped[int] = mapped_column(
        ForeignKey("dietas.cod_dieta", ondelete="CASCADE"),
        nullable=False,
    )

    id_alimento: Mapped[int] = mapped_column(
        ForeignKey("alimentos.id_alimento", ondelete="CASCADE"),
        nullable=False,
    )

    # Multiplica los valores por unidad del catálogo de alimentos
    cantidad: Mapped[float] = mapped_column(Float, nullable=False)
