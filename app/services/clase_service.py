from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.clases import Clase
from app.schemas.clases import ClaseCreate, ClaseUpdate


class ClaseError(Exception):
    pass


class ClaseNotFoundError(ClaseError):
    pass


class ClaseService:

    @staticmethod
    def list_items(
        db: Session,
        *,
        search: str | None,
        estado: str | None,
        categoria: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Clase], int]:
        filters = []

        if search:
            like = f"%{search.strip()}%"
            filters.append(
                or_(
                    Clase.nombre.ilike(like),
                    Clase.salon.ilike(like),
                    Clase.entrenador_encargado.ilike(like),
                )
            )
        if estado is not None:
            filters.append(Clase.estado == estado)
        if categoria:
            filters.append(Clase.categoria == categoria)

        total = db.scalar(select(func.count(Clase.cod_clase)).where(*filters)) or 0

        items = db.scalars(
            select(Clase)
            .where(*filters)
            .order_by(Clase.nombre, Clase.cod_clase)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

        return list(items), total

    @staticmethod
    def get_item(db: Session, cod_clase: int) -> Clase:
        item = db.get(Clase, cod_clase)
        if item is None:
            raise ClaseNotFoundError("Clase no encontrada.")
        return item

    @staticmethod
    def create_item(db: Session, data: ClaseCreate) -> Clase:
        item = Clase(
            nombre=data.nombre,
            salon=data.salon,
            estado=data.estado,
            entrenador_encargado=data.entrenador_encargado,
            categoria=data.categoria,
        )

        try:
            db.add(item)
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(item)
        return item

    @staticmethod
    def update_item(db: Session, cod_clase: int, data: ClaseUpdate) -> Clase:
        item = ClaseService.get_item(db, cod_clase)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(item, field, value)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(item)
        return item

    @staticmethod
    def delete_item(db: Session, cod_clase: int) -> None:
        item = ClaseService.get_item(db, cod_clase)

        try:
            db.delete(item)
            db.commit()
        except Exception:
            db.rollback()
            raise
