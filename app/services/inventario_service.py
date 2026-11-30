from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.inventario import Inventario, InventarioEstado
from app.schemas.inventario import InventarioCreate, InventarioUpdate


class InventarioError(Exception):
    pass


class InventarioNotFoundError(InventarioError):
    pass


class InventarioService:

    @staticmethod
    def list_items(
        db: Session,
        *,
        search: str | None,
        status: InventarioEstado | None,
        machine_id: int | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Inventario], int]:
        filters = []

        if search:
            filters.append(Inventario.name.ilike(f"%{search.strip()}%"))
        if status is not None:
            filters.append(Inventario.status == status)
        if machine_id is not None:
            filters.append(Inventario.machine_id == machine_id)

        total = db.scalar(select(func.count(Inventario.id)).where(*filters)) or 0

        items = db.scalars(
            select(Inventario)
            .where(*filters)
            .order_by(Inventario.name, Inventario.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

        return list(items), total

    @staticmethod
    def get_item(db: Session, item_id: int) -> Inventario:
        item = db.get(Inventario, item_id)
        if item is None:
            raise InventarioNotFoundError("Elemento de inventario no encontrado.")
        return item

    @staticmethod
    def create_item(db: Session, data: InventarioCreate) -> Inventario:
        item = Inventario(
            name=data.name,
            status=data.status,
            quantity=data.quantity,
            machine_id=data.machine_id,
            maintenance_date=data.maintenance_date,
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
    def update_item(
        db: Session, item_id: int, data: InventarioUpdate
    ) -> Inventario:
        item = InventarioService.get_item(db, item_id)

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
    def delete_item(db: Session, item_id: int) -> None:
        item = InventarioService.get_item(db, item_id)

        try:
            db.delete(item)
            db.commit()
        except Exception:
            db.rollback()
            raise
