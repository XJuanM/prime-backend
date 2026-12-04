from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.asignacion_membresias import (
    MembershipAssignment,
    MembershipAssignmentStatus,
)
from app.models.membresias import Membresias, Membresias_periodo
from app.models.usuarios import User
from app.schemas.membership_assignament import MembershipAssignmentCreate
from app.services.role_helpers import is_client


def hoy_colombia() -> date:
    """Fecha actual en Colombia (UTC-5, sin horario de verano)."""
    return datetime.now(timezone(timedelta(hours=-5))).date()


# Reglas de congelamiento
DIAS_CONGELAMIENTO = 30  # máximo de días que dura un congelamiento
PERIODOS_CONGELABLES = {
    Membresias_periodo.TRIMESTRAL,
    Membresias_periodo.SEMESTRAL,
    Membresias_periodo.ANUAL,
}


class AssignmentError(Exception):
    pass


class UserNotFoundError(AssignmentError):
    pass


class UserNotClientError(AssignmentError):
    """Las membresías solo se asignan a clientes (no a administradores ni entrenadores)."""


class MembershipUnavailableError(AssignmentError):
    pass


class ActiveAssignmentExistsError(AssignmentError):
    pass


class FreezeNotAllowedError(AssignmentError):
    pass


class NotFrozenError(AssignmentError):
    pass


class MembershipAssignmentService:

    @staticmethod
    def expire_overdue(db: Session, today: date | None = None) -> int:
        """Marca como VENCIDA toda asignación ACTIVA cuyo end_date ya pasó.

        Devuelve cuántas se actualizaron.
        """
        today = today or hoy_colombia()
        try:
            result = db.execute(
                update(MembershipAssignment)
                .where(
                    MembershipAssignment.status == MembershipAssignmentStatus.ACTIVA,
                    MembershipAssignment.end_date < today,
                )
                .values(status=MembershipAssignmentStatus.VENCIDA)
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        return result.rowcount or 0

    # ------------------------------------------------ Congelamiento
    @staticmethod
    def release_expired_freezes(db: Session, today: date | None = None) -> int:
        """Reactiva los congelamientos que ya cumplieron DIAS_CONGELAMIENTO."""
        today = today or hoy_colombia()
        limite = today - timedelta(days=DIAS_CONGELAMIENTO)
        rows = db.scalars(
            select(MembershipAssignment).where(
                MembershipAssignment.status == MembershipAssignmentStatus.CONGELADA,
                MembershipAssignment.frozen_at.is_not(None),
                MembershipAssignment.frozen_at <= limite,
            )
        ).all()
        if not rows:
            return 0
        try:
            for a in rows:
                a.end_date = a.end_date + timedelta(days=DIAS_CONGELAMIENTO)
                a.status = MembershipAssignmentStatus.ACTIVA
            db.commit()
        except Exception:
            db.rollback()
            raise
        return len(rows)

    @staticmethod
    def sync_statuses(db: Session, today: date | None = None) -> None:
        """Pone al día los estados que dependen de la fecha."""
        today = today or hoy_colombia()
        MembershipAssignmentService.release_expired_freezes(db, today)
        MembershipAssignmentService.expire_overdue(db, today)

    @staticmethod
    def freeze_blocked_reason(
        db: Session, assignment: MembershipAssignment, today: date
    ) -> str | None:
        """Motivo por el que NO se puede congelar, o None si sí se puede."""
        vigente = (
            assignment.status == MembershipAssignmentStatus.ACTIVA
            and assignment.start_date <= today <= assignment.end_date
        )
        if not vigente:
            return "Solo puedes congelar una membresía vigente."

        membership = db.get(Membresias, assignment.membership_id)
        if membership is None or membership.period not in PERIODOS_CONGELABLES:
            return (
                "Solo se pueden congelar membresías trimestrales "
                "o de mayor duración."
            )

        # frozen_at se conserva después de descongelar: sirve de registro de que ya se usó.
        if assignment.frozen_at is not None:
            return "Ya usaste el congelamiento de esta membresía."

        programada = db.scalar(
            select(MembershipAssignment.id)
            .where(
                MembershipAssignment.user_id == assignment.user_id,
                MembershipAssignment.status == MembershipAssignmentStatus.ACTIVA,
                MembershipAssignment.start_date > today,
            )
            .limit(1)
        )
        if programada is not None:
            return "No puedes congelar mientras tengas una membresía programada."

        return None

    @staticmethod
    def current_for_user(
        db: Session, user_id: int, today: date | None = None
    ) -> MembershipAssignment | None:
        """La asignación más relevante del usuario (vigente > próxima > congelada...)."""
        today = today or hoy_colombia()
        MembershipAssignmentService.sync_statuses(db, today)
        rows = db.scalars(
            select(MembershipAssignment).where(
                MembershipAssignment.user_id == user_id
            )
        ).all()
        if not rows:
            return None
        return min(
            rows,
            key=lambda a: (
                MembershipAssignmentService._RANGO_SITUACION[
                    MembershipAssignmentService._situacion(a, today)
                ],
                -a.start_date.toordinal(),
                -a.id,
            ),
        )

    @staticmethod
    def freeze(
        db: Session, user_id: int, today: date | None = None
    ) -> MembershipAssignment:
        """Congela la membresía vigente del usuario (máx. DIAS_CONGELAMIENTO días)."""
        today = today or hoy_colombia()
        MembershipAssignmentService.sync_statuses(db, today)

        assignment = db.scalars(
            select(MembershipAssignment)
            .where(
                MembershipAssignment.user_id == user_id,
                MembershipAssignment.status == MembershipAssignmentStatus.ACTIVA,
                MembershipAssignment.start_date <= today,
                MembershipAssignment.end_date >= today,
            )
            .order_by(MembershipAssignment.end_date.desc())
            .limit(1)
        ).first()
        if assignment is None:
            raise FreezeNotAllowedError(
                "No tienes una membresía vigente para congelar."
            )

        reason = MembershipAssignmentService.freeze_blocked_reason(
            db, assignment, today
        )
        if reason:
            raise FreezeNotAllowedError(reason)

        assignment.status = MembershipAssignmentStatus.CONGELADA
        assignment.frozen_at = today
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(assignment)
        return assignment

    @staticmethod
    def unfreeze(
        db: Session, user_id: int, today: date | None = None
    ) -> MembershipAssignment:
        """Descongela y corre el vencimiento por los días realmente congelados."""
        today = today or hoy_colombia()

        assignment = db.scalars(
            select(MembershipAssignment)
            .where(
                MembershipAssignment.user_id == user_id,
                MembershipAssignment.status == MembershipAssignmentStatus.CONGELADA,
            )
            .order_by(MembershipAssignment.id.desc())
            .limit(1)
        ).first()
        if assignment is None:
            raise NotFrozenError("Tu membresía no está congelada.")

        dias = (
            min(DIAS_CONGELAMIENTO, max(0, (today - assignment.frozen_at).days))
            if assignment.frozen_at
            else 0
        )
        assignment.end_date = assignment.end_date + timedelta(days=dias)
        assignment.status = MembershipAssignmentStatus.ACTIVA
        # frozen_at se conserva: queda como registro de que ya se usó el congelamiento.
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(assignment)
        return assignment

    @staticmethod
    def assign_membership(
        db: Session, data: MembershipAssignmentCreate
    ) -> MembershipAssignment:
        user = db.get(User, data.user_id)
        if user is None:
            raise UserNotFoundError("Cliente no encontrado.")
        # Ni el administrador ni el entrenador pueden recibir una membresía,
        # y ninguno de los dos puede asignársela al otro.
        if not is_client(user):
            raise UserNotClientError(
                "Las membresías solo se pueden asignar a clientes."
            )

        membership = db.get(Membresias, data.membership_id)
        if membership is None or not membership.is_active:
            raise MembershipUnavailableError(
                "La membresía no existe o está inactiva."
            )

        # Primero se ponen al día los estados (vencidas / congelamientos cumplidos).
        MembershipAssignmentService.sync_statuses(db)

        congelada = db.scalar(
            select(MembershipAssignment.id)
            .where(
                MembershipAssignment.user_id == user.id_usuario,
                MembershipAssignment.status == MembershipAssignmentStatus.CONGELADA,
            )
            .limit(1)
        )
        if congelada is not None:
            raise ActiveAssignmentExistsError(
                "El cliente tiene una membresía congelada. "
                "Debe descongelarla antes de asignar otra."
            )

        start = data.start_date or hoy_colombia()
        # Si dura 30 días y empieza el día 1, termina el día 31.
        end = start + timedelta(days=membership.duration_days)

        # Evita solapar con una asignación activa vigente.
        overlapping = db.scalar(
            select(MembershipAssignment.id)
            .where(
                MembershipAssignment.user_id == user.id_usuario,
                MembershipAssignment.status == MembershipAssignmentStatus.ACTIVA,
                MembershipAssignment.end_date >= start,
                MembershipAssignment.start_date <= end,
            )
            .limit(1)
        )
        if overlapping is not None:
            raise ActiveAssignmentExistsError(
                "El cliente ya tiene una membresía activa en ese periodo."
            )

        assignment = MembershipAssignment(
            user_id=user.id_usuario,
            membership_id=membership.id,
            start_date=start,
            end_date=end,
            status=MembershipAssignmentStatus.ACTIVA,
            price_paid=(
                data.price_paid
                if data.price_paid is not None
                else membership.price
            ),
            notes=data.notes,
        )

        try:
            db.add(assignment)
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(assignment)
        return assignment

    # ------------------------------------------------ Membresía actual por usuario
    # Orden de relevancia: si hay una vigente se muestra esa; si no, la próxima, etc.
    _RANGO_SITUACION = {
        "vigente": 0,
        "proxima": 1,
        "congelada": 2,
        "suspendida": 3,
        "vencida": 4,
        "cancelada": 5,
    }

    @staticmethod
    def _situacion(assignment, today: date) -> str:
        if assignment.status == MembershipAssignmentStatus.CANCELADA:
            return "cancelada"
        if assignment.status == MembershipAssignmentStatus.SUSPENDIDA:
            return "suspendida"
        if assignment.status == MembershipAssignmentStatus.CONGELADA:
            return "congelada"
        if (
            assignment.status == MembershipAssignmentStatus.VENCIDA
            or assignment.end_date < today
        ):
            return "vencida"
        if assignment.start_date > today:
            return "proxima"
        return "vigente"

    @staticmethod
    def pick_current_by_user(rows, today: date) -> list[dict]:
        """rows: iterable de (asignación, membresía). Devuelve una fila por usuario."""
        best: dict[int, tuple] = {}
        for assignment, membership in rows:
            situacion = MembershipAssignmentService._situacion(assignment, today)
            # Menor rango = más relevante; a igual rango, la de inicio más reciente.
            clave = (
                MembershipAssignmentService._RANGO_SITUACION[situacion],
                -assignment.start_date.toordinal(),
                -assignment.id,
            )
            actual = best.get(assignment.user_id)
            if actual is None or clave < actual[0]:
                best[assignment.user_id] = (clave, assignment, membership, situacion)

        resultado = []
        for _, assignment, membership, situacion in best.values():
            resultado.append(
                {
                    "user_id": assignment.user_id,
                    "assignment_id": assignment.id,
                    "membership_id": membership.id,
                    "membership_name": membership.name,
                    "period": membership.period,
                    "start_date": assignment.start_date,
                    "end_date": assignment.end_date,
                    "status": assignment.status,
                    "situacion": situacion,
                    "days_left": (
                        (assignment.end_date - today).days
                        if situacion == "vigente"
                        else None
                    ),
                }
            )
        return resultado

    @staticmethod
    def list_current_by_user(db: Session, today: date | None = None) -> list[dict]:
        today = today or hoy_colombia()
        MembershipAssignmentService.sync_statuses(db, today)
        rows = db.execute(
            select(MembershipAssignment, Membresias).join(
                Membresias, Membresias.id == MembershipAssignment.membership_id
            )
        ).all()
        return MembershipAssignmentService.pick_current_by_user(rows, today)
