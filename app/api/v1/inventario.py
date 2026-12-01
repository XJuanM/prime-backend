from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.domain.enums.user_role import Roles
from app.infrastructure.database.session import get_db
from app.models.inventario import InventarioEstado
from app.models.usuarios import User
from app.schemas.inventario import (
    InventarioCreate,
    InventarioListResponse,
    InventarioResponse,
    InventarioUpdate,
)
from app.services.inventario_service import (
    InventarioNotFoundError,
    InventarioService,
)


def require_roles(
    *allowed: Roles,
    detail: str = "No tienes permisos para gestionar el inventario.",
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
    detail="Solo un administrador puede eliminar equipos del inventario.",
)


router = APIRouter(
    prefix="/inventario",
    tags=["Inventario"],
)


@router.get(
    "",
    response_model=InventarioListResponse,
    summary="Listar inventario",
    dependencies=[Depends(can_read)],
)
def list_items(
    search: str | None = Query(default=None, max_length=100),
    estado: InventarioEstado | None = None,
    machine_id: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Lista el inventario con filtros y paginación."""
    items, total = InventarioService.list_items(
        db,
        search=search,
        status=estado,
        machine_id=machine_id,
        page=page,
        page_size=page_size,
    )
    return InventarioListResponse(
        items=[InventarioResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{item_id}",
    response_model=InventarioResponse,
    summary="Consultar elemento",
    dependencies=[Depends(can_read)],
)
def get_item(item_id: int, db: Session = Depends(get_db)):
    try:
        return InventarioService.get_item(db, item_id)
    except InventarioNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


@router.post(
    "",
    response_model=InventarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear elemento",
    dependencies=[Depends(can_write)],
)
def create_item(data: InventarioCreate, db: Session = Depends(get_db)):
    return InventarioService.create_item(db, data)


@router.patch(
    "/{item_id}",
    response_model=InventarioResponse,
    summary="Actualizar elemento",
    dependencies=[Depends(can_write)],
)
def update_item(
    item_id: int,
    data: InventarioUpdate,
    db: Session = Depends(get_db),
):
    """Actualiza parcialmente un elemento (solo los campos enviados)."""
    try:
        return InventarioService.update_item(db, item_id, data)
    except InventarioNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar elemento",
    dependencies=[Depends(can_delete)],
)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    try:
        InventarioService.delete_item(db, item_id)
    except InventarioNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
