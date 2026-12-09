from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import InterpolationRequest, LagrangeResult, NewtonResult
from app.services import groundwater
from app.services.lagrange import lagrange_interpolate
from app.services.newton import newton_interpolate
from app.utils.errors import ValidationError

router = APIRouter(prefix="/interpolation", tags=["interpolation"])


def resolve_records(db: Session, dataset_id: int | None, measurements) -> tuple[list[dict], int | None]:
    if dataset_id is not None and measurements:
        raise ValidationError("Provide either dataset_id or measurements, not both.")
    if dataset_id is not None:
        dataset = groundwater.get_dataset(db, dataset_id)
        return groundwater.dataset_to_records(dataset), dataset.id
    if measurements:
        return [item.model_dump() for item in measurements], None
    raise ValidationError("Provide a dataset_id or an explicit measurements array.")


@router.post("/newton", response_model=NewtonResult)
def calculate_newton(payload: InterpolationRequest, db: Session = Depends(get_db)) -> NewtonResult:
    records, dataset_id = resolve_records(db, payload.dataset_id, payload.measurements)
    result = newton_interpolate(records, payload.x, payload.allow_extrapolation)
    if dataset_id is not None:
        record = groundwater.save_calculation(db, dataset_id, result)
        result["calculation_id"] = record.id
    return NewtonResult(**result)


@router.post("/lagrange", response_model=LagrangeResult)
def calculate_lagrange(payload: InterpolationRequest, db: Session = Depends(get_db)) -> LagrangeResult:
    records, dataset_id = resolve_records(db, payload.dataset_id, payload.measurements)
    result = lagrange_interpolate(records, payload.x, payload.allow_extrapolation)
    if dataset_id is not None:
        record = groundwater.save_calculation(db, dataset_id, result)
        result["calculation_id"] = record.id
    return LagrangeResult(**result)
