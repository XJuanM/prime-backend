from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.enums.user_role import Roles
from app.models.dietas import Dieta
from app.models.dietas_asignadas import DietaAsignada
from app.models.usuarios import User
from app.schemas.dietas import DietaCreate, DietaUpdate


class DietaNoEncontrada(Exception):
    pass


class ClienteNoEncontrado(Exception):
    pass


class DietaYaAsignada(Exception):
    pass


class AsignacionNoEncontrada(Exception):
    pass


def obtener(db: Session, cod_dieta: int, id_usuario: int) -> Dieta:
    dieta = db.scalar(
        select(Dieta).where(Dieta.cod_dieta == cod_dieta, Dieta.id_usuario == id_usuario)
    )
    if dieta is None:
        raise DietaNoEncontrada()
    return dieta


def listar(db: Session, id_usuario: int, skip: int, limit: int) -> list[Dieta]:
    stmt = (
        select(Dieta)
        .where(Dieta.id_usuario == id_usuario)
        .order_by(Dieta.cod_dieta)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def crear(db: Session, data: DietaCreate, id_usuario: int) -> Dieta:
    dieta = Dieta(**data.model_dump(), id_usuario=id_usuario)
    db.add(dieta)
    db.commit()
    db.refresh(dieta)
    return dieta


def actualizar(db: Session, cod_dieta: int, id_usuario: int, data: DietaUpdate) -> Dieta:
    dieta = obtener(db, cod_dieta, id_usuario)
    for campo, valor in data.model_dump(exclude_unset=True).items():
        setattr(dieta, campo, valor)
    db.commit()
    db.refresh(dieta)
    return dieta


def eliminar(db: Session, cod_dieta: int, id_usuario: int) -> None:
    # Las asignaciones se borran solas (ON DELETE CASCADE en dietas_asignadas).
    dieta = obtener(db, cod_dieta, id_usuario)
    db.delete(dieta)
    db.commit()


# --- Asignaciones --------------------------------------------------------------
def listar_asignaciones(db: Session, id_usuario: int) -> list[DietaAsignada]:
    """Asignaciones de todas las dietas que pertenecen al entrenador."""
    stmt = (
        select(DietaAsignada)
        .join(Dieta, Dieta.cod_dieta == DietaAsignada.cod_dieta)
        .where(Dieta.id_usuario == id_usuario)
        .order_by(DietaAsignada.cod_asignacion)
    )
    return list(db.scalars(stmt).all())


def _buscar_asignacion(db: Session, cod_dieta: int, id_cliente: int) -> DietaAsignada | None:
    return db.scalar(
        select(DietaAsignada).where(
            DietaAsignada.cod_dieta == cod_dieta,
            DietaAsignada.id_cliente == id_cliente,
        )
    )


def asignar(db: Session, cod_dieta: int, id_usuario: int, id_cliente: int) -> DietaAsignada:
    dieta = obtener(db, cod_dieta, id_usuario)  # valida que la dieta sea del entrenador

    cliente = db.get(User, id_cliente)
    if cliente is None or not cliente.is_active or cliente.role != Roles.CLIENTE:
        raise ClienteNoEncontrado()

    if _buscar_asignacion(db, dieta.cod_dieta, cliente.id_usuario) is not None:
        raise DietaYaAsignada()

    asignacion = DietaAsignada(cod_dieta=dieta.cod_dieta, id_cliente=cliente.id_usuario)
    try:
        db.add(asignacion)
        db.commit()
    except IntegrityError:  # doble clic / petición concurrente
        db.rollback()
        raise DietaYaAsignada()

    db.refresh(asignacion)
    return asignacion


def desasignar(db: Session, cod_dieta: int, id_usuario: int, id_cliente: int) -> None:
    dieta = obtener(db, cod_dieta, id_usuario)
    asignacion = _buscar_asignacion(db, dieta.cod_dieta, id_cliente)
    if asignacion is None:
        raise AsignacionNoEncontrada()
    db.delete(asignacion)
    db.commit()
