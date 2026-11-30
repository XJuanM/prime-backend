from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.clases import Clase
from app.schemas.clases import ClaseCreate, ClaseUpdate


def list_clases(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    estado: str | None = None,
    categoria: str | None = None,
    search: str | None = None,
) -> tuple[list[Clase], int]:
    query = select(Clase)
    if estado:
        query = query.where(Clase.estado == estado)
    if categoria:
        query = query.where(Clase.categoria == categoria)
    if search:
        like = f"%{search}%"
        query = query.where(
            Clase.nombre.ilike(like)
            | Clase.salon.ilike(like)
            | Clase.entrenador_encargado.ilike(like)
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(Clase.cod_clase)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def get_clase(db: Session, cod_clase: int) -> Clase | None:
    return db.get(Clase, cod_clase)


def create_clase(db: Session, data: ClaseCreate) -> Clase:
    clase = Clase(**data.model_dump())
    db.add(clase)
    db.commit()
    db.refresh(clase)
    return clase


def update_clase(db: Session, clase: Clase, data: ClaseUpdate) -> Clase:
    for campo, valor in data.model_dump(exclude_unset=True).items():
        setattr(clase, campo, valor)
    db.commit()
    db.refresh(clase)
    return clase


def delete_clase(db: Session, clase: Clase) -> None:
    db.delete(clase)
    db.commit()