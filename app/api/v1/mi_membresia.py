from datetime import date, timedelta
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
from app.schemas.renewal import PlanForClient, RenewalCreate, RenewalRequestResponse
from app.services.membership_assignament_service import (
    DIAS_CONGELAMIENTO,
    FreezeNotAllowedError,
    MembershipAssignmentService,
    NotFrozenError,
    hoy_colombia,
)
from app.services.renewal_service import (
    PlanUnavailableError,
    RenewalNotAllowedError,
    RenewalNotFoundError,
    RenewalService,
)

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
    frozen_at: date | None = None
    # Fecha en la que se reactiva sola (solo si está congelada).
    freeze_ends_on: date | None = None
    can_freeze: bool = False
    freeze_blocked_reason: str | None = None
    # Renovación
    can_renew: bool = False
    renew_blocked_reason: str | None = None
    # Solicitud pendiente, o la última si fue rechazada.
    renewal_request: RenewalRequestResponse | None = None


def _build_response(db: Session, assignment: MembershipAssignment) -> MyMembershipResponse:
    plan = db.get(Membresias, assignment.membership_id)
    today = hoy_colombia()
    reason = MembershipAssignmentService.freeze_blocked_reason(db, assignment, today)
    congelada = assignment.status == MembershipAssignmentStatus.CONGELADA
    renew_reason = RenewalService.blocked_reason(db, assignment.user_id, today)
    renewal = RenewalService.latest_for_client_view(db, assignment.user_id)
    return MyMembershipResponse(
        id=assignment.id,
        start_date=assignment.start_date,
        end_date=assignment.end_date,
        status=assignment.status.value,
        price_paid=assignment.price_paid,
        plan_nombre=plan.name,
        plan_periodo=plan.period.value,
        plan_descripcion=plan.description,
        frozen_at=assignment.frozen_at,
        freeze_ends_on=(
            assignment.frozen_at + timedelta(days=DIAS_CONGELAMIENTO)
            if congelada and assignment.frozen_at
            else None
        ),
        can_freeze=reason is None,
        freeze_blocked_reason=reason,
        can_renew=renew_reason is None,
        renew_blocked_reason=renew_reason,
        renewal_request=(
            RenewalRequestResponse.model_validate(renewal) if renewal else None
        ),
    )


@router.get("", response_model=MyMembershipResponse, summary="Consultar mi membresía")
def get_my_membership(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assignment = MembershipAssignmentService.current_for_user(db, current_user.id_usuario)

    if assignment is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "No tienes una membresía asignada."
        )

    return _build_response(db, assignment)


@router.post("/congelar", response_model=MyMembershipResponse, summary="Congelar mi membresía")
def freeze_my_membership(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        assignment = MembershipAssignmentService.freeze(db, current_user.id_usuario)
    except FreezeNotAllowedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    return _build_response(db, assignment)


@router.post("/descongelar", response_model=MyMembershipResponse, summary="Descongelar mi membresía")
def unfreeze_my_membership(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        assignment = MembershipAssignmentService.unfreeze(db, current_user.id_usuario)
    except NotFrozenError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    return _build_response(db, assignment)


@router.get(
    "/planes",
    response_model=list[PlanForClient],
    summary="Planes disponibles para renovar",
)
def list_available_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Planes activos que el cliente puede elegir al pedir su renovación."""
    return db.scalars(
        select(Membresias)
        .where(Membresias.is_active.is_(True))
        .order_by(Membresias.price, Membresias.name)
    ).all()


@router.post(
    "/renovacion",
    response_model=MyMembershipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar la renovación de mi membresía",
)
def request_renewal(
    data: RenewalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        RenewalService.create_request(db, current_user, data.membership_id)
    except PlanUnavailableError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RenewalNotAllowedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))

    assignment = MembershipAssignmentService.current_for_user(db, current_user.id_usuario)
    return _build_response(db, assignment)


@router.post(
    "/renovacion/cancelar",
    response_model=MyMembershipResponse,
    summary="Cancelar mi solicitud de renovación pendiente",
)
def cancel_renewal(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        RenewalService.cancel(db, current_user)
    except RenewalNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))

    assignment = MembershipAssignmentService.current_for_user(db, current_user.id_usuario)
    return _build_response(db, assignment)
