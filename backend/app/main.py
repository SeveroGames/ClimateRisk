from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.v1.endpoints import router as v1_router
from backend.app.core.config import settings
from backend.app.services.ml_inference import ml_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    ml_service.load_artifacts()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "API REST geoespacial y predictiva de riesgos hidrometeorológicos "
        "para las provincias de Tungurahua y Chimborazo (Ecuador)."
    ),
    lifespan=lifespan,
)

# Habilitar CORS para el Frontend React/Vite (Fase 14)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["Sistema"])
def root():
    return {
        "project": settings.PROJECT_NAME,
        "docs_swagger": "/docs",
        "health_endpoint": f"{settings.API_V1_PREFIX}/health",
    }