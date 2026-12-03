from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DietaBase(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    objetivo: str | None = Field(default=None, max_length=150)
    tipo_dieta: str | None = Field(default=None, max_length=100)
    duracion: str | None = Field(default=None, max_length=50)
    calorias_objetivo: int | None = Field(default=None, gt=0)
    observaciones: str | None = None


class DietaCreate(DietaBase):
    pass


class DietaUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    objetivo: str | None = Field(default=None, max_length=150)
    tipo_dieta: str | None = Field(default=None, max_length=100)
    duracion: str | None = Field(default=None, max_length=50)
    calorias_objetivo: int | None = Field(default=None, gt=0)
    observaciones: str | None = None


class DietaOut(DietaBase):
    model_config = ConfigDict(from_attributes=True)

    cod_dieta: int
    id_usuario: int


# --- Asignación dieta <-> cliente ---------------------------------------------
class AsignacionCreate(BaseModel):
    id_cliente: int = Field(gt=0)


class AsignacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cod_asignacion: int
    cod_dieta: int
    id_cliente: int
    fecha_asignacion: datetime


# --- Alimentos de una dieta -----------------------------------------------------
class DietaAlimentoCreate(BaseModel):
    id_alimento: int = Field(gt=0)
    cantidad: float = Field(gt=0, le=100000)


class DietaAlimentoOut(BaseModel):
    cod_detalled: int
    cod_dieta: int
    id_alimento: int
    alimento_nombre: str
    cantidad: float
    caloriastotales: float
    proteinastotales: float
