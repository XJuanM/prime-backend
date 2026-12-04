from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.usuarios import User
from app.schemas.dietas import (
    AsignacionCreate,
    AsignacionOut,
    DietaAlimentoCreate,
    DietaAlimentoOut,
    DietaCreate,
    DietaOut,
    DietaUpdate,
)
from app.services import dietas

router = APIRouter(
    prefix="/dietas",
    tags=["dietas"]
)

NO_ENCONTRADA = "Dieta no encontrada"


# Crear una dieta para el usuario autenticado
@router.post("/", response_model=DietaOut, status_code=status.HTTP_201_CREATED)
def crear_dieta(
    data: DietaCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return dietas.crear(db, data, user.id_usuario)


# Listar las dietas del usuario autenticado (paginado)
@router.get("/", response_model=list[DietaOut])
def listar_dietas(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return dietas.listar(db, user.id_usuario, skip, limit)


# IMPORTANTE: esta ruta fija va ANTES de "/{cod_dieta}"; si no, FastAPI intenta
# convertir "asignaciones" a int y responde 422.
@router.get("/asignaciones", response_model=list[AsignacionOut])
def listar_asignaciones(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return dietas.listar_asignaciones(db, user.id_usuario)


# --- Vista del cliente: también van ANTES de "/{cod_dieta}" ---------------------
# Dietas que un entrenador le asignó al usuario autenticado
@router.get("/asignadas", response_model=list[DietaOut])
def listar_dietas_asignadas(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return dietas.listar_asignadas_a_cliente(db, user.id_usuario, skip, limit)


# Alimentos de una dieta asignada al usuario autenticado
@router.get("/asignadas/{cod_dieta}/alimentos", response_model=list[DietaAlimentoOut])
def listar_alimentos_de_dieta_asignada(
    cod_dieta: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return dietas.listar_alimentos_de_asignada(db, cod_dieta, user.id_usuario)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)


# Obtener una dieta por su código
@router.get("/{cod_dieta}", response_model=DietaOut)
def obtener_dieta(
    cod_dieta: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return dietas.obtener(db, cod_dieta, user.id_usuario)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)


# Actualizar parcialmente una dieta
@router.patch("/{cod_dieta}", response_model=DietaOut)
def actualizar_dieta(
    cod_dieta: int,
    data: DietaUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return dietas.actualizar(db, cod_dieta, user.id_usuario, data)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)


# Eliminar una dieta (y sus asignaciones)
@router.delete("/{cod_dieta}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_dieta(
    cod_dieta: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        dietas.eliminar(db, cod_dieta, user.id_usuario)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)


# Asignar una dieta a un cliente
@router.post(
    "/{cod_dieta}/asignaciones",
    response_model=AsignacionOut,
    status_code=status.HTTP_201_CREATED,
)
def asignar_dieta(
    cod_dieta: int,
    data: AsignacionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return dietas.asignar(db, cod_dieta, user.id_usuario, data.id_cliente)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)
    except dietas.ClienteNoEncontrado:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cliente no encontrado")
    except dietas.DietaYaAsignada:
        raise HTTPException(status.HTTP_409_CONFLICT, "La dieta ya está asignada a este cliente")


# Quitar la dieta a un cliente
@router.delete(
    "/{cod_dieta}/asignaciones/{id_cliente}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def desasignar_dieta(
    cod_dieta: int,
    id_cliente: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        dietas.desasignar(db, cod_dieta, user.id_usuario, id_cliente)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)
    except dietas.AsignacionNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El cliente no tiene esta dieta asignada")


# Listar los alimentos de una dieta (con calorías y proteínas totales)
@router.get("/{cod_dieta}/alimentos", response_model=list[DietaAlimentoOut])
def listar_alimentos_de_dieta(
    cod_dieta: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return dietas.listar_alimentos(db, cod_dieta, user.id_usuario)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)


# Agregar un alimento a una dieta
@router.post(
    "/{cod_dieta}/alimentos",
    response_model=DietaAlimentoOut,
    status_code=status.HTTP_201_CREATED,
)
def agregar_alimento_a_dieta(
    cod_dieta: int,
    data: DietaAlimentoCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return dietas.agregar_alimento(db, cod_dieta, user.id_usuario, data)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)
    except dietas.AlimentoNoEncontrado:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alimento no encontrado")
    except dietas.AlimentoYaEnDieta:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese alimento ya está en la dieta")


# Quitar un alimento de una dieta
@router.delete(
    "/{cod_dieta}/alimentos/{cod_detalled}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def quitar_alimento_de_dieta(
    cod_dieta: int,
    cod_detalled: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        dietas.quitar_alimento(db, cod_dieta, user.id_usuario, cod_detalled)
    except dietas.DietaNoEncontrada:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_ENCONTRADA)
    except dietas.DetalleNoEncontrado:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El alimento no está en esta dieta")
