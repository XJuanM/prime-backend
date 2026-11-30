from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class InventarioEstado(str, Enum):
    DISPONIBLE = "disponible"
    EN_MANTENIMIENTO = "en_mantenimiento"
    FUERA_DE_SERVICIO = "fuera_de_servicio"


class Inventario(Base):
    __tablename__ = "inventario"

    __table_args__ = (
        CheckConstraint(
            "quantity >= 0",
            name="ck_inventario_quantity_nonnegative",
        ),
        Index("ix_inventario_status", "status"),
    )

    # Antes: cod_inventario
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    # Antes: id_maquina. Sin ForeignKey porque no hay modelo de máquinas;
    # cuando exista, se agrega ForeignKey("maquinas.id").
    machine_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    # Antes: nombre
    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    # Antes: estado (varchar libre)
    status: Mapped[InventarioEstado] = mapped_column(
        SAEnum(
            InventarioEstado,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            native_enum=False,
            create_constraint=True,
            length=30,
            name="ck_inventario_status",
        ),
        nullable=False,
        default=InventarioEstado.DISPONIBLE,
    )

    # Antes: cantidad
    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    # Antes: fecha_mantenimiento
    maintenance_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
