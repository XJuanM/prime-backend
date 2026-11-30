from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.inventario import InventarioEstado

# Campos que no admiten NULL en la base de datos.
_NON_NULLABLE_FIELDS = ("name", "status", "quantity")


def _clean_name(value: str | None) -> str | None:
    if value is None:
        return value
    value = " ".join(value.split())
    if not value:
        raise ValueError("El nombre no puede estar vacío.")
    return value


class InventarioCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    status: InventarioEstado = InventarioEstado.DISPONIBLE
    quantity: int = Field(default=1, ge=0)
    machine_id: int | None = Field(default=None, gt=0)
    maintenance_date: date | None = None

    _normalize_name = field_validator("name")(_clean_name)


class InventarioUpdate(BaseModel):
    """Actualización parcial: solo se modifican los campos enviados."""

    name: str | None = Field(default=None, min_length=1, max_length=150)
    status: InventarioEstado | None = None
    quantity: int | None = Field(default=None, ge=0)
    machine_id: int | None = Field(default=None, gt=0)
    maintenance_date: date | None = None

    _normalize_name = field_validator("name")(_clean_name)

    @model_validator(mode="after")
    def _reject_null_on_required_fields(self):
        for field in _NON_NULLABLE_FIELDS:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"El campo '{field}' no puede ser nulo.")
        return self


class InventarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    machine_id: int | None
    name: str
    status: InventarioEstado
    quantity: int
    maintenance_date: date | None
    created_at: datetime
    updated_at: datetime


class InventarioListResponse(BaseModel):
    items: list[InventarioResponse]
    total: int
    page: int
    page_size: int
