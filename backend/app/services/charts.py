import numpy as np
from sqlalchemy.orm import Session

from app.models import ComparisonResult
from app.services.groundwater import dataset_to_records, get_dataset
from app.services.lagrange import lagrange_basis
from app.services.newton import divided_difference_table, evaluate_newton
from app.utils.errors import ValidationError
from app.utils.math_helpers import classify_point, load_json, prepare_points


def build_chart_data(
    db: Session, dataset_id: int, x: float | None = None, allow_extrapolation: bool = False, samples: int = 220
) -> dict:
    dataset = get_dataset(db, dataset_id)
    records = dataset_to_records(dataset)
    xs, ys, _ = prepare_points(records, min_points=2)
    if samples < 20 or samples > 1000:
        raise ValidationError("samples must be between 20 and 1000.")

    x_min, x_max = float(xs[0]), float(xs[-1])
    grid_min, grid_max = x_min, x_max
    if x is not None:
        classification = classify_point(float(x), x_min, x_max)
        if classification == "extrapolation":
            if not allow_extrapolation:
                raise ValidationError(
                    f"Estimation point {x:g} is outside the measured range. Enable extrapolation to display it."
                )
            grid_min = min(grid_min, float(x))
            grid_max = max(grid_max, float(x))

    grid = np.linspace(grid_min, grid_max, samples)
    coefficients, _, _ = divided_difference_table(xs, ys)
    newton_values = [evaluate_newton(coefficients, xs, float(value))[0] for value in grid]
    lagrange_values = np.zeros_like(grid)
    for i in range(len(xs)):
        denominator, _, numerator_poly = lagrange_basis(xs, i)
        lagrange_values += float(ys[i]) * numerator_poly(grid) / denominator

    actual = [
        {
            "x": float(value),
            "level": float(level),
            "label": record.get("date_time") or f"Day {value:g}",
        }
        for value, level, record in zip(xs, ys, records)
    ]
    curves = [
        {
            "name": "Newton interpolation",
            "points": [
                {"x": float(grid_x), "level": float(value)} for grid_x, value in zip(grid, newton_values)
            ],
        },
        {
            "name": "Lagrange interpolation",
            "points": [
                {"x": float(grid_x), "level": float(value)} for grid_x, value in zip(grid, lagrange_values)
            ],
        },
    ]

    estimated_point = None
    if x is not None:
        newton_estimate = float(evaluate_newton(coefficients, xs, float(x))[0])
        lagrange_estimate = 0.0
        for i in range(len(xs)):
            denominator, _, numerator_poly = lagrange_basis(xs, i)
            lagrange_estimate += float(ys[i]) * numerator_poly(float(x)) / denominator
        estimated_point = {
            "x": float(x),
            "newton": newton_estimate,
            "lagrange": lagrange_estimate,
            "classification": classify_point(float(x), x_min, x_max),
        }

    comparison = (
        db.query(ComparisonResult)
        .filter(ComparisonResult.dataset_id == dataset_id)
        .order_by(ComparisonResult.created_at.desc(), ComparisonResult.id.desc())
        .first()
    )
    error_metrics: list[dict] = []
    actual_vs_predicted: list[dict] = []
    validation_strategy: str | None = None
    if comparison is not None:
        chart_data = load_json(comparison.chart_data_json, {})
        error_metrics = chart_data.get("errors", [])
        actual_vs_predicted = [
            {
                "x": float(row["x"]),
                "actual": float(row["actual"]),
                "newton_predicted": float(row["newton_predicted"]),
                "lagrange_predicted": float(row["lagrange_predicted"]),
                "newton_error": float(row["newton_error"]),
                "lagrange_error": float(row["lagrange_error"]),
            }
            for row in load_json(comparison.predictions_json, [])
        ]
        validation_strategy = chart_data.get("validation_strategy")

    return {
        "dataset_id": dataset.id,
        "dataset_name": dataset.name,
        "unit": dataset.unit,
        "actual": actual,
        "curves": curves,
        "estimated_point": estimated_point,
        "error_metrics": error_metrics,
        "actual_vs_predicted": actual_vs_predicted,
        "validation_strategy": validation_strategy,
    }
