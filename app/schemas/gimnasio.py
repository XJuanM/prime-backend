from pydantic import BaseModel


class HorarioDia(BaseModel):
    dia: str
    apertura: str
    cierre: str


class ReglaGimnasio(BaseModel):
    titulo: str
    descripcion: str


class InstalacionResponse(BaseModel):
    nombre: str
    clases_activas: int


class AforoResponse(BaseModel):
    miembros_activos: int
    capacidad_maxima: int
    porcentaje: int


class GimnasioInfoResponse(BaseModel):
    nombre: str
    descripcion: str
    direccion: str
    telefono: str
    correo: str
    redes_sociales: list[str]
    horario_general: str
    horario: list[HorarioDia]
    reglamento: list[ReglaGimnasio]
    instalaciones: list[InstalacionResponse]
    clases_semanales: int
    aforo: AforoResponse
