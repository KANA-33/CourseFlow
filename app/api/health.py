from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from app.db.session import get_engine

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "courseflow-backend"}


@router.get("/health/db")
def health_db() -> dict[str, str]:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        # No internal database URL or credentials in the HTTP response.
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ok", "database": "connected"}
