from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.domain.enums.user_role import Roles
from app.infrastructure.database.session import get_db
from app.models.usuarios import User
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserStatusUpdate,
    UserResponse,
)
from app.services.user_service import (
    UserService,
    UserNotFoundError,
    UserAlreadyExistsError,
    UserPermissionError,
    UserHasRelatedDataError,
    UserServiceError,
)


router = APIRouter(
    prefix="/users",
    tags=["Gestión de usuarios"]
)


def require_roles(*allowed: Roles):
    """Dependencia que solo deja pasar a los roles indicados."""

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para gestionar usuarios.",
            )
        return current_user

    return checker


# Quién puede entrar a cada grupo de endpoints.
# El detalle fino (qué rol puede crear qué rol, qué usuarios ve cada uno)
# lo resuelve UserService.
can_read_or_create = require_roles(
    Roles.SUPER_ADMIN, Roles.ADMINISTRADOR, Roles.ENTRENADOR
)
can_manage = require_roles(Roles.SUPER_ADMIN, Roles.ADMINISTRADOR)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario",
)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(can_read_or_create),
):
    try:
        # Super admin: cualquier rol. Administrador: entrenadores y clientes.
        # Entrenador: solo clientes.
        UserService.ensure_can_create(current_user, data.role)
        return UserService.create_user(db, data)

    except UserPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc)
        )

    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        )


@router.get(
    "",
    response_model=list[UserResponse],
    summary="Listar usuarios",
)
def list_users(
    role: Roles | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(can_read_or_create),
):
    # El entrenador solo recibe clientes (filtro aplicado en el servicio).
    return UserService.list_users(
        db=db,
        role=role,
        is_active=is_active,
        skip=skip,
        limit=limit,
        current_user=current_user,
    )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Consultar usuario",
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(can_read_or_create),
):
    try:
        # Si el usuario no es visible para este rol, responde 404.
        return UserService.get_visible_user(db, user_id, current_user)

    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Actualizar usuario",
)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(can_manage),
):
    try:
        # Si no puede verlo (admin -> super admin), responde 404.
        UserService.get_visible_user(db, user_id, current_user)
        return UserService.update_user(db, user_id, data, current_user)

    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )

    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        )

    except UserPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc)
        )

    except UserServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
    summary="Cambiar estado del usuario",
)
def change_user_status(
    user_id: int,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(can_manage),
):
    try:
        UserService.get_visible_user(db, user_id, current_user)
        return UserService.change_status(
            db=db,
            user_id=user_id,
            is_active=data.is_active,
            current_user=current_user,
        )

    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )

    except UserPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc)
        )

    except UserServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar usuario",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(can_manage),
):
    try:
        UserService.get_visible_user(db, user_id, current_user)
        UserService.delete_user(db, user_id, current_user)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )

    except UserPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc)
        )

    except UserHasRelatedDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        )

    except UserServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )
