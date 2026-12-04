# app/services/renewal_service.py
"""Solicitudes de renovación de membresía.

Regla de fechas al aprobar (nunca se crea una membresía "futura"):
  - Si la membresía ya venció: la nueva va de hoy a hoy + duración del plan.
  - Si aún está vigente: la anterior pasa a REEMPLAZADA y la nueva empieza hoy
    con fin = hoy + días que le quedaban + duración del plan.
    El cliente no pierde ningún día pagado.
"""
from datetime import date, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.asignacion_membresias import (
    MembershipAssignment,
    MembershipAssignmentStatus,
)
from app.models.membresias import Membresias
from app.models.renewal_request import RenewalRequest, RenewalStatus
from app.models.usuarios import User
from app.services.membership_assignament_service import (
    MembershipAssignmentService,
    hoy_colombia,
)
from app.services.role_helpers import is_client

# Desde cuántos días antes del vencimiento se puede pedir la renovación.
DIAS_ANTICIPO_RENOVACION = 7


class RenewalError(Exception):
    pass


class RenewalNotFoundError(RenewalError):
    pass


class RenewalNotAllowedError(RenewalError):
    pass


class RenewalAlreadyResolvedError(RenewalError):
    pass


class PlanUnavailableError(RenewalError):
    pass


class RenewalService:

    # ------------------------------------------------ Consultas
    @staticmethod
    def pending_for_user(db: Session, user_id: int) -> RenewalRequest | None:
        return db.scalars(
            select(RenewalRequest)
            .where(
                RenewalRequest.user_id == user_id,
                RenewalRequest.status == RenewalStatus.PENDIENTE,
            )
            .limit(1)
        ).first()

    @staticmethod
    def latest_for_client_view(db: Session, user_id: int) -> RenewalRequest | None:
        """La solicitud que el cliente debe ver: la pendiente, o la última si fue rechazada."""
        latest = db.scalars(
            select(RenewalRequest)
            .where(RenewalRequest.user_id == user_id)
            .order_by(RenewalRequest.id.desc())
            .limit(1)
        ).first()
        if latest is None:
            return None
        if latest.status in (RenewalStatus.PENDIENTE, RenewalStatus.RECHAZADA):
            return latest
        return None

    @staticmethod
    def blocked_reason(
        db: Session, user_id: int, today: date | None = None
    ) -> str | None:
        """Motivo por el que el cliente NO puede pedir la renovación, o None si puede."""
        today = today or hoy_colombia()
        current = MembershipAssignmentService.current_for_user(db, user_id, today)
        if current is None:
            return "Aún no tienes una membresía. Consulta en recepción para adquirir un plan."

        if RenewalService.pending_for_user(db, user_id) is not None:
            return "Ya tienes una solicitud de renovación pendiente."

        status = current.status
        if status == MembershipAssignmentStatus.CONGELADA:
            return "Descongela tu membresía antes de renovarla."
        if status in (
            MembershipAssignmentStatus.CANCELADA,
            MembershipAssignmentStatus.SUSPENDIDA,
        ):
            return "Tu membresía no está disponible para renovar. Consulta en recepción."
        if current.start_date > today:
            return "Ya tienes una membresía programada."

        # Vencida: siempre se puede renovar.
        if status == MembershipAssignmentStatus.VENCIDA or current.end_date < today:
            return None

        dias = (current.end_date - today).days
        if dias > DIAS_ANTICIPO_RENOVACION:
            return (
                f"Podrás renovar cuando falten {DIAS_ANTICIPO_RENOVACION} días "
                "o menos para el vencimiento."
            )
        return None

    # ------------------------------------------------ Cliente
    @staticmethod
    def create_request(
        db: Session, user: User, membership_id: int, today: date | None = None
    ) -> RenewalRequest:
        today = today or hoy_colombia()

        if not is_client(user):
            raise RenewalNotAllowedError("Solo los clientes pueden solicitar renovaciones.")

        plan = db.get(Membresias, membership_id)
        if plan is None or not plan.is_active:
            raise PlanUnavailableError("El plan no existe o está inactivo.")

        # Primero se valida (esto pone al día los estados y hace commit)...
        reason = RenewalService.blocked_reason(db, user.id_usuario, today)
        if reason:
            raise RenewalNotAllowedError(reason)

        try:
            # ...y luego se bloquea la fila del cliente para que dos solicitudes
            # simultáneas no creen dos PENDIENTE.
            db.execute(
                select(User.id_usuario)
                .where(User.id_usuario == user.id_usuario)
                .with_for_update()
            )
            if RenewalService.pending_for_user(db, user.id_usuario) is not None:
                raise RenewalNotAllowedError(
                    "Ya tienes una solicitud de renovación pendiente."
                )

            request = RenewalRequest(
                user_id=user.id_usuario,
                membership_id=plan.id,
                plan_name=plan.name,
                plan_price=plan.price,
                plan_duration_days=plan.duration_days,
                status=RenewalStatus.PENDIENTE,
            )
            db.add(request)
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(request)
        return request

    @staticmethod
    def cancel(db: Session, user: User, today: date | None = None) -> None:
        """El cliente cancela su solicitud pendiente."""
        result = db.execute(
            update(RenewalRequest)
            .where(
                RenewalRequest.user_id == user.id_usuario,
                RenewalRequest.status == RenewalStatus.PENDIENTE,
            )
            .values(status=RenewalStatus.CANCELADA, resolved_at=func.current_timestamp())
        )
        if (result.rowcount or 0) == 0:
            db.rollback()
            raise RenewalNotFoundError("No tienes una solicitud pendiente.")
        db.commit()

    # ------------------------------------------------ Personal
    @staticmethod
    def list_requests(
        db: Session,
        *,
        status: RenewalStatus | None,
        page: int,
        page_size: int,
    ) -> tuple[list[tuple[RenewalRequest, User]], int]:
        filters = []
        if status is not None:
            filters.append(RenewalRequest.status == status)

        total = db.scalar(select(func.count(RenewalRequest.id)).where(*filters)) or 0
        rows = db.execute(
            select(RenewalRequest, User)
            .join(User, User.id_usuario == RenewalRequest.user_id)
            .where(*filters)
            .order_by(RenewalRequest.created_at.desc(), RenewalRequest.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return [(r, u) for r, u in rows], total

    @staticmethod
    def approve(
        db: Session,
        request_id: int,
        staff: User,
        *,
        payment_method: str,
        payment_reference: str | None = None,
        amount_paid=None,
        today: date | None = None,
    ) -> RenewalRequest:
        today = today or hoy_colombia()

        # Pone al día vencimientos y congelamientos antes de decidir (hace commit).
        MembershipAssignmentService.sync_statuses(db, today)

        request = db.get(RenewalRequest, request_id)
        if request is None:
            raise RenewalNotFoundError("Solicitud no encontrada.")
        if request.status != RenewalStatus.PENDIENTE:
            raise RenewalAlreadyResolvedError("La solicitud ya fue resuelta.")

        try:
            # Reclama la solicitud: si dos personas aprueban a la vez, solo una
            # logra cambiarla de PENDIENTE (la otra ve 0 filas afectadas).
            claimed = db.execute(
                update(RenewalRequest)
                .where(
                    RenewalRequest.id == request_id,
                    RenewalRequest.status == RenewalStatus.PENDIENTE,
                )
                .values(
                    status=RenewalStatus.APROBADA,
                    resolved_by=staff.id_usuario,
                    resolved_at=func.current_timestamp(),
                    payment_method=payment_method,
                    payment_reference=payment_reference,
                    amount_paid=(
                        amount_paid if amount_paid is not None else request.plan_price
                    ),
                )
            )
            if (claimed.rowcount or 0) != 1:
                raise RenewalAlreadyResolvedError("La solicitud ya fue resuelta.")

            user_id = request.user_id

            congelada = db.scalar(
                select(MembershipAssignment.id)
                .where(
                    MembershipAssignment.user_id == user_id,
                    MembershipAssignment.status == MembershipAssignmentStatus.CONGELADA,
                )
                .limit(1)
            )
            if congelada is not None:
                raise RenewalNotAllowedError(
                    "El cliente tiene la membresía congelada. Debe descongelarla antes."
                )

            programada = db.scalar(
                select(MembershipAssignment.id)
                .where(
                    MembershipAssignment.user_id == user_id,
                    MembershipAssignment.status == MembershipAssignmentStatus.ACTIVA,
                    MembershipAssignment.start_date > today,
                )
                .limit(1)
            )
            if programada is not None:
                raise RenewalNotAllowedError(
                    "El cliente ya tiene una membresía programada."
                )

            vigente = db.scalars(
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

            dias_restantes = (vigente.end_date - today).days if vigente else 0
            nuevo_fin = today + timedelta(
                days=dias_restantes + request.plan_duration_days
            )

            if vigente is not None:
                vigente.status = MembershipAssignmentStatus.REEMPLAZADA

            nueva = MembershipAssignment(
                user_id=user_id,
                membership_id=request.membership_id,
                start_date=today,
                end_date=nuevo_fin,
                status=MembershipAssignmentStatus.ACTIVA,
                price_paid=(
                    amount_paid if amount_paid is not None else request.plan_price
                ),
                notes=f"Renovación #{request.id} ({payment_method})",
            )
            db.add(nueva)
            db.flush()

            db.refresh(request)
            request.assignment_id = nueva.id
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(request)
        return request

    @staticmethod
    def reject(
        db: Session, request_id: int, staff: User, reason: str
    ) -> RenewalRequest:
        request = db.get(RenewalRequest, request_id)
        if request is None:
            raise RenewalNotFoundError("Solicitud no encontrada.")

        try:
            claimed = db.execute(
                update(RenewalRequest)
                .where(
                    RenewalRequest.id == request_id,
                    RenewalRequest.status == RenewalStatus.PENDIENTE,
                )
                .values(
                    status=RenewalStatus.RECHAZADA,
                    resolved_by=staff.id_usuario,
                    resolved_at=func.current_timestamp(),
                    rejection_reason=reason.strip(),
                )
            )
            if (claimed.rowcount or 0) != 1:
                raise RenewalAlreadyResolvedError("La solicitud ya fue resuelta.")
            db.commit()
        except Exception:
            db.rollback()
            raise

        db.refresh(request)
        return request
