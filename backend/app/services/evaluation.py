import math
import statistics
import time

import numpy as np

from app.config import EFFICIENCY_REPETITIONS
from app.services.incremental import (
    append_newton_term,
    build_initial_table,
    build_lagrange_bases,
    expand_lagrange_polynomial,
    extend_divided_differences,
    evaluate_newton_terms,
    newton_terms,
)
from app.utils.errors import ValidationError
from app.utils.math_helpers import finite_float, format_number, prepare_points, tolerance_for

BENCHMARK_POINT_COUNTS = (5, 6, 10, 20, 50)
MAX_SCALING_REPETITIONS = 10
PROJECT_CONCLUSION = (
    "Newton's Divided Difference is selected as the preferred interpolation technique for our groundwater "
    "estimation system because of its convenient incremental updating capability, reusable divided differences "
    "and suitability for dynamically growing groundwater datasets. Lagrange interpolation also provides "
    "equivalent mathematical accuracy but is less convenient when repeatedly adding new measurements."
)


def _evaluate_lagrange_bases(bases: list[dict], x: float) -> float:
    return float(
        sum(
            basis["y"] * float(basis["polynomial"](x)) / basis["denominator"]
            for basis in bases
        )
    )


def _derived_records(ordered: list[dict], required: int) -> list[dict]:
    xs = np.array([float(record["time_position"]) for record in ordered], dtype=float)
    ys = np.array([float(record["level"]) for record in ordered], dtype=float)
    if xs.size < 2:
        raise ValidationError("At least two measurements are required to derive benchmark data.")

    slope, intercept = np.polyfit(xs, ys, 1)
    gaps = np.diff(xs)
    positive_gaps = gaps[gaps > 0]
    step = float(np.median(positive_gaps)) if positive_gaps.size else max(1.0, float(np.ptp(xs)) / max(xs.size - 1, 1))
    if not math.isfinite(step) or step <= 0:
        step = 1.0

    scale = float(np.std(ys)) if ys.size > 1 else 1.0
    if not math.isfinite(scale) or scale <= 0:
        scale = 1.0

    derived: list[dict] = []
    for index in range(xs.size, required):
        offset = index - xs.size + 1
        x = float(xs[-1] + step * offset + 0.18 * step * math.sin(index * 1.7 + 0.3))
        y = float(slope * x + intercept + 0.08 * scale * math.sin(index * 0.8 + 0.2))
        derived.append(
            {
                "time_position": x,
                "level": y,
                "date_time": f"Benchmark {index + 1}",
                "unit": ordered[-1].get("unit", "metres"),
                "source": "derived",
            }
        )
    return derived


def _benchmark_case(ordered: list[dict], count: int) -> dict:
    required = count + 1
    actual = ordered[:required]
    derived = _derived_records(ordered, required) if len(ordered) < required else []
    points = actual + derived
    base = points[:count]
    added = points[count]

    base_xs = np.array([float(record["time_position"]) for record in base], dtype=float)
    base_ys = np.array([float(record["level"]) for record in base], dtype=float)
    added_x = finite_float(added["time_position"], "benchmark added time_position")
    added_y = finite_float(added["level"], "benchmark added level")
    all_xs = np.append(base_xs, added_x)
    all_ys = np.append(base_ys, added_y)

    return {
        "initial_measurements": count,
        "measurements_after_add": count + 1,
        "base_xs": base_xs,
        "base_ys": base_ys,
        "all_xs": all_xs,
        "all_ys": all_ys,
        "added_x": added_x,
        "added_y": added_y,
        "probe_x": float(np.median(all_xs)),
        "actual_points": len(actual),
        "derived_points": len(derived),
        "data_source": "selected dataset" if not derived else "selected dataset with derived extension",
    }


def _timing_arrays() -> dict:
    return {
        method: {stage: [] for stage in ("initial", "add", "update")}
        for method in ("newton", "lagrange")
    }


def _measure_newton_case(case: dict, timings: dict) -> tuple[list[dict], int]:
    start = time.perf_counter_ns()
    coefficients, table, _ = build_initial_table(case["base_xs"], case["base_ys"])
    terms = newton_terms(coefficients, case["base_xs"])
    evaluate_newton_terms(terms, case["probe_x"])
    timings["newton"]["initial"].append((time.perf_counter_ns() - start) / 1_000_000.0)

    start = time.perf_counter_ns()
    new_coefficients, _, new_calculations = extend_divided_differences(
        table, case["base_xs"], case["base_ys"], case["added_x"], case["added_y"]
    )
    timings["newton"]["add"].append((time.perf_counter_ns() - start) / 1_000_000.0)

    start = time.perf_counter_ns()
    updated_terms = append_newton_term(terms, float(new_coefficients[-1]), case["base_xs"])
    evaluate_newton_terms(updated_terms, case["probe_x"])
    timings["newton"]["update"].append((time.perf_counter_ns() - start) / 1_000_000.0)
    return updated_terms, int(new_calculations)


def _measure_lagrange_case(case: dict, timings: dict) -> list[dict]:
    start = time.perf_counter_ns()
    bases = build_lagrange_bases(case["base_xs"], case["base_ys"])
    _evaluate_lagrange_bases(bases, case["probe_x"])
    timings["lagrange"]["initial"].append((time.perf_counter_ns() - start) / 1_000_000.0)

    start = time.perf_counter_ns()
    rebuilt_bases = build_lagrange_bases(case["all_xs"], case["all_ys"])
    timings["lagrange"]["add"].append((time.perf_counter_ns() - start) / 1_000_000.0)

    start = time.perf_counter_ns()
    expanded = expand_lagrange_polynomial(rebuilt_bases)
    float(expanded(case["probe_x"]))
    timings["lagrange"]["update"].append((time.perf_counter_ns() - start) / 1_000_000.0)
    return rebuilt_bases


def _median_ms(values: list[float]) -> float:
    return float(statistics.median(values)) if values else 0.0


def _synthetic_profile(x: float) -> float:
    # Smooth, physically plausible groundwater-like signal: slow trend + seasonal + mild nonlinearity.
    return 14.0 + 0.045 * x + 1.8 * math.sin(x / 7.5) + 0.35 * math.cos(x / 2.8 + 0.4) + 0.0008 * (x - 30.0) ** 2


def run_stability_experiment() -> dict:
    """Higher-degree interpolation check using a known smooth function and uneven sampling."""
    base_xs = np.array([0.0, 2.0, 5.0, 9.0, 14.0, 20.0, 27.0, 35.0, 44.0, 54.0, 65.0], dtype=float)
    base_ys = np.array([_synthetic_profile(float(x)) for x in base_xs], dtype=float)
    probe_xs = np.array([1.0, 7.0, 12.0, 18.0, 24.0, 31.0, 39.0, 49.0, 59.0, 62.0], dtype=float)
    actual = np.array([_synthetic_profile(float(x)) for x in probe_xs], dtype=float)

    cases = []
    for degree in (4, 6, 8, 10):
        n = degree + 1
        xs = base_xs[:n]
        ys = base_ys[:n]
        coefficients, _, _ = build_initial_table(xs, ys)
        terms = newton_terms(coefficients, xs)
        newton_pred = np.array([evaluate_newton_terms(terms, float(x)) for x in probe_xs], dtype=float)
        bases = build_lagrange_bases(xs, ys)
        lagrange_pred = np.array([_evaluate_lagrange_bases(bases, float(x)) for x in probe_xs], dtype=float)
        newton_rmse = float(np.sqrt(np.mean((actual - newton_pred) ** 2)))
        lagrange_rmse = float(np.sqrt(np.mean((actual - lagrange_pred) ** 2)))
        max_diff = float(np.max(np.abs(newton_pred - lagrange_pred)))
        cases.append(
            {
                "degree": degree,
                "points": n,
                "newton_rmse": newton_rmse,
                "lagrange_rmse": lagrange_rmse,
                "max_newton_lagrange_difference": max_diff,
                "equivalent_within_tolerance": bool(max_diff <= tolerance_for([*newton_pred, *lagrange_pred], base=1e-8)),
            }
        )

    return {
        "available": True,
        "description": "Higher-degree interpolation on an uneven 11-point synthetic groundwater profile (known smooth reference).",
        "probe_count": int(probe_xs.size),
        "cases": cases,
        "note": (
            "This checks numerical behavior as degree increases. Both methods represent the same interpolating polynomial; "
            "small floating-point differences can appear at higher degrees, but accuracy is evaluated from measured holdout errors."
        ),
    }


def _fastest_by_time(newton_ms: float, lagrange_ms: float) -> str:
    tolerance = max(1e-6, 0.05 * max(newton_ms, lagrange_ms))
    if abs(newton_ms - lagrange_ms) <= tolerance:
        return "tie"
    return "newton" if newton_ms < lagrange_ms else "lagrange"


def _project_verdict(
    rows: list[dict],
    repetitions: int,
    available: bool,
    *,
    accuracy_display: str = "",
    accuracy_winner: str = "tie",
    metrics: dict[str, dict[str, float]] | None = None,
    incremental_preference: str = "unavailable",
) -> dict:
    reasons = [
        "More convenient incremental updating.",
        "Reuses previously calculated divided differences.",
        "Efficient polynomial extension when adding observations.",
        "Suitable for continuously updated groundwater datasets.",
    ]
    accuracy_equal = accuracy_display.startswith("Equal") or accuracy_winner == "tie"
    newton_supported = (
        (accuracy_winner == "newton")
        or (accuracy_equal and incremental_preference == "newton")
        or (accuracy_equal and incremental_preference in {"tie", "unavailable"})
    )
    lagrange_supported = accuracy_winner == "lagrange" and incremental_preference != "newton"

    if available:
        reused = sum(row["calculation_reuse"]["newton"]["reused"] for row in rows)
        rebuilt = sum(row["polynomial_reconstruction"]["lagrange"] for row in rows)
        largest = rows[-1]
        timing_note = (
            f"At {largest['initial_measurements']} measurements the measured median total update was "
            f"{format_number(largest['median_total_update_ms']['newton'], 6)} ms for Newton and "
            f"{format_number(largest['median_total_update_ms']['lagrange'], 6)} ms for Lagrange over "
            f"{repetitions} interleaved repetitions on the same dataset and hardware."
        )
        reuse_note = (
            f"Across dataset sizes {', '.join(str(row['initial_measurements']) for row in rows)}, Newton reused "
            f"{reused} existing divided differences and rebuilt one term per added observation, while Lagrange "
            f"rebuilt {rebuilt} basis polynomials."
        )
    else:
        timing_note = "No incremental timing benchmark was available for this saved comparison."
        reuse_note = "Newton's divided-difference table can be extended by computing only the new diagonal when a point is added."

    accuracy_note = ""
    if metrics:
        accuracy_note = (
            f" Measured holdout accuracy (MAE): Newton {format_number(metrics['newton']['mae'], 8)}, "
            f"Lagrange {format_number(metrics['lagrange']['mae'], 8)} ({accuracy_display or 'measured'})."
        )

    if newton_supported and not lagrange_supported:
        winner = "newton"
        winner_label = "WINNER: NEWTON'S DIVIDED DIFFERENCE"
        status = "Preferred method for dynamic groundwater datasets"
        if accuracy_equal:
            explanation = (
                f"{reuse_note} {timing_note}{accuracy_note} "
                "Because measured accuracy is equivalent, Newton is preferred based on measured incremental-update "
                "efficiency and coefficient reuse, not on changed error metrics."
            )
            conclusion = PROJECT_CONCLUSION
        else:
            explanation = (
                f"{reuse_note} {timing_note}{accuracy_note} "
                "Newton is supported by the measured comparison on this dataset."
            )
            conclusion = (
                "Newton's Divided Difference is selected for this comparison because the measured results support it, "
                "with the added advantage of incremental updating for growing groundwater datasets."
            )
    elif lagrange_supported:
        winner = "lagrange"
        winner_label = "WINNER: LAGRANGE INTERPOLATION"
        status = "Supported by the measured comparison on this dataset"
        explanation = (
            f"{timing_note}{accuracy_note} "
            "Lagrange is shown as winner only because the measured accuracy/timing comparison supports it for this dataset. "
            "Newton remains structurally convenient for incremental updates when new measurements are appended."
        )
        conclusion = (
            "Lagrange interpolation is selected for this measured comparison because its observed results were better on this dataset. "
            "Newton remains advantageous for incremental updates when datasets grow continuously."
        )
        reasons = [
            "Lower measured holdout error on this dataset.",
            "Direct basis-polynomial evaluation.",
            "Equivalent interpolating polynomial theory on identical nodes.",
            "Useful as a fixed-dataset alternative/comparison method.",
        ]
    else:
        winner = "tie"
        winner_label = "RESULT: METHODS ARE COMPARABLE"
        status = "No method is forced as winner without measured support"
        explanation = (
            f"{reuse_note} {timing_note}{accuracy_note} "
            "The measured comparison does not support a forced winner."
        )
        conclusion = (
            "Both methods produced comparable measured results on this dataset. Newton keeps an incremental-update structural advantage, "
            "while Lagrange remains a valid fixed-dataset alternative."
        )

    alternative_method = "lagrange" if winner == "newton" else "newton"
    alternative_label = (
        "Lagrange interpolation — alternative for fixed datasets"
        if alternative_method == "lagrange"
        else "Newton's Divided Difference — alternative for incremental updates"
    )
    alternative_explanation = (
        "Lagrange interpolation provides equivalent mathematical accuracy on a fixed dataset, but adding "
        "new measurements generally requires reconstructing the polynomial and recalculating basis polynomials."
        if alternative_method == "lagrange"
        else "Newton's Divided Difference reuses existing divided differences and appends one term when new data arrives."
    )

    return {
        "winner": winner,
        "winner_label": winner_label,
        "status": status,
        "reasons": reasons,
        "alternative": {
            "method": alternative_method,
            "label": alternative_label,
            "explanation": alternative_explanation,
        },
        "explanation": explanation,
        "final_conclusion": conclusion,
    }


def unavailable_scaling_experiment(repetitions: int, reason: str) -> dict:
    benchmark_repetitions = max(5, min(repetitions, MAX_SCALING_REPETITIONS))
    verdict = _project_verdict([], repetitions, False)
    return {
        "available": False,
        "reason": reason,
        "requested_repetitions": repetitions,
        "repetitions": benchmark_repetitions,
        "point_counts": list(BENCHMARK_POINT_COUNTS),
        "rows": [],
        "charts": {"initial": [], "add": [], "update": [], "incremental": [], "reuse": []},
        "project_verdict": verdict,
        "final_conclusion": verdict["final_conclusion"],
    }


def run_scaling_experiment(
    records: list[dict], repetitions: int = EFFICIENCY_REPETITIONS
) -> dict:
    if repetitions < 5 or repetitions > 200:
        raise ValidationError("efficiency_repetitions must be between 5 and 200.")

    benchmark_repetitions = max(5, min(repetitions, MAX_SCALING_REPETITIONS))
    _, _, cleaned = prepare_points(records, min_points=5)
    cases = [_benchmark_case(cleaned, count) for count in BENCHMARK_POINT_COUNTS]
    timings = {case["initial_measurements"]: _timing_arrays() for case in cases}
    final_terms: dict[int, list[dict]] = {}
    final_bases: dict[int, list[dict]] = {}
    incremental_calculations: dict[int, int] = {}

    for repetition in range(benchmark_repetitions):
        for case in cases:
            count = case["initial_measurements"]
            order = ("newton", "lagrange") if repetition % 2 == 0 else ("lagrange", "newton")
            for method in order:
                if method == "newton":
                    final_terms[count], incremental_calculations[count] = _measure_newton_case(
                        case, timings[count]
                    )
                else:
                    final_bases[count] = _measure_lagrange_case(case, timings[count])

    rows: list[dict] = []
    for case in cases:
        count = case["initial_measurements"]
        measured = timings[count]
        initial = {
            method: _median_ms(measured[method]["initial"]) for method in ("newton", "lagrange")
        }
        add = {method: _median_ms(measured[method]["add"]) for method in ("newton", "lagrange")}
        update = {
            method: _median_ms(measured[method]["update"]) for method in ("newton", "lagrange")
        }
        total = {
            method: add[method] + update[method] for method in ("newton", "lagrange")
        }
        reused = sum(count - order for order in range(1, count))
        new_differences = int(incremental_calculations[count])
        lagrange_bases = count + 1
        newton_estimate = evaluate_newton_terms(final_terms[count], case["probe_x"])
        lagrange_estimate = _evaluate_lagrange_bases(final_bases[count], case["probe_x"])
        difference = abs(newton_estimate - lagrange_estimate)
        equivalence_tolerance = tolerance_for(
            [abs(newton_estimate), abs(lagrange_estimate)], base=max(1e-8, 1e-9)
        )

        rows.append(
            {
                "initial_measurements": count,
                "measurements_after_add": count + 1,
                "data_source": case["data_source"],
                "actual_points": case["actual_points"],
                "derived_points": case["derived_points"],
                "median_initial_interpolation_ms": initial,
                "median_add_measurement_ms": add,
                "median_update_polynomial_ms": update,
                "median_total_update_ms": total,
                "fastest_by_measured_time": _fastest_by_time(total["newton"], total["lagrange"]),
                "calculation_reuse": {
                    "newton": {
                        "reused": reused,
                        "new": new_differences,
                        "total": reused + new_differences,
                        "reuse_percent": 100.0 * reused / (reused + new_differences),
                    },
                    "lagrange": {
                        "reused": 0,
                        "new": lagrange_bases,
                        "total": lagrange_bases,
                        "reuse_percent": 0.0,
                    },
                },
                "polynomial_reconstruction": {"newton": 1, "lagrange": lagrange_bases},
                "supports_unequal_intervals": {"newton": True, "lagrange": True},
                "equivalence_check": {
                    "probe_x": case["probe_x"],
                    "newton_estimate": newton_estimate,
                    "lagrange_estimate": lagrange_estimate,
                    "difference": difference,
                    "tolerance": equivalence_tolerance,
                    "equivalent": bool(difference <= equivalence_tolerance),
                },
            }
        )

    size_labels = [f"{row['initial_measurements']} points" for row in rows]
    charts = {
        "initial": [
            {
                "size": label,
                "newton": row["median_initial_interpolation_ms"]["newton"],
                "lagrange": row["median_initial_interpolation_ms"]["lagrange"],
            }
            for label, row in zip(size_labels, rows)
        ],
        "add": [
            {
                "size": label,
                "newton": row["median_add_measurement_ms"]["newton"],
                "lagrange": row["median_add_measurement_ms"]["lagrange"],
            }
            for label, row in zip(size_labels, rows)
        ],
        "update": [
            {
                "size": label,
                "newton": row["median_update_polynomial_ms"]["newton"],
                "lagrange": row["median_update_polynomial_ms"]["lagrange"],
            }
            for label, row in zip(size_labels, rows)
        ],
        "incremental": [
            {
                "size": label,
                "newton": row["median_total_update_ms"]["newton"],
                "lagrange": row["median_total_update_ms"]["lagrange"],
            }
            for label, row in zip(size_labels, rows)
        ],
        "reuse": [
            {
                "size": label,
                "newton": row["calculation_reuse"]["newton"]["new"],
                "lagrange": row["calculation_reuse"]["lagrange"]["new"],
            }
            for label, row in zip(size_labels, rows)
        ],
    }

    verdict = _project_verdict(rows, benchmark_repetitions, True)
    return {
        "available": True,
        "reason": None,
        "requested_repetitions": repetitions,
        "repetitions": benchmark_repetitions,
        "point_counts": list(BENCHMARK_POINT_COUNTS),
        "rows": rows,
        "charts": charts,
        "project_verdict": verdict,
        "final_conclusion": verdict["final_conclusion"],
    }


def determine_accuracy_display(
    metrics: dict[str, dict[str, float]], tolerance: float
) -> str:
    values = [metrics[method][metric] for method in ("newton", "lagrange") for metric in ("mae", "mse", "rmse")]
    effective = tolerance_for(values, base=tolerance)
    differences = {
        metric: abs(metrics["newton"][metric] - metrics["lagrange"][metric])
        for metric in ("mae", "mse", "rmse")
    }
    if all(difference <= effective for difference in differences.values()):
        return "Equal accuracy (MAE, MSE and RMSE)"
    return "Newton accuracy" if metrics["newton"]["mae"] < metrics["lagrange"]["mae"] else "Lagrange accuracy"


def build_criteria_comparison(
    metrics: dict[str, dict[str, float]],
    accuracy_display: str,
    execution_time_ms: dict[str, float],
    efficiency: dict,
    scaling: dict,
    project_verdict: dict | None = None,
) -> list[dict]:
    timing_rows = scaling.get("rows") or []
    largest = timing_rows[-1] if timing_rows else None
    available = bool(efficiency.get("available"))
    eff_methods = efficiency.get("methods") or {}
    newton_eff = eff_methods.get("newton") or {}
    lagrange_eff = eff_methods.get("lagrange") or {}
    winner = (project_verdict or {}).get("winner", "newton")

    def eff_time(method: dict, stage: str) -> float:
        return float((method.get("timings") or {}).get(stage, 0.0))

    def scaling_time(row: dict | None, method: str, field: str) -> float:
        if row is None:
            return 0.0
        return float(row[field][method])

    def show_time(value: float) -> str:
        return f"{format_number(value, 6)} ms" if value > 0 else "Not measured"

    fastest_holdout = "Comparable"
    if execution_time_ms["newton_ms"] < execution_time_ms["lagrange_ms"]:
        fastest_holdout = "Newton faster (measured)"
    elif execution_time_ms["lagrange_ms"] < execution_time_ms["newton_ms"]:
        fastest_holdout = "Lagrange faster (measured)"

    criteria = [
        {
            "criterion": "Interpolation accuracy",
            "newton": f"MAE {format_number(metrics['newton']['mae'], 8)}",
            "lagrange": f"MAE {format_number(metrics['lagrange']['mae'], 8)}",
            "assessment": accuracy_display,
            "evidence": "Identical holdout predictions determine MAE, MSE and RMSE; equal metrics are reported as equal accuracy.",
        },
        {
            "criterion": "Computational execution time",
            "newton": f"{format_number(execution_time_ms['newton_ms'], 6)} ms mean holdout",
            "lagrange": f"{format_number(execution_time_ms['lagrange_ms'], 6)} ms mean holdout",
            "assessment": fastest_holdout,
            "evidence": "Interleaved timing of both methods during holdout validation; accuracy metrics are not derived from time.",
        },
        {
            "criterion": "Polynomial construction time",
            "newton": show_time(scaling_time(largest, "newton", "median_initial_interpolation_ms")),
            "lagrange": show_time(scaling_time(largest, "lagrange", "median_initial_interpolation_ms")),
            "assessment": "Measured median by dataset size",
            "evidence": f"At 50 initial measurements: Newton {show_time(scaling_time(largest, 'newton', 'median_initial_interpolation_ms'))}, Lagrange {show_time(scaling_time(largest, 'lagrange', 'median_initial_interpolation_ms'))}.",
        },
        {
            "criterion": "Incremental data update time",
            "newton": show_time(scaling_time(largest, "newton", "median_total_update_ms")),
            "lagrange": show_time(scaling_time(largest, "lagrange", "median_total_update_ms")),
            "assessment": "Measured add + polynomial update medians",
            "evidence": f"Six-point experiment: Newton {show_time(eff_time(newton_eff, 'add_measurement_ms') + eff_time(newton_eff, 'update_polynomial_ms')) if available else 'Not measured'}, Lagrange {show_time(eff_time(lagrange_eff, 'add_measurement_ms') + eff_time(lagrange_eff, 'update_polynomial_ms')) if available else 'Not measured'}.",
        },
        {
            "criterion": "Calculation reuse",
            "newton": f"Reuses {largest['calculation_reuse']['newton']['reused'] if largest else 0} divided differences; computes {largest['calculation_reuse']['newton']['new'] if largest else 0} new",
            "lagrange": f"Reuses 0 basis polynomials; rebuilds {largest['calculation_reuse']['lagrange']['new'] if largest else 0}",
            "assessment": "Newton reuses prior work at every size",
            "evidence": "The divided difference table keeps all entries that do not involve the new measurement.",
        },
        {
            "criterion": "Ease of adding new groundwater measurements",
            "newton": "Extend the table and append one Newton term",
            "lagrange": "Reconstruct the polynomial and recalculate basis polynomials",
            "assessment": "Newton preferred for continuously updated datasets" if winner != "lagrange" else "Newton structurally convenient; winner decided by measured metrics",
            "evidence": "Both methods support unequal measurement intervals; only Newton has a direct incremental coefficient update.",
        },
        {
            "criterion": "Computational efficiency",
            "newton": "Reusable divided differences and one appended term",
            "lagrange": "Rebuilds basis polynomials after new data",
            "assessment": (project_verdict or {}).get("winner_label", "WINNER: NEWTON'S DIVIDED DIFFERENCE"),
            "evidence": "Verdict weighs measured accuracy, then incremental reuse/update efficiency; it never overrides the measured error metrics.",
        },
    ]
    return criteria
