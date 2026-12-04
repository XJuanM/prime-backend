from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ClaseEstado = Literal["Activa", "Inactiva"]

# Campos que no admiten NULL en la base de datos.
_NON_NULLABLE_FIELDS = (
    "nombre",
    "salon",
    "estado",
    "entrenador_encargado",
    "categoria",
)


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return value
    value = " ".join(value.split())
    if not value:
        raise ValueError("El campo no puede estar vacío.")
    return value


class ClaseCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    salon: str = Field(min_length=1, max_length=50)
    estado: ClaseEstado = "Activa"
    entrenador_encargado: str = Field(min_length=1, max_length=100)
    categoria: str = Field(min_length=1, max_length=50)

    _normalize = field_validator(
        "nombre", "salon", "entrenador_encargado", "categoria"
    )(_clean_text)


class ClaseUpdate(BaseModel):
    """Actualización parcial: solo se modifican los campos enviados."""

    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    salon: str | None = Field(default=None, min_length=1, max_length=50)
    estado: ClaseEstado | None = None
    entrenador_encargado: str | None = Field(default=None, min_length=1, max_length=100)
    categoria: str | None = Field(default=None, min_length=1, max_length=50)

    _normalize = field_validator(
        "nombre", "salon", "entrenador_encargado", "categoria"
    )(_clean_text)

    @model_validator(mode="after")
    def _reject_null_on_required_fields(self):
        for field in _NON_NULLABLE_FIELDS:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"El campo '{field}' no puede ser nulo.")
        return self


class ClaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cod_clase: int
    nombre: str
    salon: str
    estado: str
    entrenador_encargado: str
    categoria: str


class ClaseListResponse(BaseModel):
    items: list[ClaseResponse]
    total: int
    page: int
    page_size: int


class ClaseInscritoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_inscripcion: int
    id_usuario: int
    nombre_apellido: str
    correo: str | None = None
    fecha_inscripcion: datetime