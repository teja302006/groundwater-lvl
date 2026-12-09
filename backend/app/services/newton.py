import numpy as np

from app.config import COMPARISON_TOLERANCE
from app.utils.errors import ValidationError
from app.utils.math_helpers import (
    classify_point,
    finite_float,
    format_number,
    format_polynomial,
    prepare_points,
)


def divided_difference_table(xs: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, list[list[float | None]], list[str]]:
    n = len(xs)
    table: list[list[float | None]] = [[None] * n for _ in range(n)]
    for i in range(n):
        table[i][0] = float(ys[i])

    for order in range(1, n):
        for i in range(n - order):
            numerator = table[i + 1][order - 1] - table[i][order - 1]
            denominator = xs[i + order] - xs[i]
            table[i][order] = float(numerator) / float(denominator)

    coefficients = np.array([float(table[0][k]) for k in range(n)], dtype=float)
    headers = ["x", "f[x]"] + [f"{k}th divided diff" for k in range(1, n)]
    return coefficients, table, headers


def evaluate_newton(coefficients: np.ndarray, xs: np.ndarray, x: float) -> tuple[float, list[dict]]:
    n = len(coefficients)
    terms: list[dict] = []
    cumulative = 0.0
    for order in range(n):
        factor_value = 1.0
        factor_parts: list[str] = []
        for j in range(order):
            delta = x - xs[j]
            factor_value *= delta
            factor_parts.append(f"(x - {format_number(xs[j])})")
        contribution = float(coefficients[order] * factor_value)
        cumulative += contribution
        terms.append(
            {
                "order": order,
                "coefficient": float(coefficients[order]),
                "factor": " ".join(factor_parts) if factor_parts else "1",
                "factor_value": float(factor_value),
                "contribution": contribution,
                "cumulative": cumulative,
            }
        )
    return cumulative, terms


def newton_equation(coefficients: np.ndarray, xs: np.ndarray) -> str:
    parts = [format_number(coefficients[0])]
    for order in range(1, len(coefficients)):
        factors = "".join(f"(x - {format_number(xs[j])})" for j in range(order))
        sign = "+" if coefficients[order] >= 0 else "-"
        parts.append(f"{sign} {format_number(abs(coefficients[order]))}{factors}")
    return "P(x) = " + " ".join(parts)


def newton_interpolate(
    records: list[dict], x: float, allow_extrapolation: bool = False, tolerance: float = COMPARISON_TOLERANCE
) -> dict:
    xs, ys, cleaned = prepare_points(records, min_points=2)
    x_value = finite_float(x, "x")
    x_min, x_max = float(xs[0]), float(xs[-1])
    classification = classify_point(x_value, x_min, x_max)
    if classification == "extrapolation" and not allow_extrapolation:
        raise ValidationError(
            f"x = {format_number(x_value)} lies outside the measured range "
            f"[{format_number(x_min)}, {format_number(x_max)}]. Enable extrapolation to allow this estimate."
        )

    coefficients, table, headers = divided_difference_table(xs, ys)
    estimate, terms = evaluate_newton(coefficients, xs, x_value)

    polynomial = np.polynomial.Polynomial([coefficients[0]])
    for j in range(1, len(xs)):
        polynomial = polynomial * np.polynomial.Polynomial([-xs[j], 1.0])
    expanded_coefficients = polynomial.coef

    warnings: list[str] = []
    if classification == "extrapolation":
        warnings.append("This estimate is an extrapolation beyond the measured range and may be unreliable.")
    if len(xs) >= 8:
        warnings.append("High-degree polynomial interpolation can be numerically unstable; interpret results carefully.")

    return {
        "method": "newton",
        "x": x_value,
        "estimate": float(estimate),
        "classification": classification,
        "x_min": x_min,
        "x_max": x_max,
        "point_count": len(xs),
        "equation": newton_equation(coefficients, xs),
        "expanded_equation": format_polynomial(expanded_coefficients),
        "steps": terms,
        "terms": terms,
        "coefficients": [float(value) for value in coefficients],
        "divided_difference_table": table,
        "table_headers": headers,
        "expanded_coefficients": [float(value) for value in expanded_coefficients],
        "points": cleaned,
        "warnings": warnings,
        "tolerance": tolerance,
    }
