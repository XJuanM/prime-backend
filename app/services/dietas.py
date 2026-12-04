from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.enums.user_role import Roles
from app.models.alimentos import Alimento
from app.models.detalle_dieta import DetalleDieta
from app.models.dietas import Dieta
from app.models.dietas_asignadas import DietaAsignada
from app.models.usuarios import User
from app.schemas.dietas import DietaAlimentoCreate, DietaCreate, DietaUpdate


class DietaNoEncontrada(Exception):
    pass


class ClienteNoEncontrado(Exception):
    pass


class DietaYaAsignada(Exception):
    pass


class AsignacionNoEncontrada(Exception):
    pass


class AlimentoNoEncontrado(Exception):
    pass


class AlimentoYaEnDieta(Exception):
    pass


class DetalleNoEncontrado(Exception):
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


# --- Alimentos de la dieta -----------------------------------------------------
def _detalle_a_salida(detalle: DetalleDieta, alimento: Alimento) -> dict:
    """Los totales se calculan con los valores actuales del catálogo.

    El catálogo guarda calorías y proteínas por cada 100 g, y la cantidad de la
    dieta está en gramos; por eso se escala con cantidad / 100.
    """
    factor = detalle.cantidad / 100
    return {
        "cod_detalled": detalle.cod_detalled,
        "cod_dieta": detalle.cod_dieta,
        "id_alimento": detalle.id_alimento,
        "alimento_nombre": alimento.nombre,
        "cantidad": detalle.cantidad,
        "caloriastotales": round(factor * alimento.calorias, 2),
        "proteinastotales": round(factor * alimento.proteinas, 2),
    }


def _alimentos_de(db: Session, cod_dieta: int) -> list[dict]:
    """Alimentos de una dieta, sin validar quién consulta (lo valida quien llama)."""
    filas = db.execute(
        select(DetalleDieta, Alimento)
        .join(Alimento, Alimento.id_alimento == DetalleDieta.id_alimento)
        .where(DetalleDieta.cod_dieta == cod_dieta)
        .order_by(DetalleDieta.cod_detalled)
    ).all()
    return [_detalle_a_salida(detalle, alimento) for detalle, alimento in filas]


def listar_alimentos(db: Session, cod_dieta: int, id_usuario: int) -> list[dict]:
    obtener(db, cod_dieta, id_usuario)  # valida que la dieta sea del entrenador
    return _alimentos_de(db, cod_dieta)


def agregar_alimento(
    db: Session, cod_dieta: int, id_usuario: int, data: DietaAlimentoCreate
) -> dict:
    obtener(db, cod_dieta, id_usuario)

    alimento = db.get(Alimento, data.id_alimento)
    if alimento is None:
        raise AlimentoNoEncontrado()

    ya_existe = db.scalar(
        select(DetalleDieta.cod_detalled).where(
            DetalleDieta.cod_dieta == cod_dieta,
            DetalleDieta.id_alimento == alimento.id_alimento,
        )
    )
    if ya_existe is not None:
        raise AlimentoYaEnDieta()

    detalle = DetalleDieta(
        cod_dieta=cod_dieta,
        id_alimento=alimento.id_alimento,
        cantidad=data.cantidad,
    )
    try:
        db.add(detalle)
        db.commit()
    except IntegrityError:  # doble clic / petición concurrente
        db.rollback()
        raise AlimentoYaEnDieta()

    db.refresh(detalle)
    return _detalle_a_salida(detalle, alimento)


def quitar_alimento(db: Session, cod_dieta: int, id_usuario: int, cod_detalled: int) -> None:
    obtener(db, cod_dieta, id_usuario)
    detalle = db.scalar(
        select(DetalleDieta).where(
            DetalleDieta.cod_detalled == cod_detalled,
            DetalleDieta.cod_dieta == cod_dieta,
        )
    )
    if detalle is None:
        raise DetalleNoEncontrado()
    db.delete(detalle)
    db.commit()


# --- Vista del cliente ---------------------------------------------------------
def listar_asignadas_a_cliente(
    db: Session, id_cliente: int, skip: int, limit: int
) -> list[Dieta]:
    """Dietas que un entrenador le asignó a este cliente."""
    stmt = (
        select(Dieta)
        .join(DietaAsignada, DietaAsignada.cod_dieta == Dieta.cod_dieta)
        .where(DietaAsignada.id_cliente == id_cliente)
        .order_by(DietaAsignada.fecha_asignacion.desc(), Dieta.cod_dieta.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def listar_alimentos_de_asignada(
    db: Session, cod_dieta: int, id_cliente: int
) -> list[dict]:
    """Alimentos de una dieta, solo si está asignada a este cliente."""
    if _buscar_asignacion(db, cod_dieta, id_cliente) is None:
        raise DietaNoEncontrada()  # no revela si la dieta existe pero es de otro
    return _alimentos_de(db, cod_dieta)
