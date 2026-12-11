from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.usuarios import User
from app.schemas.rutina import (
    AsignacionCreate,
    AsignacionOut,
    RutinaAssignClient,
    RutinaCreate,
    RutinaEjercicioUpdate,
    RutinaEjerciciosAssign,
    RutinaListResponse,
    RutinaResponse,
    RutinaUpdate,
)
from app.services.role_helpers import is_client, is_staff
from app.services.rutina_service import (
    AsignacionNotFoundError,
    EjercicioAlreadyAssignedError,
    EjercicioNotFoundError,
    EjercicioNotInRutinaError,
    RutinaAlreadyAssignedError,
    RutinaNameExistsError,
    RutinaNotFoundError,
    RutinaService,
    UserNotFoundError,
)

def require_staff(current_user: User = Depends(get_current_user)) -> User:
    """Administradores, super administradores y entrenadores."""
    if is_staff(current_user):
        return current_user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tienes permisos para gestionar rutinas.",
    )


router = APIRouter(
    prefix="/rutinas",
    tags=["Rutinas"],
)


# RF-21: Consultar rutinas (listado general o filtrado por cliente)
@router.get("", response_model=RutinaListResponse)
def list_rutinas(
    search: str | None = Query(default=None, max_length=30),
    id_usuario: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista rutinas. Si el usuario es cliente, solo ve sus rutinas asignadas."""
    if is_client(current_user):
        id_usuario = current_user.id_usuario

    items, total = RutinaService.list_rutinas(
        db,
        search=search,
        id_usuario=id_usuario,
        page=page,
        page_size=page_size,
    )
    return RutinaListResponse(
        items=[
            RutinaResponse(
                cod_rutina=item.cod_rutina,
                id_usuario=item.id_usuario,
                nombre=item.nombre,
                objetivo=item.objetivo,
                ejercicios=item.ejercicios or [],
            )
            for item in items
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


# IMPORTANTE: esta ruta fija va ANTES de "/{cod_rutina}"; si no, FastAPI intenta
# convertir "asignaciones" a int y responde 422.
@router.get(
    "/asignaciones",
    response_model=list[AsignacionOut],
    dependencies=[Depends(require_staff)],
)
def list_asignaciones(db: Session = Depends(get_db)):
    """Asignaciones rutina <-> cliente (una rutina puede tener varios clientes)."""
    return RutinaService.list_asignaciones(db)


# RF-21: Consultar detalle de una rutina por su código
@router.get("/{cod_rutina}", response_model=RutinaResponse)
def get_rutina(
    cod_rutina: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Obtiene una rutina por su código."""
    try:
        rutina = RutinaService.get_rutina(db, cod_rutina)
    except RutinaNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )

    if is_client(current_user) and not RutinaService.esta_asignada(
        db, rutina.cod_rutina, current_user.id_usuario
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes consultar una rutina asignada a otro cliente.",
        )

    return RutinaResponse(
        cod_rutina=rutina.cod_rutina,
        id_usuario=rutina.id_usuario,
        nombre=rutina.nombre,
        objetivo=rutina.objetivo,
        ejercicios=rutina.ejercicios or [],
    )


# RF-020: Creación de rutina
@router.post(
    "",
    response_model=RutinaResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff)],
)
def create_rutina(
    data: RutinaCreate,
    db: Session = Depends(get_db),
):
    """Crea una nueva rutina."""
    try:
        rutina = RutinaService.create_rutina(db, data)
        return RutinaResponse(
            cod_rutina=rutina.cod_rutina,
            id_usuario=rutina.id_usuario,
            nombre=rutina.nombre,
            objetivo=rutina.objetivo,
            ejercicios=rutina.ejercicios or [],
        )
    except RutinaNameExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


# RF-020.1: Asignar ejercicios a una rutina
@router.post(
    "/{cod_rutina}/ejercicios",
    response_model=RutinaResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff)],
)
def assign_ejercicios_to_rutina(
    cod_rutina: int,
    data: RutinaEjerciciosAssign,
    db: Session = Depends(get_db),
):
    """Asigna uno o varios ejercicios a una rutina."""
    try:
        rutina = RutinaService.assign_ejercicios(db, cod_rutina, data)
        return RutinaResponse(
            cod_rutina=rutina.cod_rutina,
            id_usuario=rutina.id_usuario,
            nombre=rutina.nombre,
            objetivo=rutina.objetivo,
            ejercicios=rutina.ejercicios or [],
        )
    except (RutinaNotFoundError, EjercicioNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    except EjercicioAlreadyAssignedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )


# Editar un ejercicio de la rutina (por ejemplo, moverlo a otro día)
@router.patch(
    "/{cod_rutina}/ejercicios/{cod_detalle}",
    response_model=RutinaResponse,
    dependencies=[Depends(require_staff)],
)
def update_ejercicio_of_rutina(
    cod_rutina: int,
    cod_detalle: int,
    data: RutinaEjercicioUpdate,
    db: Session = Depends(get_db),
):
    """Actualiza parcialmente un ejercicio de la rutina (día, series, peso...)."""
    try:
        rutina = RutinaService.update_ejercicio(db, cod_rutina, cod_detalle, data)
        return RutinaResponse(
            cod_rutina=rutina.cod_rutina,
            id_usuario=rutina.id_usuario,
            nombre=rutina.nombre,
            objetivo=rutina.objetivo,
            ejercicios=rutina.ejercicios or [],
        )
    except (RutinaNotFoundError, EjercicioNotInRutinaError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    except EjercicioAlreadyAssignedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )


# RF-020.1: Quitar un ejercicio de una rutina (se identifica por el id del detalle)
@router.delete(
    "/{cod_rutina}/ejercicios/{cod_detalle}",
    response_model=RutinaResponse,
    dependencies=[Depends(require_staff)],
)
def remove_ejercicio_from_rutina(
    cod_rutina: int,
    cod_detalle: int,
    db: Session = Depends(get_db),
):
    """Quita un ejercicio de una rutina."""
    try:
        rutina = RutinaService.remove_ejercicio(db, cod_rutina, cod_detalle)
        return RutinaResponse(
            cod_rutina=rutina.cod_rutina,
            id_usuario=rutina.id_usuario,
            nombre=rutina.nombre,
            objetivo=rutina.objetivo,
            ejercicios=rutina.ejercicios or [],
        )
    except (RutinaNotFoundError, EjercicioNotInRutinaError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


# RF-021: Editar rutina
@router.patch(
    "/{cod_rutina}",
    response_model=RutinaResponse,
    dependencies=[Depends(require_staff)],
)
def update_rutina(
    cod_rutina: int,
    data: RutinaUpdate,
    db: Session = Depends(get_db),
):
    """Actualiza parcialmente una rutina."""
    try:
        rutina = RutinaService.update_rutina(db, cod_rutina, data)
        return RutinaResponse(
            cod_rutina=rutina.cod_rutina,
            id_usuario=rutina.id_usuario,
            nombre=rutina.nombre,
            objetivo=rutina.objetivo,
            ejercicios=rutina.ejercicios or [],
        )
    except (RutinaNotFoundError, UserNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    except RutinaNameExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )


# RF-022 y RF-025: Asignar rutina a un cliente
@router.post(
    "/{cod_rutina}/asignar",
    response_model=RutinaResponse,
    dependencies=[Depends(require_staff)],
)
def assign_rutina_to_client(
    cod_rutina: int,
    data: RutinaAssignClient,
    db: Session = Depends(get_db),
):
    """Asigna una rutina existente a un cliente (se suma a los que ya la tienen)."""
    try:
        rutina = RutinaService.assign_to_client(db, cod_rutina, data.id_usuario)
        return RutinaResponse(
            cod_rutina=rutina.cod_rutina,
            id_usuario=rutina.id_usuario,
            nombre=rutina.nombre,
            objetivo=rutina.objetivo,
            ejercicios=rutina.ejercicios or [],
        )
    except (RutinaNotFoundError, UserNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )


# Asignar una rutina a un cliente (la misma rutina puede ir a varios clientes)
@router.post(
    "/{cod_rutina}/asignaciones",
    response_model=AsignacionOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff)],
)
def asignar_rutina(
    cod_rutina: int,
    data: AsignacionCreate,
    db: Session = Depends(get_db),
):
    try:
        return RutinaService.asignar(db, cod_rutina, data.id_cliente)
    except (RutinaNotFoundError, UserNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    except RutinaAlreadyAssignedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )


# Quitar la rutina a un cliente
@router.delete(
    "/{cod_rutina}/asignaciones/{id_cliente}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_staff)],
)
def desasignar_rutina(
    cod_rutina: int,
    id_cliente: int,
    db: Session = Depends(get_db),
):
    try:
        RutinaService.desasignar(db, cod_rutina, id_cliente)
    except (RutinaNotFoundError, AsignacionNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# RF-024: Eliminar rutina
@router.delete(
    "/{cod_rutina}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_staff)],
)
def delete_rutina(
    cod_rutina: int,
    db: Session = Depends(get_db),
):
    """Elimina una rutina."""
    try:
        RutinaService.delete_rutina(db, cod_rutina)
    except RutinaNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)