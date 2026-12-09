from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import APP_NAME, APP_VERSION
from app.database import get_db
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        database = "connected"
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database is unavailable: {exc}") from exc
    return HealthResponse(
        status="ok",
        app=APP_NAME,
        version=APP_VERSION,
        database=database,
        timestamp=datetime.now(timezone.utc),
    )
