from contextlib import asynccontextmanager
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from app.api.routes import router
from app.config import get_settings
from app.services.vector_service import ensure_collection

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    try:
        ensure_collection()
        print(f"✓ Vector DB collection '{settings.collection_name}' ready")
    except Exception as e:
        print(f"⚠ Vector DB not available: {e}")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="RAG-powered AI assistant with vector search",
    lifespan=lifespan,
)

app.include_router(router, prefix="/api/v1")

# Prometheus metrics at /metrics
Instrumentator().instrument(app).expose(app)


@app.get("/")
async def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }
