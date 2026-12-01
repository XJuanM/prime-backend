from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.v1.dependencies import get_current_user
from app.domain.enums.user_role import Roles
from app.infrastructure.database.session import get_db
from app.models.usuarios import User


router = APIRouter(
    prefix="/entrenadores",
    tags=["Entrenadores (consulta)"],
)


class TrainerPublic(BaseModel):
    """
    Datos de un entrenador que puede ver cualquier usuario autenticado.

    A propósito NO incluye correo, teléfono, dirección ni notas internas.
    """

    id: int
    first_name: str | None = None
    last_name: str | None = None
    job_title: str | None = None
    specialty: str | None = None
    is_available: bool | None = None


@router.get(
    "",
    response_model=list[TrainerPublic],
    summary="Listar entrenadores activos (solo lectura)",
)
def list_trainers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    # Cualquier rol con sesión válida: aquí entra también el cliente.
    _current_user: User = Depends(get_current_user),
):
    stmt = (
        select(User)
        .options(selectinload(User.trainer_profile))
        .where(User.role == Roles.ENTRENADOR, User.is_active.is_(True))
        .order_by(User.first_name, User.last_name, User.id)
        .offset(skip)
        .limit(limit)
    )

    trainers = db.scalars(stmt).all()

    return [
        TrainerPublic(
            id=t.id,
            first_name=t.first_name,
            last_name=t.last_name,
            job_title=t.trainer_profile.job_title if t.trainer_profile else None,
            specialty=t.trainer_profile.specialty if t.trainer_profile else None,
            is_available=(
                t.trainer_profile.is_available if t.trainer_profile else None
            ),
        )
        for t in trainers
    ]
