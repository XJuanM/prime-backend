from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.asignacion_membresias import (
    MembershipAssignment,
    MembershipAssignmentStatus,
)
from app.models.membresias import Membresias
from app.models.usuarios import User

router = APIRouter(prefix="/mi-membresia", tags=["Mi membresía"])


class MyMembershipResponse(BaseModel):
    id: int
    start_date: date
    end_date: date
    status: str
    price_paid: Decimal
    plan_nombre: str
    plan_periodo: str
    plan_descripcion: str | None = None


@router.get("", response_model=MyMembershipResponse, summary="Consultar mi membresía")
def get_my_membership(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Primero la ACTIVA; si no hay, la de fecha de fin más reciente.
    assignment = db.scalars(
        select(MembershipAssignment)
        .where(MembershipAssignment.user_id == current_user.id)
        .order_by(
            (MembershipAssignment.status == MembershipAssignmentStatus.ACTIVA).desc(),
            MembershipAssignment.end_date.desc(),
        )
        .limit(1)
    ).first()

    if assignment is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "No tienes una membresía asignada."
        )

    plan = db.get(Membresias, assignment.membership_id)

    return MyMembershipResponse(
        id=assignment.id,
        start_date=assignment.start_date,
        end_date=assignment.end_date,
        status=assignment.status.value,
        price_paid=assignment.price_paid,
        plan_nombre=plan.name,
        plan_periodo=plan.period.value,
        plan_descripcion=plan.description,
    )