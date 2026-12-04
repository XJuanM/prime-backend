"""Importacion de modelos

Revision ID: 41bc2c042baa
Revises: 655b80ae3319
Create Date: 2026-12-04 02:00:45.483101

"""
from datetime import date, timedelta
from decimal import Decimal
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '41bc2c042baa'
down_revision: Union[str, Sequence[str], None] = '655b80ae3319'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Hash bcrypt válido de ejemplo (corresponde a "Prime1234*")
DEFAULT_PASSWORD_HASH = (
    "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewKyNiAYMyzJ/I1W"
)

# 20 usuarios (1 Administrador, 3 Entrenadores, 16 Clientes)
USERS = [
    {"tipo_rol": "Administrador", "nombre": "Carlos", "apellido": "Mendoza", "telefono": "3000000001", "direccion": "Calle 50 # 10-20", "correo": "carlos.mendoza@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Entrenador", "nombre": "Julian", "apellido": "Acosta", "telefono": "3001112201", "direccion": "Calle 10 # 20-30", "correo": "julian.acosta@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Entrenador", "nombre": "Valentina", "apellido": "Rojas", "telefono": "3001112202", "direccion": "Carrera 7 # 45-18", "correo": "valentina.rojas@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Entrenador", "nombre": "Sebastian", "apellido": "Castro", "telefono": "3001112203", "direccion": "Calle 26 # 15-08", "correo": "sebastian.castro@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Laura", "apellido": "Gomez", "telefono": "3012223301", "direccion": "Carrera 15 # 40-12", "correo": "laura.gomez@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Andres", "apellido": "Martinez", "telefono": "3012223302", "direccion": "Avenida 68 # 12-45", "correo": "andres.martinez@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Sofia", "apellido": "Ramirez", "telefono": "3012223303", "direccion": "Calle 80 # 50-10", "correo": "sofia.ramirez@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Mateo", "apellido": "Torres", "telefono": "3012223304", "direccion": "Calle 116 # 18-24", "correo": "mateo.torres@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Camila", "apellido": "Herrera", "telefono": "3012223305", "direccion": "Diagonal 22 # 30-15", "correo": "camila.herrera@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Daniel", "apellido": "Vargas", "telefono": "3012223306", "direccion": "Carrera 30 # 63-40", "correo": "daniel.vargas@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Natalia", "apellido": "Morales", "telefono": "3012223307", "direccion": "Calle 72 # 11-25", "correo": "natalia.morales@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Felipe", "apellido": "Ortiz", "telefono": "3012223308", "direccion": "Carrera 19 # 85-14", "correo": "felipe.ortiz@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Isabella", "apellido": "Silva", "telefono": "3012223309", "direccion": "Calle 127 # 16-50", "correo": "isabella.silva@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Tomas", "apellido": "Reyes", "telefono": "3012223310", "direccion": "Carrera 50 # 92-19", "correo": "tomas.reyes@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Mariana", "apellido": "Cruz", "telefono": "3012223311", "direccion": "Calle 13 # 42-09", "correo": "mariana.cruz@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Samuel", "apellido": "Paredes", "telefono": "3012223312", "direccion": "Avenida 19 # 104-31", "correo": "samuel.paredes@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Valeria", "apellido": "Guzman", "telefono": "3012223313", "direccion": "Carrera 11 # 93-44", "correo": "valeria.guzman@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Lucas", "apellido": "Navarro", "telefono": "3012223314", "direccion": "Calle 45 # 28-17", "correo": "lucas.navarro@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Gabriela", "apellido": "Rios", "telefono": "3012223315", "direccion": "Carrera 68 # 24-60", "correo": "gabriela.rios@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
    {"tipo_rol": "Cliente", "nombre": "Emiliano", "apellido": "Salazar", "telefono": "3012223316", "direccion": "Calle 140 # 12-05", "correo": "emiliano.salazar@primegym.local", "password_hash": DEFAULT_PASSWORD_HASH, "is_active": True},
]

# 7 ejercicios por cada uno de los 7 grupos musculares (49 en total)
GRUPOS_MUSCULARES = [
    "Pecho",
    "Espalda",
    "Piernas",
    "Hombros",
    "Bíceps",
    "Tríceps",
    "Core",
]

MAPEO_MUSCULOS_PROGRESO = {
    "Pecho": "Pecho",
    "Espalda": "Espalda",
    "Piernas": "Cuádriceps",
    "Hombros": "Hombro",
    "Bíceps": "Bíceps",
    "Tríceps": "Tríceps",
    "Core": "Abdomen",
}

EJERCICIOS_POR_GRUPO: dict[str, list[str]] = {
    "Pecho": [
        "Press banca plano con barra",
        "Press inclinado con mancuernas",
        "Press declinado con barra",
        "Aperturas en banco plano",
        "Cruces en polea alta",
        "Fondos en paralelas para pecho",
        "Flexiones de pecho estándar",
    ],
    "Espalda": [
        "Dominadas pronas estrictas",
        "Remo con barra inclinada",
        "Jalón al pecho en polea",
        "Remo en máquina Hammer",
        "Remo con mancuerna a una mano",
        "Pullover en polea alta",
        "Peso muerto convencional",
    ],
    "Piernas": [
        "Sentadilla libre con barra",
        "Prensa inclinada a 45 grados",
        "Peso muerto rumano",
        "Extensión de cuádriceps en máquina",
        "Curl femoral tumbado",
        "Zancadas caminando con mancuernas",
        "Elevación de talones de pie",
    ],
    "Hombros": [
        "Press militar con barra de pie",
        "Press de hombros con mancuernas",
        "Elevaciones laterales con mancuernas",
        "Elevaciones frontales en polea",
        "Pájaros posteriores en máquina",
        "Remo al mentón con barra Z",
        "Face pull en polea alta",
    ],
    "Bíceps": [
        "Curl de bíceps con barra recta",
        "Curl alterno con mancuernas",
        "Curl martillo con mancuernas",
        "Curl predicador en banco Scott",
        "Curl en polea baja con barra",
        "Curl concentrado sentado",
        "Curl en banco inclinado",
    ],
    "Tríceps": [
        "Extensión de tríceps en polea con cuerda",
        "Press francés con barra Z",
        "Copa de tríceps con mancuerna a dos manos",
        "Extensión de tríceps en polea con barra recta",
        "Fondos entre bancos",
        "Patada de tríceps con mancuerna",
        "Press cerrado en banca",
    ],
    "Core": [
        "Plancha abdominal frontal",
        "Plancha lateral alterna",
        "Crunch abdominal en colchoneta",
        "Elevación de piernas colgado",
        "Rueda abdominal",
        "Ruso twist con disco",
        "Mountain climbers",
    ],
}

EJERCICIOS = [
    {"nombre": nombre, "musculo_enfoque": grupo}
    for grupo, nombres in EJERCICIOS_POR_GRUPO.items()
    for nombre in nombres
]

# 30 alimentos
ALIMENTOS = [
    {"nombre": "Pechuga de pollo (100g)", "proteinas": 31.0, "calorias": 165.0},
    {"nombre": "Arroz blanco cocido (100g)", "proteinas": 2.7, "calorias": 130.0},
    {"nombre": "Arroz integral cocido (100g)", "proteinas": 2.6, "calorias": 112.0},
    {"nombre": "Huevo entero (1 unidad)", "proteinas": 6.3, "calorias": 72.0},
    {"nombre": "Clara de huevo (100g)", "proteinas": 10.9, "calorias": 52.0},
    {"nombre": "Avena en hojuelas (100g)", "proteinas": 13.5, "calorias": 379.0},
    {"nombre": "Atún al agua escurrido (100g)", "proteinas": 25.0, "calorias": 116.0},
    {"nombre": "Salmón fresco (100g)", "proteinas": 20.4, "calorias": 208.0},
    {"nombre": "Carne de res magra (100g)", "proteinas": 26.0, "calorias": 180.0},
    {"nombre": "Pavo molido magro (100g)", "proteinas": 27.0, "calorias": 150.0},
    {"nombre": "Papa cocida (100g)", "proteinas": 1.9, "calorias": 87.0},
    {"nombre": "Batata / papa dulce cocida (100g)", "proteinas": 1.6, "calorias": 90.0},
    {"nombre": "Yogurt griego natural (150g)", "proteinas": 14.0, "calorias": 95.0},
    {"nombre": "Leche descremada (200ml)", "proteinas": 6.8, "calorias": 70.0},
    {"nombre": "Queso cottage bajo en grasa (100g)", "proteinas": 11.0, "calorias": 98.0},
    {"nombre": "Banano maduro (1 unidad)", "proteinas": 1.3, "calorias": 105.0},
    {"nombre": "Manzana roja (1 unidad)", "proteinas": 0.5, "calorias": 95.0},
    {"nombre": "Fresa fresca (150g)", "proteinas": 1.0, "calorias": 48.0},
    {"nombre": "Aguacate hass (50g)", "proteinas": 1.0, "calorias": 80.0},
    {"nombre": "Almendras naturales (30g)", "proteinas": 6.4, "calorias": 173.0},
    {"nombre": "Nueces de nogal (30g)", "proteinas": 4.6, "calorias": 196.0},
    {"nombre": "Mantequilla de maní natural (20g)", "proteinas": 5.0, "calorias": 118.0},
    {"nombre": "Lentejas cocidas (100g)", "proteinas": 9.0, "calorias": 116.0},
    {"nombre": "Garbanzos cocidos (100g)", "proteinas": 8.9, "calorias": 164.0},
    {"nombre": "Frijoles rojos cocidos (100g)", "proteinas": 8.7, "calorias": 127.0},
    {"nombre": "Brócoli cocido al vapor (100g)", "proteinas": 2.8, "calorias": 35.0},
    {"nombre": "Espinaca fresca (100g)", "proteinas": 2.9, "calorias": 23.0},
    {"nombre": "Pan integral (1 rebanada 30g)", "proteinas": 3.6, "calorias": 75.0},
    {"nombre": "Pasta cocida (100g)", "proteinas": 5.2, "calorias": 131.0},
    {"nombre": "Proteína de suero en polvo (30g)", "proteinas": 24.0, "calorias": 120.0},
]

# 4 máquinas/equipos en inventario por cada grupo muscular (28 registros)
MAQUINAS_POR_GRUPO: dict[str, list[tuple[int, str, str, int, int | None]]] = {
    "Pecho": [
        (101, "Banca Plana Olímpica - Pecho", "disponible", 6, None),
        (102, "Banca Inclinada Ajustable - Pecho", "disponible", 5, None),
        (103, "Máquina Peck Deck / Contractora - Pecho", "disponible", 3, None),
        (104, "Estación Fondos Asistidos - Pecho", "en_mantenimiento", 2, 5),
    ],
    "Espalda": [
        (201, "Polea Jalón al Pecho - Espalda", "disponible", 4, None),
        (202, "Remo Sentado en Polea - Espalda", "disponible", 4, None),
        (203, "Máquina Remo Hammer - Espalda", "disponible", 3, None),
        (204, "Jaula Dominadas Múltiple - Espalda", "disponible", 3, None),
    ],
    "Piernas": [
        (301, "Prensa de Piernas 45° - Piernas", "disponible", 4, None),
        (302, "Extensión de Cuádriceps - Piernas", "disponible", 3, None),
        (303, "Curl Femoral Tumbado - Piernas", "disponible", 3, None),
        (304, "Hack Squat - Piernas", "en_mantenimiento", 2, 7),
    ],
    "Hombros": [
        (401, "Press de Hombros en Máquina - Hombros", "disponible", 3, None),
        (402, "Máquina Deltoides Posterior - Hombros", "disponible", 2, None),
        (403, "Rack Mancuernas Hombros - Hombros", "disponible", 6, None),
        (404, "Torre Polea Doble Hombros - Hombros", "disponible", 3, None),
    ],
    "Bíceps": [
        (501, "Banco Scott / Predicador - Bíceps", "disponible", 3, None),
        (502, "Máquina Curl Bíceps - Bíceps", "disponible", 2, None),
        (503, "Barras Z Fijas - Bíceps", "disponible", 8, None),
        (504, "Set Mancuernas Curl - Bíceps", "disponible", 10, None),
    ],
    "Tríceps": [
        (601, "Polea Alta Extensión Tríceps - Tríceps", "disponible", 4, None),
        (602, "Máquina Dip / Tríceps - Tríceps", "disponible", 2, None),
        (603, "Bancos Declinados Tríceps - Tríceps", "disponible", 4, None),
        (604, "Cuerdas y Accesorios Tríceps - Tríceps", "fuera_de_servicio", 1, 10),
    ],
    "Core": [
        (701, "Máquina Abdominal Crunch - Core", "disponible", 3, None),
        (702, "Capitán Silla Elevación Piernas - Core", "disponible", 3, None),
        (703, "Ruedas Abdominales - Core", "disponible", 12, None),
        (704, "Colchonetas y Bosu Core - Core", "disponible", 20, None),
    ],
}

MEMBRESIAS = [
    {"name": "Plan Mensual Prime", "period": "mensual", "duration_days": 30, "description": "Acceso a sala de entrenamiento y clases grupales por 30 días.", "price": Decimal("95000.00"), "is_active": True},
    {"name": "Plan Trimestral Prime", "period": "trimestral", "duration_days": 90, "description": "Acceso completo por 90 días con seguimiento básico.", "price": Decimal("250000.00"), "is_active": True},
    {"name": "Plan Semestral Prime", "period": "semestral", "duration_days": 180, "description": "Acceso ilimitado por 180 días a sedes, pesas y clases.", "price": Decimal("460000.00"), "is_active": True},
    {"name": "Plan Anual Prime", "period": "anual", "duration_days": 365, "description": "Plan anual completo por 365 días con tarifa preferencial.", "price": Decimal("850000.00"), "is_active": True},
]

CLASES = [
    {"nombre": "Spinnning", "salon": "Salon 1", "estado": "Activa", "entrenador_encargado": "Julian Acosta", "categoria": "Cardio"},
    {"nombre": "Yoga Flow", "salon": "Salon 2", "estado": "Activa", "entrenador_encargado": "Valentina Rojas", "categoria": "Yoga"},
    {"nombre": "Funcional HIIT", "salon": "Salon 3", "estado": "Activa", "entrenador_encargado": "Sebastian Castro", "categoria": "Funcional"},
    {"nombre": "Full Body Fuerza", "salon": "Salon 1", "estado": "Activa", "entrenador_encargado": "Julian Acosta", "categoria": "Fuerza"},
    {"nombre": "Pilates Core", "salon": "Salon 2", "estado": "Activa", "entrenador_encargado": "Valentina Rojas", "categoria": "Funcional"},
    {"nombre": "Cardio Boxing", "salon": "Salon 3", "estado": "Activa", "entrenador_encargado": "Sebastian Castro", "categoria": "Cardio"},
]


def _get_user_id(conn, correo: str) -> int | None:
    return conn.execute(
        sa.text("SELECT id_usuario FROM usuarios WHERE correo = :correo"),
        {"correo": correo},
    ).scalar()


def _get_plan_id(conn, name: str) -> int | None:
    return conn.execute(
        sa.text("SELECT id FROM membresias WHERE name = :name"),
        {"name": name},
    ).scalar()


def _get_clase_id(conn, nombre: str) -> int | None:
    return conn.execute(
        sa.text("SELECT cod_clase FROM clases WHERE nombre = :nombre LIMIT 1"),
        {"nombre": nombre},
    ).scalar()


def _get_ejercicio_id(conn, nombre: str) -> int | None:
    return conn.execute(
        sa.text("SELECT id_ejercicio FROM ejercicios WHERE nombre = :nombre LIMIT 1"),
        {"nombre": nombre},
    ).scalar()


def _get_alimento_id(conn, nombre: str) -> int | None:
    return conn.execute(
        sa.text("SELECT id_alimento FROM alimentos WHERE nombre = :nombre LIMIT 1"),
        {"nombre": nombre},
    ).scalar()


def upgrade() -> None:
    conn = op.get_bind()
    today = date.today()

    # 1. 20 Usuarios
    for user in USERS:
        if _get_user_id(conn, user["correo"]) is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO usuarios (
                        tipo_rol, nombre, apellido, telefono, direccion,
                        correo, password_hash, is_active, failed_login_attempts
                    ) VALUES (
                        :tipo_rol, :nombre, :apellido, :telefono, :direccion,
                        :correo, :password_hash, :is_active, 0
                    )
                    """
                ),
                user,
            )

    admin_id = _get_user_id(conn, "carlos.mendoza@primegym.local")
    julian_id = _get_user_id(conn, "julian.acosta@primegym.local")
    valentina_id = _get_user_id(conn, "valentina.rojas@primegym.local")
    sebastian_id = _get_user_id(conn, "sebastian.castro@primegym.local")

    cliente_ids = [
        uid
        for u in USERS
        if u["tipo_rol"] == "Cliente"
        and (uid := _get_user_id(conn, u["correo"])) is not None
    ]
    laura_id = _get_user_id(conn, "laura.gomez@primegym.local")
    andres_id = _get_user_id(conn, "andres.martinez@primegym.local")

    # 2. Perfiles de entrenadores y clientes
    for uid, titulo, esp, notas in [
        (julian_id, "Entrenador Principal", "Fuerza, Cardio y Funcional", "Enfoque en rendimiento físico."),
        (valentina_id, "Instructora de Yoga y Core", "Yoga Flow, Pilates y Movilidad", "Enfoque postural y core."),
        (sebastian_id, "Entrenador de Acondicionamiento", "HIIT, Cardio y Hipertrofia", "Enfoque metabólico y fuerza."),
    ]:
        if uid is not None:
            exists_tp = conn.execute(
                sa.text("SELECT id FROM trainer_profiles WHERE user_id = :uid"),
                {"uid": uid},
            ).scalar()
            if exists_tp is None:
                conn.execute(
                    sa.text(
                        """
                        INSERT INTO trainer_profiles (
                            user_id, job_title, specialty, hire_date, is_available, notes
                        ) VALUES (
                            :uid, :job_title, :specialty, :hire_date, 1, :notes
                        )
                        """
                    ),
                    {
                        "uid": uid,
                        "job_title": titulo,
                        "specialty": esp,
                        "hire_date": today - timedelta(days=180),
                        "notes": notas,
                    },
                )

    for idx, uid in enumerate(cliente_ids, start=1):
        exists_cp = conn.execute(
            sa.text("SELECT id FROM client_profiles WHERE user_id = :uid"),
            {"uid": uid},
        ).scalar()
        if exists_cp is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO client_profiles (
                        user_id, birth_date, address,
                        emergency_contact_name, emergency_contact_phone, notes
                    ) VALUES (
                        :uid, :birth_date, :address,
                        :contact_name, :contact_phone, :notes
                    )
                    """
                ),
                {
                    "uid": uid,
                    "birth_date": date(1995, (idx % 12) + 1, 15),
                    "address": f"Bogota, Colombia - Sector {idx}",
                    "contact_name": f"Contacto Emergencia {idx}",
                    "contact_phone": f"31500000{idx:02d}",
                    "notes": f"Perfil cliente de prueba #{idx}",
                },
            )

    # 3. Membresías (4 planes)
    for plan in MEMBRESIAS:
        if _get_plan_id(conn, plan["name"]) is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO membresias (
                        name, period, duration_days, description, price, is_active
                    ) VALUES (
                        :name, :period, :duration_days, :description, :price, :is_active
                    )
                    """
                ),
                plan,
            )

    plan_ids = [
        pid
        for p in MEMBRESIAS
        if (pid := _get_plan_id(conn, p["name"])) is not None
    ]

    # Asignaciones de membresía a los clientes
    for idx, uid in enumerate(cliente_ids):
        if not plan_ids:
            break
        mid = plan_ids[idx % len(plan_ids)]
        sd = today - timedelta(days=15 + idx)
        ed = today + timedelta(days=20 + idx * 10)
        exists_asig = conn.execute(
            sa.text(
                """
                SELECT id FROM asignaciones_membresia
                WHERE user_id = :uid AND membership_id = :mid AND start_date = :sd
                LIMIT 1
                """
            ),
            {"uid": uid, "mid": mid, "sd": sd},
        ).scalar()
        if exists_asig is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO asignaciones_membresia (
                        user_id, membership_id, start_date, end_date,
                        status, frozen_at, price_paid, notes
                    ) VALUES (
                        :uid, :mid, :sd, :ed,
                        'ACTIVA', NULL, :price, :notes
                    )
                    """
                ),
                {
                    "uid": uid,
                    "mid": mid,
                    "sd": sd,
                    "ed": ed,
                    "price": Decimal("95000.00"),
                    "notes": "Asignación seed",
                },
            )

    # 4. Clases e inscripciones
    for clase in CLASES:
        exists_clase = conn.execute(
            sa.text(
                "SELECT cod_clase FROM clases WHERE nombre = :nombre AND salon = :salon"
            ),
            {"nombre": clase["nombre"], "salon": clase["salon"]},
        ).scalar()
        if exists_clase is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO clases (
                        nombre, salon, estado, entrenador_encargado, categoria
                    ) VALUES (
                        :nombre, :salon, :estado, :entrenador_encargado, :categoria
                    )
                    """
                ),
                clase,
            )

    clase_ids = [
        cid
        for c in CLASES
        if (cid := _get_clase_id(conn, c["nombre"])) is not None
    ]
    for idx, uid in enumerate(cliente_ids):
        for offset in (0, 1):
            if not clase_ids:
                break
            cid = clase_ids[(idx + offset) % len(clase_ids)]
            exists_insc = conn.execute(
                sa.text(
                    """
                    SELECT id_inscripcion FROM inscripciones_clase
                    WHERE id_usuario = :uid AND cod_clase = :cid
                    """
                ),
                {"uid": uid, "cid": cid},
            ).scalar()
            if exists_insc is None:
                conn.execute(
                    sa.text(
                        """
                        INSERT INTO inscripciones_clase (id_usuario, cod_clase)
                        VALUES (:uid, :cid)
                        """
                    ),
                    {"uid": uid, "cid": cid},
                )

    # 5. 49 Ejercicios (7 por cada grupo muscular) + rutina y detalle_rutina
    for ej in EJERCICIOS:
        if _get_ejercicio_id(conn, ej["nombre"]) is None:
            conn.execute(
                sa.text(
                    "INSERT INTO ejercicios (nombre, musculo_enfoque) VALUES (:nombre, :musculo)"
                ),
                {"nombre": ej["nombre"], "musculo": ej["musculo_enfoque"]},
            )

    if laura_id is not None:
        rutina_id = conn.execute(
            sa.text(
                "SELECT cod_rutina FROM rutinas WHERE nombre = :nombre AND id_usuario = :uid LIMIT 1"
            ),
            {"nombre": "Rutina Integral 7 Grupos", "uid": laura_id},
        ).scalar()
        if rutina_id is None:
            conn.execute(
                sa.text(
                    "INSERT INTO rutinas (id_usuario, nombre, objetivo) VALUES (:uid, :nombre, :objetivo)"
                ),
                {"uid": laura_id, "nombre": "Rutina Integral 7 Grupos", "objetivo": "Fuerza y tonificación"},
            )
            rutina_id = conn.execute(
                sa.text(
                    "SELECT cod_rutina FROM rutinas WHERE nombre = :nombre AND id_usuario = :uid LIMIT 1"
                ),
                {"nombre": "Rutina Integral 7 Grupos", "uid": laura_id},
            ).scalar()

        if rutina_id is not None:
            for dia_num, grupo in enumerate(GRUPOS_MUSCULARES, start=1):
                primer_ej_nombre = EJERCICIOS_POR_GRUPO[grupo][0]
                eid = _get_ejercicio_id(conn, primer_ej_nombre)
                if eid is None:
                    continue
                exists_det = conn.execute(
                    sa.text(
                        """
                        SELECT cod_detalle FROM detalle_rutina
                        WHERE cod_rutina = :rid AND dia = :dia AND id_ejercicio = :eid
                        """
                    ),
                    {"rid": rutina_id, "dia": dia_num, "eid": eid},
                ).scalar()
                if exists_det is None:
                    conn.execute(
                        sa.text(
                            """
                            INSERT INTO detalle_rutina (
                                cod_rutina, id_ejercicio, dia, series, repeticiones,
                                descanso_segundos, peso, orden, notas
                            ) VALUES (
                                :rid, :eid, :dia, 4, '12', 75, 25.0, 1, :notas
                            )
                            """
                        ),
                        {"rid": rutina_id, "eid": eid, "dia": dia_num, "notas": f"Día {dia_num} - {grupo}"},
                    )

    # 6. 30 Alimentos + dieta, detalle_dieta y dietas_asignadas
    for al in ALIMENTOS:
        if _get_alimento_id(conn, al["nombre"]) is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO alimentos (nombre, proteinas, calorias)
                    VALUES (:nombre, :proteinas, :calorias)
                    """
                ),
                al,
            )

    if laura_id is not None:
        dieta_id = conn.execute(
            sa.text(
                "SELECT cod_dieta FROM dietas WHERE nombre = :nombre AND id_usuario = :uid LIMIT 1"
            ),
            {"nombre": "Plan Nutricional Base", "uid": laura_id},
        ).scalar()
        if dieta_id is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO dietas (
                        id_usuario, nombre, objetivo, tipo_dieta,
                        duracion, calorias_objetivo, observaciones
                    ) VALUES (
                        :uid, :nombre, :objetivo, :tipo_dieta,
                        :duracion, :calorias, :obs
                    )
                    """
                ),
                {
                    "uid": laura_id,
                    "nombre": "Plan Nutricional Base",
                    "objetivo": "Composición corporal",
                    "tipo_dieta": "Balanceada",
                    "duracion": "6 semanas",
                    "calorias": 2100,
                    "obs": "Distribuir en 4 comidas diarias.",
                },
            )
            dieta_id = conn.execute(
                sa.text(
                    "SELECT cod_dieta FROM dietas WHERE nombre = :nombre AND id_usuario = :uid LIMIT 1"
                ),
                {"nombre": laura_id, "uid": laura_id},
            ).scalar()

        if dieta_id is not None:
            for al in ALIMENTOS[:6]:
                aid = _get_alimento_id(conn, al["nombre"])
                if aid is None:
                    continue
                exists_dd = conn.execute(
                    sa.text(
                        "SELECT cod_detalled FROM detalle_dieta WHERE cod_dieta = :did AND id_alimento = :aid"
                    ),
                    {"did": dieta_id, "aid": aid},
                ).scalar()
                if exists_dd is None:
                    conn.execute(
                        sa.text(
                            "INSERT INTO detalle_dieta (cod_dieta, id_alimento, cantidad) VALUES (:did, :aid, 1.5)"
                        ),
                        {"did": dieta_id, "aid": aid},
                    )

            if andres_id is not None:
                exists_da = conn.execute(
                    sa.text(
                        "SELECT cod_asignacion FROM dietas_asignadas WHERE cod_dieta = :did AND id_cliente = :cid"
                    ),
                    {"did": dieta_id, "cid": andres_id},
                ).scalar()
                if exists_da is None:
                    conn.execute(
                        sa.text(
                            "INSERT INTO dietas_asignadas (cod_dieta, id_cliente) VALUES (:did, :cid)"
                        ),
                        {"did": dieta_id, "cid": andres_id},
                    )

    # 7. 28 Máquinas en inventario (4 por cada grupo muscular)
    for grupo, maquinas in MAQUINAS_POR_GRUPO.items():
        for machine_id, name, status_val, qty, maint_days in maquinas:
            exists_inv = conn.execute(
                sa.text("SELECT id FROM inventario WHERE name = :name"),
                {"name": name},
            ).scalar()
            if exists_inv is None:
                conn.execute(
                    sa.text(
                        """
                        INSERT INTO inventario (
                            machine_id, name, status, quantity, maintenance_date
                        ) VALUES (
                            :machine_id, :name, :status, :quantity, :maintenance_date
                        )
                        """
                    ),
                    {
                        "machine_id": machine_id,
                        "name": name,
                        "status": status_val,
                        "quantity": qty,
                        "maintenance_date": (today + timedelta(days=maint_days)) if maint_days else None,
                    },
                )

    # 8. Progreso semanal y reportes
    # 8. Progreso semanal y reportes
    if laura_id is not None:
        for idx, grupo in enumerate(GRUPOS_MUSCULARES, start=1):
            if idx > 3:
                break
            grupo_enum = MAPEO_MUSCULOS_PROGRESO[grupo]
            exists_prog = conn.execute(
                sa.text(
                    """
                    SELECT id_progreso FROM progreso_semanal
                    WHERE id_usuario = :uid AND muscle_group = :mg
                    AND year = :y AND month = :m AND week_of_month = 1 AND session_number = :s
                    """
                ),
                {"uid": laura_id, "mg": grupo_enum, "y": today.year, "m": today.month, "s": idx},
            ).scalar()
            if exists_prog is None:
                conn.execute(
                    sa.text(
                        """
                        INSERT INTO progreso_semanal (
                            id_usuario, muscle_group, year, month,
                            week_of_month, session_number, weight_kg, repetitions
                        ) VALUES (
                            :uid, :mg, :y, :m, 1, :s, :peso, 12
                        )
                        """
                    ),
                    {
                        "uid": laura_id,
                        "mg": grupo_enum,
                        "y": today.year,
                        "m": today.month,
                        "s": idx,
                        "peso": Decimal(str(25 + idx * 10)),
                    },
                )

    for titulo, tipo_rep, desc in [
        ("Reporte General Membresías", "membresias", "Consolidado de planes y asignaciones."),
        ("Reporte General Usuarios", "usuarios", "Consolidado de usuarios por rol."),
    ]:
        exists_rep = conn.execute(
            sa.text("SELECT id FROM reportes WHERE titulo = :titulo"),
            {"titulo": titulo},
        ).scalar()
        if exists_rep is None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO reportes (
                        titulo, tipo, fecha_inicio, fecha_fin, descripcion, created_by
                    ) VALUES (
                        :titulo, :tipo, :fi, :ff, :desc, :uid
                    )
                    """
                ),
                {
                    "titulo": titulo,
                    "tipo": tipo_rep,
                    "fi": today - timedelta(days=30),
                    "ff": today,
                    "desc": desc,
                    "uid": admin_id,
                },
            )


def downgrade() -> None:
    conn = op.get_bind()

    conn.execute(
        sa.text("DELETE FROM reportes WHERE titulo IN ('Reporte General Membresías', 'Reporte General Usuarios')")
    )

    todas_maquinas = [m[1] for lista in MAQUINAS_POR_GRUPO.values() for m in lista]
    for name in todas_maquinas:
        conn.execute(sa.text("DELETE FROM inventario WHERE name = :name"), {"name": name})

    for al in ALIMENTOS:
        conn.execute(sa.text("DELETE FROM alimentos WHERE nombre = :nombre"), {"nombre": al["nombre"]})

    for ej in EJERCICIOS:
        conn.execute(sa.text("DELETE FROM ejercicios WHERE nombre = :nombre"), {"nombre": ej["nombre"]})

    for clase in CLASES:
        if clase["nombre"] != "Spinnning":
            conn.execute(
                sa.text("DELETE FROM clases WHERE nombre = :nombre AND salon = :salon"),
                {"nombre": clase["nombre"], "salon": clase["salon"]},
            )

    for user in USERS:
        uid = _get_user_id(conn, user["correo"])
        if uid is not None:
            conn.execute(sa.text("DELETE FROM reportes WHERE created_by = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM progreso_semanal WHERE id_usuario = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM dietas_asignadas WHERE id_cliente = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM dietas WHERE id_usuario = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM rutinas WHERE id_usuario = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM inscripciones_clase WHERE id_usuario = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM renewal_requests WHERE user_id = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM asignaciones_membresia WHERE user_id = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM client_profiles WHERE user_id = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM trainer_profiles WHERE user_id = :uid"), {"uid": uid})
            conn.execute(sa.text("DELETE FROM usuarios WHERE id_usuario = :uid"), {"uid": uid})

    for plan in MEMBRESIAS:
        conn.execute(sa.text("DELETE FROM membresias WHERE name = :name"), {"name": plan["name"]})