from pydantic import BaseModel


class ClaseClienteResponse(BaseModel):
    cod_clase: int
    nombre: str
    salon: str
    estado: str
    entrenador_encargado: str
    categoria: str
    inscrito: bool


class ClaseClienteListResponse(BaseModel):
    items: list[ClaseClienteResponse]
    total: int


class InscripcionResponse(BaseModel):
    cod_clase: int
    inscrito: bool