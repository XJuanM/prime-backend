from sqlalchemy import delete, exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.clases import Clase
from app.models.inscripcion_clase import InscripcionClase


class InscripcionError(Exception):
    pass


class ClaseNoEncontradaError(InscripcionError):
    pass


class ClaseInactivaError(InscripcionError):
    pass


class YaInscritoError(InscripcionError):
    pass


class NoInscritoError(InscripcionError):
    pass


class InscripcionService:
    @staticmethod
    def listar_clases_activas(db: Session, id_usuario: int):
        """Devuelve filas (Clase, inscrito) solo de clases 'Activa'."""
        inscrito = (
            exists()
            .where(
                InscripcionClase.cod_clase == Clase.cod_clase,
                InscripcionClase.id_usuario == id_usuario,
            )
            .label("inscrito")
        )
        stmt = (
            select(Clase, inscrito)
            .where(Clase.estado == "Activa")
            .order_by(Clase.nombre)
        )
        return db.execute(stmt).all()

    @staticmethod
    def inscribir(db: Session, id_usuario: int, cod_clase: int) -> None:
        clase = db.get(Clase, cod_clase)
        if clase is None:
            raise ClaseNoEncontradaError("La clase no existe.")
        if clase.estado != "Activa":
            raise ClaseInactivaError("La clase no está disponible para inscripción.")

        ya = db.scalar(
            select(InscripcionClase.id_inscripcion).where(
                InscripcionClase.id_usuario == id_usuario,
                InscripcionClase.cod_clase == cod_clase,
            )
        )
        if ya is not None:
            raise YaInscritoError("Ya estás inscrito en esta clase.")

        db.add(InscripcionClase(id_usuario=id_usuario, cod_clase=cod_clase))
        try:
            db.commit()
        except IntegrityError:
            # Doble clic / petición simultánea: la restricción única lo detuvo.
            db.rollback()
            raise YaInscritoError("Ya estás inscrito en esta clase.")

    @staticmethod
    def cancelar(db: Session, id_usuario: int, cod_clase: int) -> None:
        result = db.execute(
            delete(InscripcionClase).where(
                InscripcionClase.id_usuario == id_usuario,
                InscripcionClase.cod_clase == cod_clase,
            )
        )
        if result.rowcount == 0:
            db.rollback()
            raise NoInscritoError("No estás inscrito en esta clase.")
        db.commit()