from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.domain.enums.user_role import Roles
from app.infrastructure.database.session import get_db
from app.models.usuarios import User
from app.schemas.inscripciones import (
    ClaseClienteListResponse,
    ClaseClienteResponse,
    InscripcionResponse,
)
from app.services.inscripcion_service import (
    ClaseInactivaError,
    ClaseNoEncontradaError,
    InscripcionService,
    NoInscritoError,
    YaInscritoError,
)


def solo_cliente(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != Roles.CLIENTE or not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo los clientes pueden inscribirse a clases.",
        )
    return current_user


router = APIRouter(
    prefix="/cliente/clases",
    tags=["Clases (cliente)"],
)


@router.get("", response_model=ClaseClienteListResponse, summary="Clases activas con estado de inscripción")
def listar_clases(
    user: User = Depends(solo_cliente),
    db: Session = Depends(get_db),
):
    rows = InscripcionService.listar_clases_activas(db, user.id_usuario)
    items = [
        ClaseClienteResponse(
            cod_clase=c.cod_clase,
            nombre=c.nombre,
            salon=c.salon,
            estado=c.estado,
            entrenador_encargado=c.entrenador_encargado,
            categoria=c.categoria,
            inscrito=bool(inscrito),
        )
        for c, inscrito in rows
    ]
    return ClaseClienteListResponse(items=items, total=len(items))


@router.post(
    "/{cod_clase}/inscripcion",
    response_model=InscripcionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Inscribirse a una clase",
)
def inscribirse(
    cod_clase: int,
    user: User = Depends(solo_cliente),
    db: Session = Depends(get_db),
):
    try:
        InscripcionService.inscribir(db, user.id_usuario, cod_clase)
    except ClaseNoEncontradaError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    except (ClaseInactivaError, YaInscritoError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    return InscripcionResponse(cod_clase=cod_clase, inscrito=True)


@router.delete(
    "/{cod_clase}/inscripcion",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar inscripción",
)
def cancelar_inscripcion(
    cod_clase: int,
    user: User = Depends(solo_cliente),
    db: Session = Depends(get_db),
):
    try:
        InscripcionService.cancelar(db, user.id_usuario, cod_clase)
    except NoInscritoError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))
    return Response(status_code=status.HTTP_204_NO_CONTENT)