import math
import time

import numpy as np

from app.config import COMPARISON_TOLERANCE, EFFICIENCY_REPETITIONS, MAX_VALIDATION_POINTS, MIN_COMPARISON_POINTS
from app.services.evaluation import (
    build_criteria_comparison,
    determine_accuracy_display,
    run_scaling_experiment,
    run_stability_experiment,
)
from app.services.incremental import run_efficiency_experiment
from app.services.lagrange import lagrange_interpolate
from app.services.newton import newton_interpolate
from app.utils.errors import ValidationError
from app.utils.math_helpers import (
    compute_error_metrics,
    format_number,
    prepare_points,
    tolerance_for,
)


def select_validation_indices(count: int, max_points: int) -> list[int]:
    interior = list(range(1, count - 1))
    if not interior:
        interior = list(range(count))
    if len(interior) <= max_points:
        return interior
    positions = np.linspace(0, len(interior) - 1, max_points)
    return sorted({interior[int(round(position))] for position in positions})


def determine_winner(newton_mae: float, lagrange_mae: float, tolerance: float) -> tuple[str, str, str]:
    effective = tolerance_for([newton_mae, lagrange_mae], base=tolerance)
    difference = abs(newton_mae - lagrange_mae)
    if difference <= effective:
        label = "Effectively equal accuracy"
        explanation = (
            "Both methods provide equivalent interpolation accuracy on this holdout validation. "
            f"Newton MAE ({format_number(newton_mae)}) and Lagrange MAE ({format_number(lagrange_mae)}) "
            f"differ by {format_number(difference)}, which is within the numerical tolerance "
            f"({format_number(effective)})."
        )
        return "tie", label, explanation

    winner = "newton" if newton_mae < lagrange_mae else "lagrange"
    lower = newton_mae if winner == "newton" else lagrange_mae
    higher = lagrange_mae if winner == "newton" else newton_mae
    advantage = 100.0 * (higher - lower) / higher if higher > 0 else 0.0
    label = f"{winner.capitalize()} — lowest validation MAE"
    explanation = (
        f"{winner.capitalize()} achieved the lowest holdout MAE ({format_number(lower)} versus "
        f"{format_number(higher)}, a {format_number(advantage)}% relative reduction). "
        "MSE and RMSE are reported as supporting metrics from the same holdout predictions. "
        "This result applies to this dataset and validation split only; it is not universally best for every dataset."
    )
    return winner, label, explanation


def accuracy_statement(winner: str, metrics: dict[str, dict[str, float]]) -> str:
    if winner == "tie":
        return "Both methods provide equivalent interpolation accuracy."
    if winner == "newton":
        return (
            f"Newton achieved the lowest validation MAE ({format_number(metrics['newton']['mae'])} versus "
            f"{format_number(metrics['lagrange']['mae'])} for Lagrange) on this dataset and holdout split."
        )
    return (
        f"Lagrange achieved the lowest validation MAE ({format_number(metrics['lagrange']['mae'])} versus "
        f"{format_number(metrics['newton']['mae'])} for Newton) on this dataset and holdout split."
    )


def build_evaluation_fields(
    metrics: dict[str, dict[str, float]],
    tolerance: float,
    execution_time_ms: dict[str, float],
    efficiency: dict,
    scaling: dict,
    accuracy_winner: str | None = None,
) -> dict:
    accuracy_display = determine_accuracy_display(metrics, tolerance)
    measured_accuracy_winner = accuracy_winner
    if measured_accuracy_winner is None:
        effective = tolerance_for([metrics["newton"]["mae"], metrics["lagrange"]["mae"]], base=tolerance)
        if abs(metrics["newton"]["mae"] - metrics["lagrange"]["mae"]) <= effective:
            measured_accuracy_winner = "tie"
        else:
            measured_accuracy_winner = "newton" if metrics["newton"]["mae"] < metrics["lagrange"]["mae"] else "lagrange"

    from app.services.evaluation import _project_verdict

    project_verdict = _project_verdict(
        scaling.get("rows", []),
        scaling.get("repetitions", efficiency.get("repetitions", 5)),
        bool(scaling.get("available")),
        accuracy_display=accuracy_display,
        accuracy_winner=measured_accuracy_winner,
        metrics=metrics,
        incremental_preference=efficiency.get("computationally_preferred_method", "unavailable"),
    )
    criteria = build_criteria_comparison(
        metrics,
        accuracy_display,
        execution_time_ms,
        efficiency,
        scaling,
        project_verdict=project_verdict,
    )
    stability = run_stability_experiment()
    return {
        "accuracy_display": accuracy_display,
        "criteria_comparison": criteria,
        "project_verdict": project_verdict,
        "scaling_experiment": scaling,
        "stability_experiment": stability,
        "final_conclusion": project_verdict["final_conclusion"],
    }


def mathematical_explanation(efficiency: dict, scaling: dict | None = None) -> str:
    increment = ""
    if efficiency["available"]:
        increment = (
            " For the incremental experiment, five measurements form the initial interpolant and the sixth is added. "
            "Newton reuses the existing divided-difference table and computes only the new trailing diagonal: "
            "f[x_i,...,x_k] = (f[x_{i+1},...,x_k] - f[x_i,...,x_{k-1}]) / (x_k - x_i). "
            f"That required {efficiency['methods']['newton']['divided_difference_calculations']['incremental']} new "
            "divided differences and one appended Newton term. Lagrange has no incremental coefficient update, so "
            f"all {efficiency['methods']['lagrange']['polynomial_reconstruction_operations']['incremental']} basis "
            "polynomials are rebuilt. Timings are medians over "
            f"{efficiency['repetitions']} interleaved repetitions on the same dataset and hardware."
        )
    scaling_note = ""
    if scaling and scaling.get("available"):
        sizes = ", ".join(str(row["initial_measurements"]) for row in scaling["rows"])
        largest = scaling["rows"][-1]
        scaling_note = (
            " The multi-size experiment repeated the same measurements at "
            f"{sizes} initial points, adding one observation in each case. Every reported time is a median over "
            f"{scaling['repetitions']} interleaved repetitions on the same dataset and hardware. At "
            f"{largest['initial_measurements']} points Newton reused "
            f"{largest['calculation_reuse']['newton']['reused']} divided differences and computed "
            f"{largest['calculation_reuse']['newton']['new']} new ones; Lagrange rebuilt "
            f"{largest['calculation_reuse']['lagrange']['new']} basis polynomials."
        )
    return (
        "Newton form: P(x) = f[x0] + sum_{k=1}^{n-1} f[x0,...,xk] * product_{j=0}^{k-1}(x - xj), with divided "
        "differences computed recursively from the table. Lagrange form: P(x) = sum_i yi * Li(x), where "
        "Li(x) = product_{j != i}(x - xj)/(xi - xj). For identical nodes and finite-precision arithmetic both forms "
        "represent the same interpolating polynomial. Accuracy is measured only by holdout errors: "
        "MAE = sum|actual - predicted|/n, MSE = sum(actual - predicted)^2/n, RMSE = sqrt(MSE). "
        "Computational preference is measured separately from the incremental update experiment, never from error values."
        + increment
        + scaling_note
    )


def compare_methods(
    records: list[dict],
    tolerance: float = COMPARISON_TOLERANCE,
    max_validation_points: int = MAX_VALIDATION_POINTS,
    efficiency_repetitions: int = EFFICIENCY_REPETITIONS,
) -> dict:
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValidationError("Tolerance must be a positive finite number.")
    if max_validation_points < 1 or max_validation_points > 50:
        raise ValidationError("max_validation_points must be between 1 and 50.")

    xs, ys, cleaned = prepare_points(records, min_points=MIN_COMPARISON_POINTS)
    indices = select_validation_indices(len(xs), max_validation_points)
    if not indices:
        raise ValidationError("No suitable interior validation points are available.")

    predictions: list[dict] = []
    newton_times: list[float] = []
    lagrange_times: list[float] = []

    for index in indices:
        held_out = cleaned[index]
        training = [record for j, record in enumerate(cleaned) if j != index]

        start = time.perf_counter()
        newton_result = newton_interpolate(
            training, held_out["time_position"], allow_extrapolation=True, tolerance=tolerance
        )
        newton_times.append((time.perf_counter() - start) * 1000.0)

        start = time.perf_counter()
        lagrange_result = lagrange_interpolate(
            training, held_out["time_position"], allow_extrapolation=True, tolerance=tolerance
        )
        lagrange_times.append((time.perf_counter() - start) * 1000.0)

        actual = float(held_out["level"])
        predictions.append(
            {
                "x": float(held_out["time_position"]),
                "date_time": held_out.get("date_time"),
                "actual": actual,
                "newton_predicted": float(newton_result["estimate"]),
                "lagrange_predicted": float(lagrange_result["estimate"]),
                "newton_error": actual - float(newton_result["estimate"]),
                "lagrange_error": actual - float(lagrange_result["estimate"]),
            }
        )

    actual_values = [row["actual"] for row in predictions]
    newton_predicted = [row["newton_predicted"] for row in predictions]
    lagrange_predicted = [row["lagrange_predicted"] for row in predictions]
    newton_metrics = compute_error_metrics(actual_values, newton_predicted)
    lagrange_metrics = compute_error_metrics(actual_values, lagrange_predicted)

    winner, winner_label, explanation = determine_winner(
        newton_metrics["mae"], lagrange_metrics["mae"], tolerance
    )

    probe_x = float(np.median(xs))
    full_newton = newton_interpolate(cleaned, probe_x, allow_extrapolation=False, tolerance=tolerance)
    full_lagrange = lagrange_interpolate(cleaned, probe_x, allow_extrapolation=False, tolerance=tolerance)
    method_difference = abs(full_newton["estimate"] - full_lagrange["estimate"])
    method_tolerance = tolerance_for(
        [abs(full_newton["estimate"]), abs(full_lagrange["estimate"])], base=max(tolerance, 1e-8)
    )
    if method_difference <= method_tolerance:
        equivalence_note = (
            f"On the complete dataset at x = {format_number(probe_x)}, Newton and Lagrange estimates agree "
            f"within {format_number(method_tolerance)} (difference {format_number(method_difference)}), "
            "confirming that both implement the same interpolating polynomial."
        )
    else:
        equivalence_note = (
            f"At x = {format_number(probe_x)}, the methods differ by {format_number(method_difference)}, "
            "larger than the numerical tolerance; review the dataset for ill-conditioning."
        )

    metrics = {
        "newton": {key: newton_metrics[key] for key in ("mae", "mse", "rmse")},
        "lagrange": {key: lagrange_metrics[key] for key in ("mae", "mse", "rmse")},
    }
    execution_time = {
        "newton_ms": float(np.mean(newton_times)),
        "lagrange_ms": float(np.mean(lagrange_times)),
        "newton_total_ms": float(np.sum(newton_times)),
        "lagrange_total_ms": float(np.sum(lagrange_times)),
    }
    efficiency = run_efficiency_experiment(cleaned, repetitions=efficiency_repetitions)
    scaling = run_scaling_experiment(cleaned, repetitions=efficiency_repetitions)
    evaluation_fields = build_evaluation_fields(metrics, tolerance, execution_time, efficiency, scaling, accuracy_winner=winner)
    statement = accuracy_statement(winner, metrics)
    math_explanation = mathematical_explanation(efficiency, scaling)
    newton_timings = efficiency["methods"]["newton"]["timings"]
    lagrange_timings = efficiency["methods"]["lagrange"]["timings"]
    chart_data = {
        "errors": [
            {"metric": "MAE", "newton": newton_metrics["mae"], "lagrange": lagrange_metrics["mae"]},
            {"metric": "MSE", "newton": newton_metrics["mse"], "lagrange": lagrange_metrics["mse"]},
            {"metric": "RMSE", "newton": newton_metrics["rmse"], "lagrange": lagrange_metrics["rmse"]},
        ],
        "efficiency_chart": [
            {
                "operation": "Initial construction",
                "newton": newton_timings["initial_construction_ms"],
                "lagrange": lagrange_timings["initial_construction_ms"],
            },
            {
                "operation": "Add measurement",
                "newton": newton_timings["add_measurement_ms"],
                "lagrange": lagrange_timings["add_measurement_ms"],
            },
            {
                "operation": "Update polynomial",
                "newton": newton_timings["update_polynomial_ms"],
                "lagrange": lagrange_timings["update_polynomial_ms"],
            },
        ],
        "efficiency": efficiency,
        "predictions": predictions,
        "explanation": explanation,
        "accuracy_statement": statement,
        "computational_statement": efficiency["computational_statement"],
        "winner_label": winner_label,
        "validation_strategy": "Leave-one-out holdout over interior measurements",
        "equivalence_note": equivalence_note,
        "math_explanation": math_explanation,
        "accuracy_display": evaluation_fields["accuracy_display"],
        "criteria_comparison": evaluation_fields["criteria_comparison"],
        "project_verdict": evaluation_fields["project_verdict"],
        "scaling_experiment": scaling,
        "scaling_charts": scaling["charts"],
        "stability_experiment": evaluation_fields["stability_experiment"],
        "final_conclusion": evaluation_fields["final_conclusion"],
    }

    return {
        "validation_points": [row["x"] for row in predictions],
        "validation_indices": indices,
        "predictions": predictions,
        "metrics": metrics,
        "execution_time_ms": execution_time,
        "winner": winner,
        "winner_label": winner_label,
        "explanation": explanation,
        "equivalence_note": equivalence_note,
        "tolerance": tolerance,
        "accuracy_winner": winner,
        "accuracy_statement": statement,
        "computationally_preferred_method": efficiency["computationally_preferred_method"],
        "computationally_preferred_label": efficiency["computationally_preferred_label"],
        "computational_statement": efficiency["computational_statement"],
        "computational_explanation": efficiency["computational_explanation"],
        "efficiency": efficiency,
        "math_explanation": math_explanation,
        "chart_data": chart_data,
        **evaluation_fields,
        "validation_strategy": "Leave-one-out holdout over interior measurements",
        "probe_x": probe_x,
        "full_estimates": {"newton": full_newton["estimate"], "lagrange": full_lagrange["estimate"]},
    }
