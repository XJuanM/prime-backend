from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.domain.enums.user_role import Roles
from app.infrastructure.database.session import get_db
from app.models.usuarios import User
from app.schemas.clases import (
    ClaseCreate,
    ClaseEstado,
    ClaseInscritoResponse,
    ClaseListResponse,
    ClaseResponse,
    ClaseUpdate,
)
from app.services.clase_service import ClaseNotFoundError, ClaseService


def require_roles(
    *allowed: Roles,
    detail: str = "No tienes permisos para gestionar las clases.",
):
    """Dependencia que solo deja pasar a los roles indicados."""

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=detail,
            )
        return current_user

    return checker


# Consultar, crear y editar: administradores y entrenadores.
# Eliminar: solo administradores.
can_read = require_roles(Roles.SUPER_ADMIN, Roles.ADMINISTRADOR, Roles.ENTRENADOR)
can_write = require_roles(Roles.SUPER_ADMIN, Roles.ADMINISTRADOR, Roles.ENTRENADOR)
can_delete = require_roles(
    Roles.SUPER_ADMIN,
    Roles.ADMINISTRADOR,
    detail="Solo un administrador puede eliminar clases.",
)


router = APIRouter(
    prefix="/clases",
    tags=["Clases"],
)


@router.get(
    "",
    response_model=ClaseListResponse,
    summary="Listar clases",
    dependencies=[Depends(can_read)],
)
def list_clases(
    search: str | None = Query(default=None, max_length=100),
    estado: ClaseEstado | None = None,
    categoria: str | None = Query(default=None, max_length=50),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Lista las clases con filtros y paginación."""
    items, total = ClaseService.list_items(
        db,
        search=search,
        estado=estado,
        categoria=categoria,
        page=page,
        page_size=page_size,
    )
    return ClaseListResponse(
        items=[ClaseResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{cod_clase}/inscritos",
    response_model=list[ClaseInscritoResponse],
    summary="Listar inscritos de una clase",
    dependencies=[Depends(can_read)],
)
def list_class_enrollments(cod_clase: int, db: Session = Depends(get_db)):
    try:
        return ClaseService.list_inscritos(db, cod_clase)
    except ClaseNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


@router.get(
    "/{cod_clase}",
    response_model=ClaseResponse,
    summary="Consultar clase",
    dependencies=[Depends(can_read)],
)
def get_clase(cod_clase: int, db: Session = Depends(get_db)):
    try:
        return ClaseService.get_item(db, cod_clase)
    except ClaseNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


@router.post(
    "",
    response_model=ClaseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear clase",
    dependencies=[Depends(can_write)],
)
def create_clase(data: ClaseCreate, db: Session = Depends(get_db)):
    return ClaseService.create_item(db, data)


@router.patch(
    "/{cod_clase}",
    response_model=ClaseResponse,
    summary="Actualizar clase",
    dependencies=[Depends(can_write)],
)
def update_clase(
    cod_clase: int,
    data: ClaseUpdate,
    db: Session = Depends(get_db),
):
    """Actualiza parcialmente una clase (solo los campos enviados)."""
    try:
        return ClaseService.update_item(db, cod_clase, data)
    except ClaseNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


@router.delete(
    "/{cod_clase}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar clase",
    dependencies=[Depends(can_delete)],
)
def delete_clase(cod_clase: int, db: Session = Depends(get_db)):
    try:
        ClaseService.delete_item(db, cod_clase)
    except ClaseNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)