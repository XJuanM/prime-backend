from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class Clase(Base):
    __tablename__ = "clases"

    cod_clase: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    nombre: Mapped[str] = mapped_column(String(100), nullable=False)

    # Salón donde se dicta la clase
    salon: Mapped[str] = mapped_column(String(50), nullable=False)

    # Valores permitidos: "Activa" | "Inactiva" (se validan en el schema)
    estado: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="Activa",
        server_default="Activa",
    )

    entrenador_encargado: Mapped[str] = mapped_column(String(100), nullable=False)

    # Ej. Cardio, Fuerza, Yoga, Funcional
    categoria: Mapped[str] = mapped_column(String(50), nullable=False)
