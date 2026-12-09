from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import COMPARISON_TOLERANCE, EFFICIENCY_REPETITIONS, MAX_VALIDATION_POINTS
from app.database import get_db
from app.models import ComparisonResult
from app.schemas import ComparisonRequest, ComparisonResponse
from app.services import groundwater
from app.services.comparison import (
    accuracy_statement,
    build_evaluation_fields,
    compare_methods,
    mathematical_explanation,
)
from app.services.evaluation import run_scaling_experiment, unavailable_scaling_experiment
from app.services.incremental import unavailable_experiment
from app.utils.math_helpers import dump_json, load_json

router = APIRouter(prefix="/comparison", tags=["comparison"])


def _response_from_record(record: ComparisonResult) -> ComparisonResponse:
    chart_data = load_json(record.chart_data_json, {})
    metrics = {
        "newton": {
            "mae": record.newton_mae,
            "mse": record.newton_mse,
            "rmse": record.newton_rmse,
        },
        "lagrange": {
            "mae": record.lagrange_mae,
            "mse": record.lagrange_mse,
            "rmse": record.lagrange_rmse,
        },
    }
    execution_time_ms = {
        "newton_ms": record.newton_time_ms,
        "lagrange_ms": record.lagrange_time_ms,
    }
    efficiency = chart_data.get("efficiency") or unavailable_experiment(
        EFFICIENCY_REPETITIONS,
        "This saved comparison predates the incremental efficiency experiment. Run a new comparison to measure it.",
    )
    scaling = chart_data.get("scaling_experiment")
    if not scaling:
        snapshot = load_json(record.input_snapshot_json, {})
        saved_records = snapshot.get("measurements") if isinstance(snapshot, dict) else None
        if not saved_records:
            saved_records = [
                {
                    "time_position": item.time_position,
                    "level": item.level,
                    "date_time": item.date_time,
                }
                for item in record.dataset.measurements
            ]
        try:
            scaling = run_scaling_experiment(saved_records, repetitions=efficiency["repetitions"])
        except Exception:
            scaling = unavailable_scaling_experiment(
                efficiency["repetitions"],
                "Saved measurements could not be reused for the multi-size benchmark.",
            )
    evaluation = build_evaluation_fields(metrics, record.tolerance, execution_time_ms, efficiency, scaling, accuracy_winner=record.winner)
    statement = chart_data.get("accuracy_statement") or accuracy_statement(record.winner, metrics)
    math_explanation_text = chart_data.get("math_explanation") or mathematical_explanation(efficiency, scaling)
    chart_data.setdefault("scaling_charts", scaling.get("charts", {}))
    chart_data.setdefault("stability_experiment", evaluation.get("stability_experiment", {}))
    return ComparisonResponse(
        comparison_id=record.id,
        dataset_id=record.dataset_id,
        dataset_name=record.dataset.name,
        validation_points=load_json(record.validation_points_json, []),
        predictions=load_json(record.predictions_json, []),
        metrics=metrics,
        execution_time_ms=execution_time_ms,
        winner=record.winner,
        winner_label=chart_data.get("winner_label", record.winner),
        explanation=chart_data.get("explanation", ""),
        tolerance=record.tolerance,
        equivalence_note=chart_data.get("equivalence_note", ""),
        accuracy_winner=record.winner,
        accuracy_statement=statement,
        computationally_preferred_method=efficiency["computationally_preferred_method"],
        computationally_preferred_label=efficiency["computationally_preferred_label"],
        computational_statement=efficiency["computational_statement"],
        computational_explanation=efficiency["computational_explanation"],
        efficiency=efficiency,
        math_explanation=math_explanation_text,
        chart_data=chart_data,
        accuracy_display=evaluation["accuracy_display"],
        criteria_comparison=evaluation["criteria_comparison"],
        project_verdict=evaluation["project_verdict"],
        scaling_experiment=evaluation["scaling_experiment"],
        stability_experiment=evaluation["stability_experiment"],
        final_conclusion=evaluation["final_conclusion"],
        created_at=record.created_at,
    )


@router.post("", response_model=ComparisonResponse)
def run_comparison(payload: ComparisonRequest, db: Session = Depends(get_db)) -> ComparisonResponse:
    dataset = groundwater.get_dataset(db, payload.dataset_id)
    records = groundwater.dataset_to_records(dataset)
    result = compare_methods(
        records,
        tolerance=payload.tolerance if payload.tolerance is not None else COMPARISON_TOLERANCE,
        max_validation_points=payload.max_validation_points or MAX_VALIDATION_POINTS,
        efficiency_repetitions=payload.efficiency_repetitions or EFFICIENCY_REPETITIONS,
    )
    record = ComparisonResult(
        dataset_id=dataset.id,
        newton_mae=result["metrics"]["newton"]["mae"],
        lagrange_mae=result["metrics"]["lagrange"]["mae"],
        newton_mse=result["metrics"]["newton"]["mse"],
        lagrange_mse=result["metrics"]["lagrange"]["mse"],
        newton_rmse=result["metrics"]["newton"]["rmse"],
        lagrange_rmse=result["metrics"]["lagrange"]["rmse"],
        newton_time_ms=result["execution_time_ms"]["newton_ms"],
        lagrange_time_ms=result["execution_time_ms"]["lagrange_ms"],
        winner=result["winner"],
        tolerance=result["tolerance"],
        validation_points_json=dump_json(result["validation_points"]),
        predictions_json=dump_json(result["predictions"]),
        chart_data_json=dump_json(result["chart_data"]),
        input_snapshot_json=dump_json(
            {
                "validation_indices": result["validation_indices"],
                "validation_points": result["validation_points"],
                "validation_strategy": result["validation_strategy"],
                "point_count": len(records),
                "measurements": [
                    {
                        "time_position": record["time_position"],
                        "level": record["level"],
                        "date_time": record.get("date_time"),
                    }
                    for record in records
                ],
            }
        ),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _response_from_record(record)


@router.get("/latest", response_model=ComparisonResponse)
def latest_comparison(dataset_id: int = Query(...), db: Session = Depends(get_db)) -> ComparisonResponse:
    groundwater.get_dataset(db, dataset_id)
    record = (
        db.query(ComparisonResult)
        .filter(ComparisonResult.dataset_id == dataset_id)
        .order_by(ComparisonResult.created_at.desc(), ComparisonResult.id.desc())
        .first()
    )
    if record is None:
        from app.utils.errors import NotFoundError

        raise NotFoundError(f"No comparison has been saved for dataset {dataset_id}.")
    return _response_from_record(record)
