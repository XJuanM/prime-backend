from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.dependencies import bearer_scheme, get_current_user
from app.core.config import settings
from app.domain.enums.user_role import Roles
from app.infrastructure.database.session import get_db
from app.models.usuarios import User
from app.models.UserSession import UserSession
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import ClientProfileCreate, UserCreate, UserResponse
from app.services.auth_service import (
    AccountLockedError,
    AuthenticationError,
    authenticate_user,
)
from app.services.user_service import UserAlreadyExistsError, UserService

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=TokenResponse, summary="Iniciar sesión")
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Autentica al usuario y devuelve su token."""
    try:
        access_token, expires_in = authenticate_user(
            db=db,
            email=str(data.email),
            password=data.password,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )

        return TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
        )

    except AccountLockedError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos fallidos. Inténtalo de nuevo más tarde.",
            headers={"Retry-After": str(exc.retry_after_seconds)},
        )
    
    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo electrónico o contraseña incorrectos.",
        )

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registro público de clientes",
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """Registro público: siempre crea un usuario con rol Cliente."""
    try:
        return UserService.create_user(
            db,
            UserCreate(
                first_name=data.first_name,
                last_name=data.last_name,
                email=data.email,
                phone=data.phone,
                password=data.password,
                role=Roles.CLIENTE,  # fijo: el visitante no elige su rol
                client_profile=ClientProfileCreate(address=data.address),
            ),
        )

    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get("/me", response_model=UserResponse, summary="Consultar usuario autenticado")
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    """Devuelve el perfil del usuario autenticado."""
    return current_user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión")
def logout(
    credentials=Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoca únicamente la sesión del token actual."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autorizado.",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido.",
        )

    session_record = db.scalar(
        select(UserSession).where(
            UserSession.jti == payload["jti"],
            UserSession.user_id == current_user.id_usuario,
        )
    )

    if session_record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión no encontrada.",
        )

    session_record.is_active = False
    session_record.revoked_at = (
        datetime.now(timezone.utc).replace(tzinfo=None)
    )

    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)