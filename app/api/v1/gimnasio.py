from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.schemas.gimnasio import GimnasioInfoResponse
from app.services.gimnasio_service import GimnasioService

# Cualquier usuario autenticado (incluidos clientes) puede ver la información.
router = APIRouter(
    prefix="/gimnasio",
    tags=["Gimnasio"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    "/informacion",
    response_model=GimnasioInfoResponse,
    summary="Información general del gimnasio",
)
def get_gimnasio_info(db: Session = Depends(get_db)):
    return GimnasioService.get_info(db)
