from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import EstimationRequest, EstimationResponse, InterpolationBaseResult
from app.services import groundwater
from app.services.lagrange import lagrange_interpolate
from app.services.newton import newton_interpolate
from app.utils.math_helpers import format_number, tolerance_for

router = APIRouter(prefix="/estimation", tags=["estimation"])


@router.post("", response_model=EstimationResponse)
def estimate(payload: EstimationRequest, db: Session = Depends(get_db)) -> EstimationResponse:
    dataset = groundwater.get_dataset(db, payload.dataset_id)
    records = groundwater.dataset_to_records(dataset)
    methods = ["newton", "lagrange"] if payload.method == "both" else [payload.method]
    results: dict[str, InterpolationBaseResult] = {}
    calculation_ids: list[int] = []

    for method in methods:
        result = (
            newton_interpolate(records, payload.x, payload.allow_extrapolation)
            if method == "newton"
            else lagrange_interpolate(records, payload.x, payload.allow_extrapolation)
        )
        record = groundwater.save_calculation(db, dataset.id, result, payload.date_time)
        calculation_ids.append(record.id)
        result["calculation_id"] = record.id
        results[method] = InterpolationBaseResult(**result)

    if len(results) == 2:
        difference = abs(results["newton"].estimate - results["lagrange"].estimate)
        tolerance = tolerance_for(
            [abs(results["newton"].estimate), abs(results["lagrange"].estimate)], base=1e-8
        )
        if difference <= tolerance:
            note = (
                f"Newton and Lagrange agree within numerical tolerance ({format_number(difference)} difference); "
                "both implement the same interpolating polynomial."
            )
        else:
            note = (
                f"Newton and Lagrange differ by {format_number(difference)}, above the tolerance; "
                "inspect the dataset for numerical conditioning issues."
            )
    else:
        note = "Only one method was selected. Run both methods to verify polynomial equivalence."

    return EstimationResponse(
        calculation_id=calculation_ids[0] if calculation_ids else None,
        calculation_ids=calculation_ids,
        dataset_id=dataset.id,
        dataset_name=dataset.name,
        x=payload.x,
        date_time=payload.date_time,
        classification=next(iter(results.values())).classification,
        results=results,
        comparison_note=note,
        saved=bool(calculation_ids),
    )
