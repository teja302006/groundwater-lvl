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


def lagrange_basis(xs: np.ndarray, i: int) -> tuple[float, np.ndarray, np.polynomial.Polynomial]:
    denominator = 1.0
    numerator_poly = np.polynomial.Polynomial([1.0])
    for j in range(len(xs)):
        if j == i:
            continue
        denominator *= float(xs[i] - xs[j])
        numerator_poly = numerator_poly * np.polynomial.Polynomial([-xs[j], 1.0])
    if abs(denominator) < 1e-15:
        raise ValidationError("Lagrange basis denominator is zero; check for duplicate time positions.")
    return float(denominator), numerator_poly.coef, numerator_poly


def lagrange_interpolate(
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

    estimate = 0.0
    terms: list[dict] = []
    basis_functions: list[dict] = []
    expanded = np.polynomial.Polynomial([0.0])

    for i in range(len(xs)):
        denominator, numerator_coefficients, numerator_poly = lagrange_basis(xs, i)
        numerator = float(np.prod([x_value - xs[j] for j in range(len(xs)) if j != i]))
        basis_value = numerator / denominator
        contribution = float(ys[i] * basis_value)
        estimate += contribution
        expanded = expanded + (numerator_poly / denominator) * float(ys[i])

        numerator_parts = "".join(f"(x - {format_number(xs[j])})" for j in range(len(xs)) if j != i)
        denominator_parts = "".join(f"({format_number(xs[i])} - {format_number(xs[j])})" for j in range(len(xs)) if j != i)
        basis_expression = f"L{i}(x) = {numerator_parts} / {denominator_parts}"
        substitution = f"L{i}({format_number(x_value)}) = {format_number(numerator)} / {format_number(denominator)} = {format_number(basis_value)}"

        basis_functions.append(
            {
                "index": i,
                "xi": float(xs[i]),
                "yi": float(ys[i]),
                "denominator": denominator,
                "numerator_coefficients": [float(value) for value in numerator_coefficients],
                "basis_coefficients": [float(value) / denominator for value in numerator_coefficients],
                "expression": basis_expression,
                "basis_value": basis_value,
            }
        )
        terms.append(
            {
                "index": i,
                "xi": float(xs[i]),
                "yi": float(ys[i]),
                "numerator": numerator,
                "denominator": denominator,
                "basis_value": basis_value,
                "contribution": contribution,
                "cumulative": estimate,
                "substitution": substitution,
            }
        )

    equation_parts = " + ".join(f"{format_number(ys[i])}*L{i}(x)" for i in range(len(xs)))
    warnings: list[str] = []
    if classification == "extrapolation":
        warnings.append("This estimate is an extrapolation beyond the measured range and may be unreliable.")
    if len(xs) >= 8:
        warnings.append("High-degree polynomial interpolation can be numerically unstable; interpret results carefully.")

    return {
        "method": "lagrange",
        "x": x_value,
        "estimate": float(estimate),
        "classification": classification,
        "x_min": x_min,
        "x_max": x_max,
        "point_count": len(xs),
        "equation": f"P(x) = Σ yi*Li(x) = {equation_parts}",
        "expanded_equation": format_polynomial(expanded.coef),
        "steps": terms,
        "terms": terms,
        "basis_functions": basis_functions,
        "expanded_coefficients": [float(value) for value in expanded.coef],
        "points": cleaned,
        "warnings": warnings,
        "tolerance": tolerance,
    }
