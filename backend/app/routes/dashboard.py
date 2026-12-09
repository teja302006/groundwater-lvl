from fastapi import APIRouter, Depends

from app.database import get_db
from app.schemas import DashboardStats
from app.services.groundwater import dashboard_stats

router = APIRouter(prefix="/stats", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(db=Depends(get_db)) -> DashboardStats:
    return DashboardStats(**dashboard_stats(db))
