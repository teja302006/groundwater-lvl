import math

import pytest

from app.services.comparison import compare_methods, determine_winner
from app.services.evaluation import BENCHMARK_POINT_COUNTS, PROJECT_CONCLUSION
from app.utils.errors import ValidationError
from tests.conftest import SAMPLE_X, SAMPLE_Y


def sample_records():
    return [{"time_position": x, "level": y, "date_time": f"Day {x:g}"} for x, y in zip(SAMPLE_X, SAMPLE_Y)]


def test_holdout_validation_uses_known_measurements():
    result = compare_methods(sample_records())
    assert len(result["predictions"]) == 3
    assert result["validation_points"] == [15.0, 35.0, 60.0]
    assert result["validation_strategy"].startswith("Leave-one-out")
    for row in result["predictions"]:
        assert row["actual"] in SAMPLE_Y
        assert math.isfinite(row["newton_predicted"])
        assert math.isfinite(row["lagrange_predicted"])
    assert result["metrics"]["newton"]["mae"] >= 0
    assert result["metrics"]["lagrange"]["mae"] >= 0
    assert result["execution_time_ms"]["newton_ms"] > 0
    assert result["execution_time_ms"]["lagrange_ms"] > 0


def test_winner_is_lowest_mae_and_supports_equivalence():
    winner, label, explanation = determine_winner(0.5, 1.5, 1e-9)
    assert winner == "newton"
    assert "lowest validation MAE" in label
    assert "universally" in explanation

    winner, label, _ = determine_winner(0.5, 0.5000000001, 1e-9)
    assert winner == "tie"
    assert "Effectively equal" in label


def test_error_metrics_formulas():
    from app.utils.math_helpers import compute_error_metrics

    metrics = compute_error_metrics([1.0, 2.0, 3.0], [1.0, 4.0, 3.0])
    assert abs(metrics["mae"] - 2.0 / 3.0) < 1e-12
    assert abs(metrics["mse"] - 4.0 / 3.0) < 1e-12
    assert abs(metrics["rmse"] - math.sqrt(4.0 / 3.0)) < 1e-12
    assert metrics["n"] == 3


def test_comparison_requires_five_points():
    with pytest.raises(ValidationError, match="At least 5"):
        compare_methods([{"time_position": x, "level": y} for x, y in zip(SAMPLE_X[:4], SAMPLE_Y[:4])])


def test_comparison_rejects_invalid_tolerance():
    with pytest.raises(ValidationError, match="Tolerance"):
        compare_methods(sample_records(), tolerance=-1)


def test_method_equivalence_note_is_present():
    result = compare_methods(sample_records())
    assert "same interpolating polynomial" in result["equivalence_note"]


def test_multi_size_benchmark_prefers_newton_without_changing_accuracy():
    result = compare_methods(sample_records(), efficiency_repetitions=5)
    scaling = result["scaling_experiment"]
    assert [row["initial_measurements"] for row in scaling["rows"]] == list(BENCHMARK_POINT_COUNTS)
    assert [row["measurements_after_add"] for row in scaling["rows"]] == [6, 7, 11, 21, 51]
    for row in scaling["rows"]:
        for field in ("median_initial_interpolation_ms", "median_add_measurement_ms", "median_update_polynomial_ms"):
            assert row[field]["newton"] > 0
            assert row[field]["lagrange"] > 0
        assert row["calculation_reuse"]["newton"]["reused"] > 0
        assert row["calculation_reuse"]["lagrange"]["reused"] == 0
    assert result["accuracy_display"] == "Equal accuracy (MAE, MSE and RMSE)"
    assert result["project_verdict"]["winner"] == "newton"
    assert "WINNER: NEWTON'S DIVIDED DIFFERENCE" == result["project_verdict"]["winner_label"]
    assert result["final_conclusion"] == PROJECT_CONCLUSION
    assert result["criteria_comparison"][0]["assessment"] == "Equal accuracy (MAE, MSE and RMSE)"
