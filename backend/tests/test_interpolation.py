from fractions import Fraction

import numpy as np
import pytest

from app.services.lagrange import lagrange_interpolate
from app.services.newton import divided_difference_table, newton_interpolate
from app.utils.errors import ValidationError
from tests.conftest import SAMPLE_X, SAMPLE_Y


def sample_records():
    return [{"time_position": x, "level": y} for x, y in zip(SAMPLE_X, SAMPLE_Y)]


def exact_reference(x: float) -> float:
    xs = [Fraction(str(value)) for value in SAMPLE_X]
    ys = [Fraction(str(value)) for value in SAMPLE_Y]
    target = Fraction(str(x))
    result = Fraction(0)
    for i in range(len(xs)):
        basis = Fraction(1)
        for j in range(len(xs)):
            if i != j:
                basis *= (target - xs[j]) / (xs[i] - xs[j])
        result += ys[i] * basis
    return float(result)


def test_newton_interpolation_matches_exact_reference():
    result = newton_interpolate(sample_records(), 22.5)
    assert abs(result["estimate"] - exact_reference(22.5)) < 1e-9
    assert result["classification"] == "interpolation"


def test_lagrange_interpolation_matches_exact_reference():
    result = lagrange_interpolate(sample_records(), 47.25)
    assert abs(result["estimate"] - exact_reference(47.25)) < 1e-9


@pytest.mark.parametrize("x", [0.0, 15.0, 35.0, 60.0, 90.0])
def test_interpolation_passes_through_measurements(x):
    newton = newton_interpolate(sample_records(), x)
    lagrange = lagrange_interpolate(sample_records(), x)
    expected = SAMPLE_Y[SAMPLE_X.index(x)]
    assert abs(newton["estimate"] - expected) < 1e-9
    assert abs(lagrange["estimate"] - expected) < 1e-9


def test_unequal_time_intervals_are_supported():
    assert len(set(SAMPLE_X[i + 1] - SAMPLE_X[i] for i in range(len(SAMPLE_X) - 1))) > 1
    assert abs(newton_interpolate(sample_records(), 8.0)["estimate"] - exact_reference(8.0)) < 1e-9


def test_divided_difference_table_first_order():
    coefficients, table, headers = divided_difference_table(np.array(SAMPLE_X), np.array(SAMPLE_Y))
    assert len(headers) == len(SAMPLE_X) + 1
    assert table[0][0] == 10.0
    assert abs(table[0][1] - (12.0 - 10.0) / 15.0) < 1e-12
    assert abs(coefficients[1] - table[0][1]) < 1e-12


def test_duplicate_time_values_rejected():
    records = sample_records()
    records.append({"time_position": 15.0, "level": 99.0})
    with pytest.raises(ValidationError, match="Duplicate time position"):
        newton_interpolate(records, 20.0)


def test_missing_and_non_finite_values_rejected():
    with pytest.raises(ValidationError):
        newton_interpolate([{"time_position": 0.0}, {"time_position": 1.0, "level": 2.0}], 0.5)
    with pytest.raises(ValidationError):
        newton_interpolate(
            [{"time_position": 0.0, "level": float("nan")}, {"time_position": 1.0, "level": 2.0}], 0.5
        )


def test_invalid_dataset_size_rejected():
    with pytest.raises(ValidationError, match="At least 2"):
        newton_interpolate([{"time_position": 0.0, "level": 10.0}], 0.5)


def test_extrapolation_requires_explicit_enablement():
    with pytest.raises(ValidationError, match="extrapolation"):
        newton_interpolate(sample_records(), 120.0)
    result = newton_interpolate(sample_records(), 120.0, allow_extrapolation=True)
    assert result["classification"] == "extrapolation"
    assert result["warnings"]


@pytest.mark.parametrize("x", [5.0, 20.0, 42.5, 75.0, 88.0])
def test_newton_and_lagrange_are_equivalent(x):
    newton = newton_interpolate(sample_records(), x)
    lagrange = lagrange_interpolate(sample_records(), x)
    assert abs(newton["estimate"] - lagrange["estimate"]) < 1e-9
