from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import SAMPLE_MEASUREMENTS
from app.models import ComparisonResult, Dataset, GroundwaterMeasurement, InterpolationCalculation
from app.schemas import (
    DatasetCreate,
    DatasetUpdate,
    MeasurementCreate,
    MeasurementUpdate,
)
from app.utils.errors import ConflictError, NotFoundError, ValidationError
from app.utils.math_helpers import duplicate_tolerance, dump_json, finite_float, load_json


def _check_unique_positions(positions: list[float]) -> None:
    ordered = sorted(positions)
    tol = duplicate_tolerance(ordered)
    for i in range(1, len(ordered)):
        if abs(ordered[i] - ordered[i - 1]) <= tol:
            raise ConflictError(
                f"Duplicate time position {ordered[i]:g}. Each measurement in a dataset must have a unique time position."
            )


def get_dataset(db: Session, dataset_id: int) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise NotFoundError(f"Dataset {dataset_id} was not found.")
    return dataset


def dataset_to_records(dataset: Dataset) -> list[dict]:
    return [
        {
            "id": measurement.id,
            "time_position": float(measurement.time_position),
            "date_time": measurement.date_time,
            "level": float(measurement.level),
            "unit": measurement.unit,
            "location": measurement.location,
        }
        for measurement in sorted(dataset.measurements, key=lambda item: item.time_position)
    ]


def list_datasets(db: Session) -> list[Dataset]:
    datasets = list(db.scalars(select(Dataset).order_by(Dataset.created_at.desc(), Dataset.id.desc())).all())
    counts = dict(
        db.execute(
            select(GroundwaterMeasurement.dataset_id, func.count(GroundwaterMeasurement.id)).group_by(
                GroundwaterMeasurement.dataset_id
            )
        ).all()
    )
    for dataset in datasets:
        dataset.measurement_count = counts.get(dataset.id, 0)
    return datasets


def create_dataset(db: Session, payload: DatasetCreate) -> Dataset:
    positions: list[float] = []
    measurements: list[GroundwaterMeasurement] = []
    for item in payload.measurements:
        position = finite_float(item.time_position, "time_position")
        level = finite_float(item.level, "level")
        positions.append(position)
        measurements.append(
            GroundwaterMeasurement(
                time_position=position,
                level=level,
                date_time=item.date_time,
                unit=item.unit or payload.unit,
                location=item.location,
            )
        )
    _check_unique_positions(positions)

    dataset = Dataset(
        name=payload.name.strip(),
        description=payload.description,
        unit=payload.unit or "metres",
        location=payload.location,
        is_sample=payload.is_sample,
        measurements=measurements,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset


def update_dataset(db: Session, dataset_id: int, payload: DatasetUpdate) -> Dataset:
    dataset = get_dataset(db, dataset_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if value is None:
            continue
        if key == "name":
            value = value.strip()
        setattr(dataset, key, value)
    db.commit()
    db.refresh(dataset)
    return dataset


def delete_dataset(db: Session, dataset_id: int) -> None:
    dataset = get_dataset(db, dataset_id)
    db.delete(dataset)
    db.commit()


def load_sample_dataset(db: Session) -> Dataset:
    count = int(db.scalar(select(func.count()).select_from(Dataset)) or 0)
    payload = DatasetCreate(
        name="Illustrative Sample Dataset",
        description=(
            "Illustrative sample data for demonstration and testing: "
            "day 0 = 10 m, day 15 = 12 m, day 35 = 15 m, day 60 = 19 m, day 90 = 24 m. "
            "These values are illustrative and are not field measurements."
        ),
        unit="metres",
        location="Illustrative well",
        is_sample=True,
        measurements=[MeasurementCreate(**item) for item in SAMPLE_MEASUREMENTS],
    )
    if count > 0:
        payload.name = f"Illustrative Sample Dataset {count + 1}"
    return create_dataset(db, payload)


def add_measurement(db: Session, dataset_id: int, payload: MeasurementCreate) -> GroundwaterMeasurement:
    dataset = get_dataset(db, dataset_id)
    position = finite_float(payload.time_position, "time_position")
    level = finite_float(payload.level, "level")
    existing = [float(item.time_position) for item in dataset.measurements]
    _check_unique_positions(existing + [position])

    measurement = GroundwaterMeasurement(
        dataset_id=dataset.id,
        time_position=position,
        level=level,
        date_time=payload.date_time,
        unit=payload.unit or dataset.unit,
        location=payload.location,
    )
    db.add(measurement)
    db.commit()
    db.refresh(measurement)
    return measurement


def get_measurement(db: Session, measurement_id: int) -> GroundwaterMeasurement:
    measurement = db.get(GroundwaterMeasurement, measurement_id)
    if measurement is None:
        raise NotFoundError(f"Measurement {measurement_id} was not found.")
    return measurement


def update_measurement(db: Session, measurement_id: int, payload: MeasurementUpdate) -> GroundwaterMeasurement:
    measurement = get_measurement(db, measurement_id)
    changes = payload.model_dump(exclude_unset=True)
    if "time_position" in changes and changes["time_position"] is not None:
        changes["time_position"] = finite_float(changes["time_position"], "time_position")
        others = [
            float(item.time_position)
            for item in measurement.dataset.measurements
            if item.id != measurement.id
        ]
        _check_unique_positions(others + [changes["time_position"]])
    if "level" in changes and changes["level"] is not None:
        changes["level"] = finite_float(changes["level"], "level")
    for key, value in changes.items():
        if value is not None:
            setattr(measurement, key, value)
    db.commit()
    db.refresh(measurement)
    return measurement


def delete_measurement(db: Session, measurement_id: int) -> None:
    measurement = get_measurement(db, measurement_id)
    db.delete(measurement)
    db.commit()


def _calculation_history_item(record: InterpolationCalculation) -> dict:
    return {
        "id": record.id,
        "kind": "calculation",
        "created_at": record.created_at,
        "dataset_id": record.dataset_id,
        "dataset_name": record.dataset.name,
        "method": record.method,
        "estimation_point": record.estimation_point,
        "estimated_result": record.estimated_level,
        "comparison_result": None,
    }


def _comparison_history_item(record: ComparisonResult) -> dict:
    return {
        "id": record.id,
        "kind": "comparison",
        "created_at": record.created_at,
        "dataset_id": record.dataset_id,
        "dataset_name": record.dataset.name,
        "method": "newton vs lagrange",
        "estimation_point": None,
        "estimated_result": None,
        "comparison_result": "Tie (effectively equal)" if record.winner == "tie" else record.winner,
    }


def list_history(db: Session, limit: int = 100) -> list[dict]:
    calculations = db.scalars(
        select(InterpolationCalculation).order_by(InterpolationCalculation.created_at.desc()).limit(limit)
    ).all()
    comparisons = db.scalars(
        select(ComparisonResult).order_by(ComparisonResult.created_at.desc()).limit(limit)
    ).all()

    items = [_calculation_history_item(record) for record in calculations]
    items.extend(_comparison_history_item(record) for record in comparisons)
    items.sort(key=lambda item: item["created_at"], reverse=True)
    return items[:limit]


def get_history_detail(db: Session, kind: str, item_id: int) -> dict:
    if kind == "calculation":
        record = db.get(InterpolationCalculation, item_id)
        if record is None:
            raise NotFoundError(f"Calculation {item_id} was not found.")
        item = _calculation_history_item(record)
        data = {
            "result": load_json(record.result_json, {}),
            "input": load_json(record.input_snapshot_json, {}),
            "equation": record.equation,
            "calculation_type": record.calculation_type,
        }
    elif kind == "comparison":
        record = db.get(ComparisonResult, item_id)
        if record is None:
            raise NotFoundError(f"Comparison {item_id} was not found.")
        item = _comparison_history_item(record)
        data = {
            "metrics": {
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
            },
            "execution_time_ms": {
                "newton_ms": record.newton_time_ms,
                "lagrange_ms": record.lagrange_time_ms,
            },
            "winner": record.winner,
            "tolerance": record.tolerance,
            "validation_points": load_json(record.validation_points_json, []),
            "predictions": load_json(record.predictions_json, []),
            "chart_data": load_json(record.chart_data_json, {}),
            "input": load_json(record.input_snapshot_json, {}),
        }
    else:
        raise ValidationError("kind must be 'calculation' or 'comparison'.")
    return {"item": item, "data": data}


def delete_history_item(db: Session, kind: str, item_id: int) -> None:
    if kind == "calculation":
        record = db.get(InterpolationCalculation, item_id)
    elif kind == "comparison":
        record = db.get(ComparisonResult, item_id)
    else:
        raise ValidationError("kind must be 'calculation' or 'comparison'.")
    if record is None:
        raise NotFoundError(f"{kind} record {item_id} was not found.")
    db.delete(record)
    db.commit()


def dashboard_stats(db: Session) -> dict:
    total_records = int(db.scalar(select(func.count(GroundwaterMeasurement.id))) or 0)
    total_datasets = int(db.scalar(select(func.count(Dataset.id))) or 0)
    total_calculations = int(db.scalar(select(func.count(InterpolationCalculation.id))) or 0)
    total_comparisons = int(db.scalar(select(func.count(ComparisonResult.id))) or 0)
    average_level = db.scalar(select(func.avg(GroundwaterMeasurement.level)))
    latest = db.scalar(
        select(GroundwaterMeasurement).order_by(GroundwaterMeasurement.time_position.desc()).limit(1)
    )
    latest_payload = None
    if latest is not None:
        latest_payload = {
            "id": latest.id,
            "dataset_id": latest.dataset_id,
            "dataset_name": latest.dataset.name,
            "time_position": float(latest.time_position),
            "date_time": latest.date_time,
            "level": float(latest.level),
            "unit": latest.unit,
        }
    measurements = db.scalars(
        select(GroundwaterMeasurement).order_by(GroundwaterMeasurement.time_position).limit(300)
    ).all()
    trend = [
        {
            "x": float(item.time_position),
            "level": float(item.level),
            "label": item.date_time or f"Day {item.time_position:g}",
            "dataset": item.dataset.name,
            "unit": item.unit,
        }
        for item in measurements
    ]
    return {
        "total_records": total_records,
        "total_datasets": total_datasets,
        "total_calculations": total_calculations,
        "total_comparisons": total_comparisons,
        "average_level": float(average_level) if average_level is not None else None,
        "latest_measurement": latest_payload,
        "trend": trend,
        "recent_history": list_history(db, limit=6),
    }


def save_calculation(
    db: Session,
    dataset_id: int,
    result: dict,
    date_time: str | None = None,
) -> InterpolationCalculation:
    record = InterpolationCalculation(
        dataset_id=dataset_id,
        method=result["method"],
        estimation_point=float(result["x"]),
        estimation_label=date_time,
        estimated_level=float(result["estimate"]),
        calculation_type=result["classification"],
        equation=result.get("equation"),
        result_json=dump_json(
            {
                "estimate": result["estimate"],
                "equation": result.get("equation"),
                "expanded_equation": result.get("expanded_equation"),
                "steps": result.get("steps", []),
                "terms": result.get("terms", []),
                "coefficients": result.get("coefficients", []),
                "divided_difference_table": result.get("divided_difference_table"),
                "basis_functions": result.get("basis_functions"),
                "warnings": result.get("warnings", []),
            }
        ),
        input_snapshot_json=dump_json(
            {
                "x": result["x"],
                "date_time": date_time,
                "point_count": result.get("point_count"),
                "classification": result.get("classification"),
                "allow_extrapolation": result.get("classification") == "extrapolation",
                "measurements": [
                    {
                        "time_position": point["time_position"],
                        "level": point["level"],
                        "date_time": point.get("date_time"),
                    }
                    for point in result.get("points", [])
                ],
            }
        ),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def serialize_json(value) -> str:
    return dump_json(value)
