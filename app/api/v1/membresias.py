# app/api/v1/membresias.py
"""Catálogo de planes de membresía.

Permisos (se conservan los de antes):
  - Listar planes ........ personal (administrador, super administrador, entrenador)
  - Todo lo demás ........ solo administrador / super administrador

Asignar planes a clientes NO se hace aquí: vive en /asignaciones-membresia.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.membresias import Membresias_periodo
from app.models.usuarios import User
from app.schemas.membership import (
    MembershipCreate,
    MembershipListResponse,
    MembershipResponse,
    MembershipUpdate,
)
from app.services.membership_service import (
    MembershipInUseError,
    MembershipNameExistsError,
    MembershipNotFoundError,
    MembershipService,
)
from app.services.role_helpers import is_admin, is_staff


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Administradores y super administradores."""
    if is_admin(current_user):
        return current_user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tienes permisos para gestionar membresías.",
    )


def require_staff(current_user: User = Depends(get_current_user)) -> User:
    """Administradores, super administradores y entrenadores."""
    if is_staff(current_user):
        return current_user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tienes permisos para consultar membresías.",
    )


# Sin dependencia a nivel de router: cada ruta declara la suya.
router = APIRouter(prefix="/membresias", tags=["Membresías"])


@router.get(
    "",
    response_model=MembershipListResponse,
    summary="Listar membresías",
    dependencies=[Depends(require_staff)],
)
def list_memberships(
    search: str | None = Query(default=None, max_length=100),
    is_active: bool | None = None,
    period: Membresias_periodo | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Lista las membresías con filtros y paginación."""
    items, total = MembershipService.list_memberships(
        db,
        search=search,
        is_active=is_active,
        period=period,
        page=page,
        page_size=page_size,
    )
    return MembershipListResponse(
        items=[MembershipResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{membership_id}",
    response_model=MembershipResponse,
    summary="Consultar membresía",
    dependencies=[Depends(require_admin)],
)
def get_membership(membership_id: int, db: Session = Depends(get_db)):
    """Devuelve una membresía por su id."""
    try:
        return MembershipService.get_membership(db, membership_id)
    except MembershipNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post(
    "",
    response_model=MembershipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear membresía",
    dependencies=[Depends(require_admin)],
)
def create_membership(data: MembershipCreate, db: Session = Depends(get_db)):
    """Crea una membresía."""
    try:
        return MembershipService.create_membership(db, data)
    except MembershipNameExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))


@router.patch(
    "/{membership_id}",
    response_model=MembershipResponse,
    summary="Actualizar membresía",
    dependencies=[Depends(require_admin)],
)
def update_membership(
    membership_id: int,
    data: MembershipUpdate,
    db: Session = Depends(get_db),
):
    """Actualiza parcialmente una membresía (solo los campos enviados)."""
    try:
        return MembershipService.update_membership(db, membership_id, data)
    except MembershipNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except MembershipNameExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))


@router.delete(
    "/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar membresía",
    dependencies=[Depends(require_admin)],
)
def delete_membership(membership_id: int, db: Session = Depends(get_db)):
    """Elimina una membresía que no tenga asignaciones."""
    try:
        MembershipService.delete_membership(db, membership_id)
    except MembershipNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except MembershipInUseError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))

    return Response(status_code=status.HTTP_204_NO_CONTENT)
