# app/schemas/renewal.py
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.membresias import Membresias_periodo
from app.models.renewal_request import RenewalStatus

PaymentMethod = Literal["EFECTIVO", "TRANSFERENCIA", "TARJETA", "OTRO"]


class RenewalCreate(BaseModel):
    membership_id: int


class RenewalApprove(BaseModel):
    payment_method: PaymentMethod
    payment_reference: str | None = Field(default=None, max_length=100)
    # Si no se envía, se usa el precio del plan guardado en la solicitud.
    amount_paid: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )


class RenewalReject(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class RenewalRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    membership_id: int
    plan_name: str
    plan_price: Decimal
    plan_duration_days: int
    status: RenewalStatus
    payment_method: str | None = None
    payment_reference: str | None = None
    amount_paid: Decimal | None = None
    rejection_reason: str | None = None
    resolved_at: datetime | None = None
    assignment_id: int | None = None
    created_at: datetime


class RenewalStaffItem(RenewalRequestResponse):
    """Lo que ve el personal: la solicitud más los datos del cliente."""

    user_name: str
    user_email: str | None = None


class RenewalListResponse(BaseModel):
    items: list[RenewalStaffItem]
    total: int
    page: int
    page_size: int


class PlanForClient(BaseModel):
    """Plan visible para el cliente al elegir su renovación."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    period: Membresias_periodo
    duration_days: int
    price: Decimal
    description: str | None = None
