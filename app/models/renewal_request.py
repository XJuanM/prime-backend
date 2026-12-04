# app/models/renewal_request.py
from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class RenewalStatus(str, Enum):
    PENDIENTE = "PENDIENTE"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"
    CANCELADA = "CANCELADA"


class RenewalRequest(Base):
    """Solicitud de renovación hecha por un cliente y resuelta por el personal."""

    __tablename__ = "renewal_requests"

    __table_args__ = (
        CheckConstraint(
            "plan_price >= 0", name="ck_renewal_requests_price_nonnegative"
        ),
        CheckConstraint(
            "plan_duration_days > 0", name="ck_renewal_requests_duration_positive"
        ),
        Index("ix_renewal_requests_user_status", "user_id", "status"),
        Index("ix_renewal_requests_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), nullable=False
    )
    membership_id: Mapped[int] = mapped_column(
        ForeignKey("membresias.id", ondelete="RESTRICT"), nullable=False
    )

    # Copia del plan al momento de la solicitud: si luego cambia la tarifa,
    # lo que el cliente vio y lo que se aprueba siguen siendo lo mismo.
    plan_name: Mapped[str] = mapped_column(String(150), nullable=False)
    plan_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    plan_duration_days: Mapped[int] = mapped_column(Integer, nullable=False)

    status: Mapped[RenewalStatus] = mapped_column(
        SAEnum(
            RenewalStatus,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            native_enum=False,
            create_constraint=True,
            length=20,
            name="ck_renewal_requests_status",
        ),
        nullable=False,
        default=RenewalStatus.PENDIENTE,
    )

    # Quién la resolvió y cómo se cobró (el cobro ocurre fuera del sistema).
    resolved_by: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id_usuario", ondelete="SET NULL"), nullable=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(30), nullable=True)
    payment_reference: Mapped[str | None] = mapped_column(String(100), nullable=True)
    amount_paid: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Membresía creada al aprobar.
    assignment_id: Mapped[int | None] = mapped_column(
        ForeignKey("asignaciones_membresia.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
