from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.clases import Clase
from app.services.membership_assignament_service import (
    MembershipAssignmentService,
    hoy_colombia,
)

# ---------------------------------------------------------------------------
# Datos fijos del gimnasio (no hay tabla de configuración).
# Si más adelante se crea una, solo hay que reemplazar estas constantes.
# ---------------------------------------------------------------------------
NOMBRE = "Prime"
DESCRIPCION = (
    "Prime es un gimnasio en Bogotá con clases dirigidas, entrenadores "
    "especializados y planes de membresía flexibles para todos los niveles."
)
DIRECCION = "Dg. 41 Sur, Bogotá"
TELEFONO = "+57 310 555 0142"  # ficticio
CORREO = "prime.notificaciones@gmail.com"
REDES_SOCIALES = ["@prime.gym.co", "/PrimeGymCo"]  # ficticias

APERTURA = "6:00 AM"
CIERRE = "10:00 PM"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

# Capacidad máxima simultánea usada para calcular el aforo. Ajústala al local real.
AFORO_MAXIMO = 100

REGLAMENTO = [
    ("Membresía vigente", "Para ingresar debes tener una membresía activa. Si está vencida, acércate a recepción para renovarla."),
    ("Uso de toalla", "Es obligatorio usar toalla en las máquinas y en los bancos para mantenerlos limpios para el siguiente usuario."),
    ("Ropa y calzado deportivo", "Se debe entrenar con ropa deportiva y tenis cerrados. No se permite entrenar descalzo ni con sandalias."),
    ("Cuidado de los equipos", "Devuelve las mancuernas, discos y barras a su lugar al terminar. No dejes caer las pesas de forma brusca."),
    ("Respeto y convivencia", "Mantén un trato respetuoso con el personal y los demás usuarios. No se toleran conductas agresivas ni acoso."),
    ("Clases grupales", "Llega a tiempo a las clases. Pasados 10 minutos del inicio, el entrenador puede no permitir el ingreso."),
    ("Objetos personales", "Usa los casilleros para guardar tus cosas. El gimnasio no se hace responsable por objetos olvidados o perdidos."),
    ("Alimentos y bebidas", "Solo se permite agua o bebidas hidratantes en la zona de entrenamiento. No se permite consumir alimentos."),
]


class GimnasioService:

    @staticmethod
    def miembros_activos(db: Session, today: date) -> int:
        """Usuarios con membresía vigente hoy.

        Usa la misma lógica que /asignaciones-membresia/actuales, así el
        aforo coincide con lo que se ve en la lista de membresías.
        """
        actuales = MembershipAssignmentService.list_current_by_user(db, today)
        return sum(1 for fila in actuales if fila["situacion"] == "vigente")

    @staticmethod
    def get_info(db: Session, today: date | None = None) -> dict:
        today = today or hoy_colombia()

        miembros = GimnasioService.miembros_activos(db, today)
        porcentaje = min(100, round(miembros * 100 / AFORO_MAXIMO))

        # Instalaciones = salones donde hay clases activas (módulo de clases).
        filas = db.execute(
            select(Clase.salon, func.count(Clase.cod_clase))
            .where(Clase.estado == "Activa")
            .group_by(Clase.salon)
            .order_by(Clase.salon)
        ).all()
        instalaciones = [{"nombre": s, "clases_activas": n} for s, n in filas]
        clases_semanales = sum(n for _, n in filas)

        return {
            "nombre": NOMBRE,
            "descripcion": DESCRIPCION,
            "direccion": DIRECCION,
            "telefono": TELEFONO,
            "correo": CORREO,
            "redes_sociales": REDES_SOCIALES,
            "horario_general": f"{APERTURA} - {CIERRE}",
            "horario": [
                {"dia": d, "apertura": APERTURA, "cierre": CIERRE} for d in DIAS
            ],
            "reglamento": [
                {"titulo": t, "descripcion": d} for t, d in REGLAMENTO
            ],
            "instalaciones": instalaciones,
            "clases_semanales": clases_semanales,
            "aforo": {
                "miembros_activos": miembros,
                "capacidad_maxima": AFORO_MAXIMO,
                "porcentaje": porcentaje,
            },
        }
