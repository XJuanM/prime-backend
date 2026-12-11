from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.enums.user_role import Roles
from app.models.detalle_rutina import DetalleRutina
from app.models.ejercicios import Ejercicio
from app.models.rutinas import Rutinas
from app.models.rutinas_asignadas import RutinaAsignada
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


class RutinaAlreadyAssignedError(RutinaError):
    pass


class AsignacionNotFoundError(RutinaError):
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
            # Rutinas asignadas a ese cliente (una rutina puede tener varios).
            filters.append(
                Rutinas.cod_rutina.in_(
                    select(RutinaAsignada.cod_rutina).where(
                        RutinaAsignada.id_cliente == id_usuario
                    )
                )
            )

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
    def _get_cliente(db: Session, id_cliente: int) -> User:
        cliente = db.get(User, id_cliente)
        if (
            cliente is None
            or not cliente.is_active
            or cliente.role != Roles.CLIENTE
        ):
            raise UserNotFoundError("Cliente no encontrado.")
        return cliente

    @staticmethod
    def create_rutina(db: Session, data: RutinaCreate) -> Rutinas:
        if RutinaService._name_exists(db, data.nombre):
            raise RutinaNameExistsError(
                "Ya existe una rutina con ese nombre. Si quieres dársela a otro "
                "cliente, usa el botón Asignar sobre la rutina existente."
            )

        cliente = None
        if data.id_usuario is not None:
            cliente = RutinaService._get_cliente(db, data.id_usuario)

        rutina = Rutinas(nombre=data.nombre, objetivo=data.objetivo)

        try:
            db.add(rutina)
            db.flush()  # obtiene cod_rutina antes de crear la asignación

            if cliente is not None:
                db.add(
                    RutinaAsignada(
                        cod_rutina=rutina.cod_rutina,
                        id_cliente=cliente.id_usuario,
                    )
                )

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
        # Se borran la rutina, sus vínculos (detalle_rutina) y sus asignaciones
        # (ON DELETE CASCADE en rutinas_asignadas). Los ejercicios del catálogo no se tocan.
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

    # --- Asignaciones rutina <-> cliente --------------------------------------
    @staticmethod
    def list_asignaciones(db: Session) -> list[RutinaAsignada]:
        return list(
            db.scalars(
                select(RutinaAsignada).order_by(RutinaAsignada.cod_asignacion)
            ).all()
        )

    @staticmethod
    def _buscar_asignacion(
        db: Session, cod_rutina: int, id_cliente: int
    ) -> RutinaAsignada | None:
        return db.scalar(
            select(RutinaAsignada).where(
                RutinaAsignada.cod_rutina == cod_rutina,
                RutinaAsignada.id_cliente == id_cliente,
            )
        )

    @staticmethod
    def esta_asignada(db: Session, cod_rutina: int, id_cliente: int) -> bool:
        return (
            RutinaService._buscar_asignacion(db, cod_rutina, id_cliente)
            is not None
        )

    @staticmethod
    def asignar(
        db: Session, cod_rutina: int, id_cliente: int
    ) -> RutinaAsignada:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        cliente = RutinaService._get_cliente(db, id_cliente)

        if RutinaService._buscar_asignacion(
            db, rutina.cod_rutina, cliente.id_usuario
        ):
            raise RutinaAlreadyAssignedError(
                "La rutina ya está asignada a este cliente."
            )

        asignacion = RutinaAsignada(
            cod_rutina=rutina.cod_rutina, id_cliente=cliente.id_usuario
        )
        try:
            db.add(asignacion)
            db.commit()
        except IntegrityError:  # doble clic / petición concurrente
            db.rollback()
            raise RutinaAlreadyAssignedError(
                "La rutina ya está asignada a este cliente."
            )

        db.refresh(asignacion)
        return asignacion

    @staticmethod
    def desasignar(db: Session, cod_rutina: int, id_cliente: int) -> None:
        rutina = RutinaService.get_rutina(db, cod_rutina)
        asignacion = RutinaService._buscar_asignacion(
            db, rutina.cod_rutina, id_cliente
        )
        if asignacion is None:
            raise AsignacionNotFoundError(
                "El cliente no tiene esta rutina asignada."
            )

        try:
            db.delete(asignacion)
            db.commit()
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def assign_to_client(
        db: Session, cod_rutina: int, id_usuario: int
    ) -> Rutinas:
        """Compatibilidad con POST /rutinas/{cod}/asignar: agrega al cliente
        (ya no reemplaza al anterior). Si ya la tenía, no hace nada."""
        rutina = RutinaService.get_rutina(db, cod_rutina)
        try:
            RutinaService.asignar(db, cod_rutina, id_usuario)
        except RutinaAlreadyAssignedError:
            pass
        return rutina
