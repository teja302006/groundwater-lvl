from fastapi import APIRouter

from app.schemas import ErrorMetricsRequest, ErrorMetricsResponse
from app.utils.math_helpers import compute_error_metrics

router = APIRouter(prefix="/errors", tags=["error-metrics"])


@router.post("/metrics", response_model=ErrorMetricsResponse)
def error_metrics(payload: ErrorMetricsRequest) -> ErrorMetricsResponse:
    return ErrorMetricsResponse(**compute_error_metrics(payload.actual, payload.predicted))
