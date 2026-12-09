from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ChartDataResponse
from app.services.charts import build_chart_data

router = APIRouter(prefix="/visualization", tags=["visualization"])


@router.get("/data", response_model=ChartDataResponse)
def visualization_data(
    dataset_id: int = Query(...),
    x: float | None = Query(None),
    allow_extrapolation: bool = Query(False),
    samples: int = Query(220, ge=20, le=1000),
    db: Session = Depends(get_db),
) -> ChartDataResponse:
    return ChartDataResponse(**build_chart_data(db, dataset_id, x, allow_extrapolation, samples))
