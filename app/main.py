from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.api.health import router as health_router

def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        debug=settings.DEBUG,
        description="API REST del sistema Prime.",
    )

    # --- CONFIGURACIÓN DE CORS (AQUÍ LO AGREGAMOS) ---
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],  # Permite la conexión con tu frontend en React/Vite
        allow_credentials=True,
        allow_methods=["*"],                     # Permite todos los métodos (GET, POST, PUT, DELETE, etc.)
        allow_headers=["*"],                     # Permite todas las cabeceras (Content-Type, Authorization, etc.)
        expose_headers=["Retry-After"],          # Para que el frontend lea el tiempo de bloqueo (429)
    )

    application.include_router(health_router)
    application.include_router(
        api_router,
        prefix=settings.API_V1_PREFIX,
    )

    return application

app = create_application()