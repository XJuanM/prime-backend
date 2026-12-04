from fastapi import APIRouter

from app.api.v1 import (
    alimentos,
    dietas,
    ejercicios,
    inventario,
    membresias,
    profile,
    progress,
    reportes,
    rutinas,
    clases,
    mi_membresia,
    trainers,
    membresias_asignaciones,
    inscripciones, 
    renovaciones,
    gimnasio
)
from app.api.v1.auth import router as auth_router
from app.api.v1.password_reset import router as password_reset_router
from app.api.v1.users import router as users_router


api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(password_reset_router)
api_router.include_router(membresias.router)
api_router.include_router(inventario.router)
api_router.include_router(rutinas.router)
api_router.include_router(ejercicios.router)
api_router.include_router(alimentos.router)
api_router.include_router(dietas.router)
api_router.include_router(profile.router)
api_router.include_router(progress.router)
api_router.include_router(reportes.router)
api_router.include_router(clases.router)
api_router.include_router(mi_membresia.router)
api_router.include_router(trainers.router)
api_router.include_router(membresias_asignaciones.router)
api_router.include_router(inscripciones.router)
api_router.include_router(renovaciones.router)
api_router.include_router(gimnasio.router)

