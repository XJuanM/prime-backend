from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.membresias import require_staff
from app.infrastructure.database.session import get_db
from app.schemas.membership_assignament import (
    MembershipAssignmentCreate,
    MembershipAssignmentResponse,
    UserMembershipSummary,
)
from app.services.membership_assignament_service import (
    ActiveAssignmentExistsError,
    MembershipAssignmentService,
    MembershipUnavailableError,
    UserNotFoundError,
)

router = APIRouter(
    prefix="/asignaciones-membresia",
    tags=["Asignación de membresías"],
    dependencies=[Depends(require_staff)],
)


@router.post(
    "",
    response_model=MembershipAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Asignar membresía a un cliente",
)
def assign_membership(
    data: MembershipAssignmentCreate,
    db: Session = Depends(get_db),
):
    """Asigna una membresía a un cliente."""
    try:
        return MembershipAssignmentService.assign_membership(db, data)
    except UserNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except MembershipUnavailableError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except ActiveAssignmentExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))

@router.get(
    "/actuales",
    response_model=list[UserMembershipSummary],
    summary="Membresía actual de cada usuario",
)
def list_current_memberships(db: Session = Depends(get_db)):
    """Una fila por usuario con su membresía más relevante (vigente, próxima, vencida...)."""
    return MembershipAssignmentService.list_current_by_user(db)
