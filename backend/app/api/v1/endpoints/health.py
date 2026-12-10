"""Health and readiness check endpoints."""
from datetime import datetime, timezone
from fastapi import APIRouter
from backend.app.core.config import settings

router = APIRouter()


@router.get("/health")
def health_check():
    """Returns system status, version, AI readiness, and server timestamp."""
    provider, api_key, model, _ = settings.resolve_ai_credentials()
    ai_ready = provider == "ollama" or (provider != "deterministic" and bool(api_key))
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "ai_provider": provider,
        "ai_model": model or "static-ast-engine",
        "live_llm_ready": ai_ready,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
