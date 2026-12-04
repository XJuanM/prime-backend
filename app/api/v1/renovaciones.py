# app/api/v1/renovaciones.py
"""Solicitudes de renovación: lista y resolución por parte del personal.

Permisos: administrador, super administrador y entrenador (require_staff).
Cualquiera de ellos puede aprobar o rechazar; la primera resolución gana.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.membresias import require_staff
from app.infrastructure.database.session import get_db
from app.models.renewal_request import RenewalStatus
from app.models.usuarios import User
from app.schemas.renewal import (
    RenewalApprove,
    RenewalListResponse,
    RenewalReject,
    RenewalStaffItem,
)
from app.services.renewal_service import (
    RenewalAlreadyResolvedError,
    RenewalNotAllowedError,
    RenewalNotFoundError,
    RenewalService,
)

router = APIRouter(
    prefix="/renovaciones",
    tags=["Renovaciones"],
    dependencies=[Depends(require_staff)],
)


def _full_name(user: User) -> str:
    nombre = " ".join(
        p for p in (getattr(user, "first_name", None), getattr(user, "last_name", None)) if p
    )
    return nombre or getattr(user, "email", None) or f"Usuario {user.id_usuario}"


def _to_item(request, user: User) -> RenewalStaffItem:
    base = RenewalStaffItem.model_validate(
        {
            **{c: getattr(request, c) for c in (
                "id", "user_id", "membership_id", "plan_name", "plan_price",
                "plan_duration_days", "status", "payment_method",
                "payment_reference", "amount_paid", "rejection_reason",
                "resolved_at", "assignment_id", "created_at",
            )},
            "user_name": _full_name(user),
            "user_email": getattr(user, "email", None),
        }
    )
    return base


def _raise_http(exc: Exception):
    if isinstance(exc, RenewalNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, (RenewalAlreadyResolvedError, RenewalNotAllowedError)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    raise exc


@router.get(
    "",
    response_model=RenewalListResponse,
    summary="Listar solicitudes de renovación",
)
def list_renewals(
    status_filter: RenewalStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    rows, total = RenewalService.list_requests(
        db, status=status_filter, page=page, page_size=page_size
    )
    return RenewalListResponse(
        items=[_to_item(r, u) for r, u in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/{request_id}/aprobar",
    response_model=RenewalStaffItem,
    summary="Aprobar una solicitud (crea la nueva membresía)",
)
def approve_renewal(
    request_id: int,
    data: RenewalApprove,
    db: Session = Depends(get_db),
    staff: User = Depends(require_staff),
):
    try:
        request = RenewalService.approve(
            db,
            request_id,
            staff,
            payment_method=data.payment_method,
            payment_reference=data.payment_reference,
            amount_paid=data.amount_paid,
        )
    except (RenewalNotFoundError, RenewalAlreadyResolvedError, RenewalNotAllowedError) as exc:
        _raise_http(exc)
    return _to_item(request, db.get(User, request.user_id))


@router.post(
    "/{request_id}/rechazar",
    response_model=RenewalStaffItem,
    summary="Rechazar una solicitud",
)
def reject_renewal(
    request_id: int,
    data: RenewalReject,
    db: Session = Depends(get_db),
    staff: User = Depends(require_staff),
):
    try:
        request = RenewalService.reject(db, request_id, staff, data.reason)
    except (RenewalNotFoundError, RenewalAlreadyResolvedError) as exc:
        _raise_http(exc)
    return _to_item(request, db.get(User, request.user_id))
