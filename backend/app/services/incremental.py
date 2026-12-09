import statistics
import time

import numpy as np

from app.config import EFFICIENCY_REPETITIONS
from app.services.lagrange import lagrange_basis
from app.services.newton import divided_difference_table
from app.utils.errors import ValidationError
from app.utils.math_helpers import duplicate_tolerance, finite_float, tolerance_for


def extend_divided_differences(
    table: list[list[float | None]],
    xs: np.ndarray,
    ys: np.ndarray,
    new_x: float,
    new_y: float,
) -> tuple[np.ndarray, list[list[float | None]], int]:
    """Extend an existing divided-difference table with one new point.

    Every divided difference that does not involve the new point is reused.
    Only the new trailing diagonal (n entries for n existing points) is computed.
    """
    n = len(xs)
    if n < 2 or len(table) != n or any(len(row) != n for row in table):
        raise ValidationError("The existing divided-difference table is incompatible with the supplied points.")

    x_new = finite_float(new_x, "new time_position")
    y_new = finite_float(new_y, "new level")
    tolerance = duplicate_tolerance(list(xs) + [x_new])
    if any(abs(x_new - float(value)) <= tolerance for value in xs):
        raise ValidationError(f"Duplicate time position {x_new:g}; the new measurement must have a unique time.")

    extended: list[list[float | None]] = [[None] * (n + 1) for _ in range(n + 1)]
    for i in range(n):
        for order in range(n - i):
            extended[i][order] = float(table[i][order])
    extended[n][0] = y_new

    for order in range(1, n + 1):
        i = n - order
        if order == 1:
            left = y_new
        else:
            left = extended[i + 1][order - 1]
        right = extended[i][order - 1]
        denominator = x_new - float(xs[i])
        if abs(denominator) < 1e-15:
            raise ValidationError("Divided difference denominator is zero; check for duplicate time positions.")
        extended[i][order] = (float(left) - float(right)) / denominator

    coefficients = np.array([float(extended[0][order]) for order in range(n + 1)], dtype=float)
    return coefficients, extended, n


def build_initial_table(xs: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, list[list[float | None]], int]:
    coefficients, table, _ = divided_difference_table(xs, ys)
    calculations = sum(len(xs) - order for order in range(1, len(xs)))
    return coefficients, table, calculations


def newton_terms(coefficients: np.ndarray, xs: np.ndarray) -> list[dict]:
    return [
        {
            "coefficient": float(coefficient),
            "factors": [float(value) for value in xs[:order]],
        }
        for order, coefficient in enumerate(coefficients)
    ]


def append_newton_term(terms: list[dict], coefficient: float, previous_xs: np.ndarray) -> list[dict]:
    updated = list(terms)
    updated.append(
        {
            "coefficient": float(coefficient),
            "factors": [float(value) for value in previous_xs],
        }
    )
    return updated


def build_lagrange_bases(xs: np.ndarray, ys: np.ndarray) -> list[dict]:
    bases: list[dict] = []
    for index in range(len(xs)):
        denominator, numerator_coefficients, polynomial = lagrange_basis(xs, index)
        bases.append(
            {
                "index": index,
                "denominator": float(denominator),
                "numerator_coefficients": [float(value) for value in numerator_coefficients],
                "polynomial": polynomial,
                "y": float(ys[index]),
            }
        )
    return bases


def expand_lagrange_polynomial(bases: list[dict]) -> np.polynomial.Polynomial:
    expanded = np.polynomial.Polynomial([0.0])
    for basis in bases:
        expanded = expanded + (basis["polynomial"] / basis["denominator"]) * basis["y"]
    return expanded


def evaluate_newton_terms(terms: list[dict], x: float) -> float:
    total = 0.0
    for term in terms:
        factor = 1.0
        for root in term["factors"]:
            factor *= x - root
        total += term["coefficient"] * factor
    return float(total)


def _median(values: list[float]) -> float:
    return float(statistics.median(values))


def _preference(newton_ms: float, lagrange_ms: float) -> tuple[str, str, str]:
    tolerance = max(1e-6, 0.05 * max(newton_ms, lagrange_ms))
    difference = abs(newton_ms - lagrange_ms)
    if difference <= tolerance:
        return (
            "tie",
            "Comparable incremental performance",
            (
                "Measured median incremental update times for Newton and Lagrange are within 5% of each other, "
                "so neither method is computationally preferred on this dataset and hardware. "
                f"Newton: {newton_ms:.6f} ms; Lagrange: {lagrange_ms:.6f} ms."
            ),
        )
    if newton_ms < lagrange_ms:
        return (
            "newton",
            "Newton — computationally preferred",
            (
                "Newton's Divided Difference is the preferred method for this application because it supports "
                "convenient incremental updates when new groundwater measurements are added. "
                f"Measured median incremental update was {newton_ms:.6f} ms for Newton versus "
                f"{lagrange_ms:.6f} ms for Lagrange on the same dataset and hardware."
            ),
        )
    return (
        "lagrange",
        "Lagrange — computationally preferred",
        (
            "Lagrange was faster in this measured incremental update experiment "
            f"({lagrange_ms:.6f} ms versus {newton_ms:.6f} ms median). The verdict reflects only this dataset, "
            "implementation, and hardware."
        ),
    )


def computational_statement(preferred: str) -> str:
    if preferred == "newton":
        return (
            "Newton's Divided Difference is the preferred method for this application because it supports "
            "convenient incremental updates when new groundwater measurements are added."
        )
    if preferred == "lagrange":
        return "Lagrange reconstruction was faster in this measured incremental update experiment."
    return "Both methods are computationally comparable for this incremental update experiment."


def unavailable_experiment(repetitions: int, reason: str) -> dict:
    neutral = {
        "timings": {
            "initial_construction_ms": 0.0,
            "add_measurement_ms": 0.0,
            "update_polynomial_ms": 0.0,
        },
        "divided_difference_calculations": {"initial": 0, "incremental": 0, "total": 0},
        "polynomial_reconstruction_operations": {"initial": 0, "incremental": 0, "total": 0},
    }
    return {
        "available": False,
        "reason": reason,
        "base_point_count": 0,
        "added_point": None,
        "repetitions": repetitions,
        "methods": {"newton": neutral, "lagrange": neutral},
        "median_total_update_ms": {"newton": 0.0, "lagrange": 0.0},
        "computationally_preferred_method": "unavailable",
        "computationally_preferred_label": "Incremental experiment unavailable",
        "computational_statement": computational_statement("unavailable"),
        "computational_explanation": reason,
        "equivalence_check": None,
    }


def run_efficiency_experiment(records: list[dict], repetitions: int = EFFICIENCY_REPETITIONS) -> dict:
    if repetitions < 5 or repetitions > 200:
        raise ValidationError("efficiency_repetitions must be between 5 and 200.")

    if len(records) < 6:
        return unavailable_experiment(
            repetitions,
            "At least six distinct measurements are required for the incremental experiment: five initial points plus one added point.",
        )

    ordered = sorted(records, key=lambda item: float(item["time_position"]))
    base = ordered[:5]
    added = ordered[5]
    base_xs = np.array([float(item["time_position"]) for item in base], dtype=float)
    base_ys = np.array([float(item["level"]) for item in base], dtype=float)
    added_x = finite_float(added["time_position"], "new time_position")
    added_y = finite_float(added["level"], "new level")
    all_xs = np.append(base_xs, added_x)
    all_ys = np.append(base_ys, added_y)

    newton_initial: list[float] = []
    lagrange_initial: list[float] = []
    newton_add: list[float] = []
    lagrange_add: list[float] = []
    newton_update: list[float] = []
    lagrange_update: list[float] = []

    final_newton_terms: list[dict] = []
    final_lagrange_bases: list[dict] = []

    for _ in range(repetitions):
        start = time.perf_counter_ns()
        coefficients, table, _ = build_initial_table(base_xs, base_ys)
        newton_initial.append((time.perf_counter_ns() - start) / 1_000_000.0)

        start = time.perf_counter_ns()
        initial_bases = build_lagrange_bases(base_xs, base_ys)
        lagrange_initial.append((time.perf_counter_ns() - start) / 1_000_000.0)

        base_terms = newton_terms(coefficients, base_xs)

        start = time.perf_counter_ns()
        new_coefficients, extended_table, new_calculations = extend_divided_differences(
            table, base_xs, base_ys, added_x, added_y
        )
        newton_add.append((time.perf_counter_ns() - start) / 1_000_000.0)

        start = time.perf_counter_ns()
        rebuilt_bases = build_lagrange_bases(all_xs, all_ys)
        lagrange_add.append((time.perf_counter_ns() - start) / 1_000_000.0)

        start = time.perf_counter_ns()
        final_newton_terms = append_newton_term(base_terms, float(new_coefficients[-1]), base_xs)
        newton_update.append((time.perf_counter_ns() - start) / 1_000_000.0)

        start = time.perf_counter_ns()
        final_lagrange_bases = rebuilt_bases
        expand_lagrange_polynomial(rebuilt_bases)
        lagrange_update.append((time.perf_counter_ns() - start) / 1_000_000.0)

    probe_x = float(np.median(all_xs))
    newton_estimate = evaluate_newton_terms(final_newton_terms, probe_x)
    lagrange_estimate = sum(
        basis["y"] * float(basis["polynomial"](probe_x)) / basis["denominator"] for basis in final_lagrange_bases
    )
    difference = abs(newton_estimate - lagrange_estimate)
    probe_tolerance = tolerance_for([abs(newton_estimate), abs(lagrange_estimate)], base=max(1e-8, 1e-9))

    newton_totals = _median(newton_add) + _median(newton_update)
    lagrange_totals = _median(lagrange_add) + _median(lagrange_update)
    preferred, label, explanation = _preference(newton_totals, lagrange_totals)

    return {
        "available": True,
        "reason": None,
        "base_point_count": len(base),
        "added_point": {
            "x": added_x,
            "level": added_y,
            "date_time": added.get("date_time"),
        },
        "repetitions": repetitions,
        "methods": {
            "newton": {
                "timings": {
                    "initial_construction_ms": _median(newton_initial),
                    "add_measurement_ms": _median(newton_add),
                    "update_polynomial_ms": _median(newton_update),
                },
                "divided_difference_calculations": {
                    "initial": sum(len(base_xs) - order for order in range(1, len(base_xs))),
                    "incremental": new_calculations,
                    "total": sum(len(base_xs) - order for order in range(1, len(base_xs))) + new_calculations,
                },
                "polynomial_reconstruction_operations": {
                    "initial": len(base_xs),
                    "incremental": 1,
                    "total": len(base_xs) + 1,
                },
            },
            "lagrange": {
                "timings": {
                    "initial_construction_ms": _median(lagrange_initial),
                    "add_measurement_ms": _median(lagrange_add),
                    "update_polynomial_ms": _median(lagrange_update),
                },
                "divided_difference_calculations": {"initial": 0, "incremental": 0, "total": 0},
                "polynomial_reconstruction_operations": {
                    "initial": len(base_xs),
                    "incremental": len(all_xs),
                    "total": len(base_xs) + len(all_xs),
                },
            },
        },
        "median_total_update_ms": {"newton": newton_totals, "lagrange": lagrange_totals},
        "computationally_preferred_method": preferred,
        "computationally_preferred_label": label,
        "computational_statement": computational_statement(preferred),
        "computational_explanation": explanation,
        "equivalence_check": {
            "probe_x": probe_x,
            "newton_estimate": newton_estimate,
            "lagrange_estimate": lagrange_estimate,
            "difference": difference,
            "tolerance": probe_tolerance,
            "equivalent": bool(difference <= probe_tolerance),
        },
    }
