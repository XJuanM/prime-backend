from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.detalle_rutina import DetalleRutina
from app.models.ejercicios import Ejercicio
from app.models.rutinas import Rutinas
from app.models.usuarios import User
from app.schemas.rutina import (
    RutinaCreate,
    RutinaEjercicioUpdate,
    RutinaEjerciciosAssign,
    RutinaUpdate,
)

NOMBRES_DIA = {
    1: "lunes",
    2: "martes",
    3: "miércoles",
    4: "jueves",
    5: "viernes",
    6: "sábado",
    7: "domingo",
}


class RutinaError(Exception):
    pass


class RutinaNotFoundError(RutinaError):
    pass


class RutinaNameExistsError(RutinaError):
    pass


class UserNotFoundError(RutinaError):
    pass


class EjercicioNotFoundError(RutinaError):
    pass


class EjercicioAlreadyAssignedError(RutinaError):
    pass


class EjercicioNotInRutinaError(RutinaError):
    pass


class RutinaService:

    @staticmethod
    def _name_exists(
        db: Session, nombre: str, exclude_id: int | None = None
    ) -> bool:
        stmt = select(Rutinas.cod_rutina).where(
            func.lower(Rutinas.nombre) == nombre.lower()
        )
        if exclude_id is not None:
            stmt = stmt.where(Rutinas.cod_rutina != exclude_id)
        return db.scalar(stmt.limit(1)) is not None

    @staticmethod
    def list_rutinas(
        db: Session,
        *,
        search: str | None,
        id_usuario: int | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Rutinas], int]:
        filters = []

        if search:
            filters.append(Rutinas.nombre.ilike(f"%{search.strip()}%"))
        if id_usuario is not None:
            filters.append(Rutinas.id_usuario == id_usuario)

        total = (
            db.scalar(select(func.count(Rutinas.cod_rutina)).where(*filters))
            or 0
        )

        items = db.scalars(
            select(Rutinas)
            .where(*filters)
            .order_by(Rutinas.cod_rutina.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

        return list(items), total

    @staticmethod
    def get_rutina(db: Session, cod_rutina: int) -> Rutinas:
        rutina = db.get(Rutinas, cod_rutina)
        if rutina is None:
            raise RutinaNotFoundError("Rutina no encontrada.")
        return rutina

    @staticmethod
    def create_rutina(db: Session, data: RutinaCreate) -> Rutinas:
        if RutinaService._name_exists(db, data.nombre):
            raise RutinaNameExistsError("Ya existe una rutina con ese nombre.")

        if data.id_usuario is not None:
            if db.get(User, data.id_usuario) is None:
                raise UserNotFoundError("Cliente no encontrado.")

        rutina = Rutinas(
            nombre=data.nombre,
            objetivo=data.objetivo,
            id_usuario=data.id_usuario,
        )

        try:
            db.add(rutina)
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(rutina)
        return rutina

    @staticmethod
    def update_rutina(
        db: Session, cod_rutina: int, data: RutinaUpdate
    ) -> Rutinas:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        changes = data.model_dump(exclude_unset=True)

        new_nombre = changes.get("nombre")
        if new_nombre is not None and RutinaService._name_exists(
            db, new_nombre, exclude_id=rutina.cod_rutina
        ):
            raise RutinaNameExistsError("Ya existe una rutina con ese nombre.")

        if "id_usuario" in changes and changes["id_usuario"] is not None:
            if db.get(User, changes["id_usuario"]) is None:
                raise UserNotFoundError("Cliente no encontrado.")

        for field, value in changes.items():
            setattr(rutina, field, value)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(rutina)
        return rutina

    @staticmethod
    def delete_rutina(db: Session, cod_rutina: int) -> None:
        # Solo se borran la rutina y sus vínculos (detalle_rutina).
        # Los ejercicios del catálogo no se tocan.
        rutina = RutinaService.get_rutina(db, cod_rutina)
        try:
            db.delete(rutina)
            db.commit()
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def _renumerar(detalles, prioritario=None) -> None:
        """Numera "orden" de 1 a n dentro de cada día (sin huecos ni repetidos).

        A igual "orden", los que ya estaban van antes; "prioritario" (el ejercicio
        que se acaba de editar) gana los empates.
        """
        por_dia: dict[int, list[DetalleRutina]] = {}
        for detalle in detalles:
            por_dia.setdefault(detalle.dia, []).append(detalle)

        for lista in por_dia.values():
            lista.sort(key=lambda d: (d.orden, 0 if d is prioritario else 1))
            for idx, detalle in enumerate(lista, start=1):
                detalle.orden = idx

    @staticmethod
    def _ya_asignado(ejercicio_nombre: str, dia: int) -> EjercicioAlreadyAssignedError:
        return EjercicioAlreadyAssignedError(
            f"El ejercicio '{ejercicio_nombre}' ya está asignado el "
            f"{NOMBRES_DIA[dia]} en esta rutina."
        )

    @staticmethod
    def assign_ejercicios(
        db: Session, cod_rutina: int, data: RutinaEjerciciosAssign
    ) -> Rutinas:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        asignados = {(d.dia, d.id_ejercicio) for d in rutina.detalles}
        nuevos: list[DetalleRutina] = []

        for item in data.ejercicios:
            ejercicio = db.get(Ejercicio, item.ejercicio_id)
            if ejercicio is None:
                raise EjercicioNotFoundError(
                    f"El ejercicio con id {item.ejercicio_id} no existe."
                )

            clave = (item.dia, item.ejercicio_id)
            if clave in asignados:
                raise RutinaService._ya_asignado(ejercicio.nombre, item.dia)

            asignados.add(clave)
            nuevos.append(
                DetalleRutina(
                    id_ejercicio=item.ejercicio_id,
                    dia=item.dia,
                    series=item.series,
                    repeticiones=item.repeticiones,
                    descanso_segundos=item.descanso_segundos,
                    peso=item.peso,
                    orden=item.orden,
                    notas=item.notas,
                )
            )

        rutina.detalles.extend(nuevos)
        RutinaService._renumerar(rutina.detalles)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(rutina)
        return rutina

    @staticmethod
    def _buscar_detalle(rutina: Rutinas, cod_detalle: int) -> DetalleRutina:
        detalle = next(
            (d for d in rutina.detalles if d.cod_detalle == cod_detalle), None
        )
        if detalle is None:
            raise EjercicioNotInRutinaError(
                "Ese ejercicio no está asignado a esta rutina."
            )
        return detalle

    @staticmethod
    def update_ejercicio(
        db: Session,
        cod_rutina: int,
        cod_detalle: int,
        data: RutinaEjercicioUpdate,
    ) -> Rutinas:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        detalle = RutinaService._buscar_detalle(rutina, cod_detalle)
        changes = data.model_dump(exclude_unset=True)

        nuevo_dia = changes.get("dia", detalle.dia)
        if nuevo_dia != detalle.dia:
            if any(
                d.dia == nuevo_dia and d.id_ejercicio == detalle.id_ejercicio
                for d in rutina.detalles
            ):
                raise RutinaService._ya_asignado(detalle.ejercicio.nombre, nuevo_dia)
            if "orden" not in changes:
                # Al cambiarlo de día, queda de último en el día nuevo.
                ultimo = max(
                    (d.orden for d in rutina.detalles if d.dia == nuevo_dia),
                    default=0,
                )
                changes["orden"] = ultimo + 1

        for field, value in changes.items():
            setattr(detalle, field, value)

        RutinaService._renumerar(rutina.detalles, prioritario=detalle)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(rutina)
        return rutina

    @staticmethod
    def remove_ejercicio(
        db: Session, cod_rutina: int, cod_detalle: int
    ) -> Rutinas:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        detalle = RutinaService._buscar_detalle(rutina, cod_detalle)

        # Solo se borra el vínculo; el ejercicio sigue en el catálogo.
        rutina.detalles.remove(detalle)
        RutinaService._renumerar(rutina.detalles)

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(rutina)
        return rutina

    @staticmethod
    def assign_to_client(
        db: Session, cod_rutina: int, id_usuario: int
    ) -> Rutinas:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        user = db.get(User, id_usuario)
        if user is None:
            raise UserNotFoundError("Cliente no encontrado.")

        rutina.id_usuario = user.id_usuario
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(rutina)
        return rutina
