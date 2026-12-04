# app/services/role_helpers.py
"""Comprobaciones de rol basadas en el enum Roles."""
from app.domain.enums.user_role import Roles

ADMIN_ROLES = {Roles.SUPER_ADMIN, Roles.ADMINISTRADOR}
STAFF_ROLES = ADMIN_ROLES | {Roles.ENTRENADOR}


def get_role(user) -> Roles | None:
    """Devuelve el rol del usuario como Roles, o None si no es reconocible.

    Acepta el enum, su valor ('Cliente') o su nombre ('CLIENTE'),
    según como lo entregue la columna.
    """
    role = getattr(user, "role", None)
    if isinstance(role, Roles):
        return role
    try:
        return Roles(role)
    except (ValueError, TypeError):
        return Roles.__members__.get(str(role))


def is_super_admin(user) -> bool:
    return get_role(user) == Roles.SUPER_ADMIN or getattr(user, "super_admin_slot", None) == 1


def is_admin(user) -> bool:
    """Administrador o super administrador."""
    return is_super_admin(user) or get_role(user) in ADMIN_ROLES


def is_staff(user) -> bool:
    """Administrador, super administrador o entrenador."""
    return is_super_admin(user) or get_role(user) in STAFF_ROLES


def is_client(user) -> bool:
    """Cliente (un super administrador nunca cuenta como cliente)."""
    return not is_super_admin(user) and get_role(user) == Roles.CLIENTE
