import json
import math
from typing import Any, Iterable

import numpy as np

from app.utils.errors import ValidationError


def finite_float(value: Any, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"'{name}' must be a finite numeric value.") from exc
    if not math.isfinite(result):
        raise ValidationError(f"'{name}' must be a finite numeric value.")
    return result


def duplicate_tolerance(values: Iterable[float]) -> float:
    arr = np.asarray(list(values), dtype=float)
    scale = max(1.0, float(np.max(np.abs(arr))) if arr.size else 1.0)
    return 1e-10 * scale


def prepare_points(records: list[dict[str, Any]], min_points: int = 2) -> tuple[np.ndarray, np.ndarray, list[dict[str, Any]]]:
    if len(records) < min_points:
        raise ValidationError(f"At least {min_points} distinct measurements are required; received {len(records)}.")

    cleaned: list[dict[str, Any]] = []
    for index, record in enumerate(records, start=1):
        x = finite_float(record.get("time_position"), f"measurement {index} time_position")
        y = finite_float(record.get("level"), f"measurement {index} level")
        cleaned.append({**record, "time_position": x, "level": y})

    cleaned.sort(key=lambda item: item["time_position"])
    xs = np.array([item["time_position"] for item in cleaned], dtype=float)
    ys = np.array([item["level"] for item in cleaned], dtype=float)

    tol = duplicate_tolerance(xs)
    for i in range(1, len(xs)):
        if abs(xs[i] - xs[i - 1]) <= tol:
            raise ValidationError(
                f"Duplicate time position detected: {xs[i - 1]:g} and {xs[i]:g}. "
                "Each measurement must have a unique time position."
            )
    return xs, ys, cleaned


def classify_point(x: float, x_min: float, x_max: float) -> str:
    tol = max(1e-12, duplicate_tolerance([x_min, x_max, x]))
    if x < x_min - tol or x > x_max + tol:
        return "extrapolation"
    return "interpolation"


def format_number(value: float, precision: int = 10) -> str:
    number = float(value)
    if abs(number) < 1e-14:
        number = 0.0
    return f"{number:.{precision}g}"


def format_polynomial(coefficients: np.ndarray | list[float], variable: str = "x", precision: int = 10) -> str:
    coeffs = [float(c) for c in coefficients]
    while len(coeffs) > 1 and abs(coeffs[-1]) < 1e-14:
        coeffs.pop()
    parts: list[str] = []
    for power, coefficient in enumerate(coeffs):
        if abs(coefficient) < 1e-14:
            continue
        sign = "-" if coefficient < 0 else "+"
        magnitude = format_number(abs(coefficient), precision)
        if power == 0:
            term = magnitude
        elif power == 1:
            term = f"{variable}" if abs(coefficient - 1.0) < 1e-14 else f"{magnitude}*{variable}"
        else:
            term = f"{variable}^{power}" if abs(coefficient - 1.0) < 1e-14 else f"{magnitude}*{variable}^{power}"
        if not parts:
            parts.append(term if sign == "+" else f"-{term}")
        else:
            parts.append(f" {sign} {term}")
    return f"P({variable}) = " + ("".join(parts) if parts else "0")


def compute_error_metrics(actual: Iterable[float], predicted: Iterable[float]) -> dict[str, Any]:
    actual_arr = np.asarray([finite_float(value, f"actual[{index}]") for index, value in enumerate(actual)], dtype=float)
    predicted_arr = np.asarray(
        [finite_float(value, f"predicted[{index}]") for index, value in enumerate(predicted)], dtype=float
    )
    if actual_arr.shape != predicted_arr.shape or actual_arr.size == 0:
        raise ValidationError("Actual and predicted arrays must be non-empty and have equal length.")
    errors = actual_arr - predicted_arr
    mse = float(np.mean(errors**2))
    return {
        "mae": float(np.mean(np.abs(errors))),
        "mse": mse,
        "rmse": math.sqrt(mse),
        "n": int(actual_arr.size),
        "errors": [float(value) for value in errors],
    }


def tolerance_for(values: Iterable[float], base: float = 1e-9) -> float:
    arr = np.abs(np.asarray(list(values), dtype=float))
    largest = float(np.max(arr)) if arr.size else 0.0
    return max(base, base * max(1.0, largest))


def dump_json(value: Any) -> str:
    return json.dumps(value, allow_nan=False, separators=(",", ":"))


def load_json(value: str | None, default: Any = None) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Stored JSON data could not be read: {exc}") from exc
