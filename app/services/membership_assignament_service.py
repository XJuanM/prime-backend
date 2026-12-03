from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asignacion_membresias import (
    MembershipAssignment,
    MembershipAssignmentStatus,
)
from app.models.membresias import Membresias
from app.models.usuarios import User
from app.schemas.membership_assignament import MembershipAssignmentCreate


class AssignmentError(Exception):
    pass


class UserNotFoundError(AssignmentError):
    pass


class MembershipUnavailableError(AssignmentError):
    pass


class ActiveAssignmentExistsError(AssignmentError):
    pass


class MembershipAssignmentService:

    @staticmethod
    def assign_membership(
        db: Session, data: MembershipAssignmentCreate
    ) -> MembershipAssignment:
        user = db.get(User, data.user_id)
        if user is None:
            raise UserNotFoundError("Cliente no encontrado.")

        membership = db.get(Membresias, data.membership_id)
        if membership is None or not membership.is_active:
            raise MembershipUnavailableError(
                "La membresía no existe o está inactiva."
            )

        start = data.start_date or date.today()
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
        "suspendida": 2,
        "vencida": 3,
        "cancelada": 4,
    }

    @staticmethod
    def _situacion(assignment, today: date) -> str:
        if assignment.status == MembershipAssignmentStatus.CANCELADA:
            return "cancelada"
        if assignment.status == MembershipAssignmentStatus.SUSPENDIDA:
            return "suspendida"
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
        today = today or date.today()
        rows = db.execute(
            select(MembershipAssignment, Membresias).join(
                Membresias, Membresias.id == MembershipAssignment.membership_id
            )
        ).all()
        return MembershipAssignmentService.pick_current_by_user(rows, today)
