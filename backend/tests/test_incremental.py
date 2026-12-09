import math

import numpy as np

from app.services.comparison import compare_methods
from app.services.incremental import (
    append_newton_term,
    build_initial_table,
    evaluate_newton_terms,
    extend_divided_differences,
    newton_terms,
    run_efficiency_experiment,
)
from app.services.lagrange import lagrange_interpolate
from app.services.newton import divided_difference_table

X = [0.0, 15.0, 35.0, 60.0, 90.0, 120.0]
Y = [10.0, 12.0, 15.0, 19.0, 24.0, 30.0]


def records(count: int = 6):
    return [
        {"time_position": x, "level": y, "date_time": f"Day {x:g}"}
        for x, y in zip(X[:count], Y[:count])
    ]


def test_extension_reuses_table_and_matches_fresh_interpolant():
    base_xs = np.array(X[:5], dtype=float)
    base_ys = np.array(Y[:5], dtype=float)
    coefficients, table, initial_count = build_initial_table(base_xs, base_ys)
    assert initial_count == 10

    extended_coefficients, extended_table, new_count = extend_divided_differences(
        table, base_xs, base_ys, X[5], Y[5]
    )
    assert new_count == 5
    for i in range(5):
        for order in range(5 - i):
            assert extended_table[i][order] == table[i][order]

    fresh_coefficients, _, _ = divided_difference_table(np.array(X), np.array(Y))
    assert np.allclose(extended_coefficients, fresh_coefficients)

    terms = append_newton_term(newton_terms(coefficients, base_xs), extended_coefficients[-1], base_xs)
    for probe in (7.5, 47.5, 105.0):
        newton = evaluate_newton_terms(terms, probe)
        lagrange = lagrange_interpolate(records(), probe)["estimate"]
        assert math.isclose(newton, lagrange, rel_tol=1e-10, abs_tol=1e-9)


def test_efficiency_experiment_measures_real_updates():
    result = run_efficiency_experiment(records(), repetitions=12)
    assert result["available"] is True
    assert result["base_point_count"] == 5
    assert result["added_point"]["x"] == 120.0
    assert result["equivalence_check"]["equivalent"] is True

    newton = result["methods"]["newton"]
    lagrange = result["methods"]["lagrange"]
    assert newton["divided_difference_calculations"]["incremental"] == 5
    assert lagrange["divided_difference_calculations"]["incremental"] == 0
    assert lagrange["polynomial_reconstruction_operations"]["incremental"] == 6
    for method in (newton, lagrange):
        assert method["timings"]["initial_construction_ms"] > 0
        assert method["timings"]["add_measurement_ms"] > 0
        assert method["timings"]["update_polynomial_ms"] > 0

    assert result["computationally_preferred_method"] == "newton"
    assert result["computational_statement"] == (
        "Newton's Divided Difference is the preferred method for this application because it supports "
        "convenient incremental updates when new groundwater measurements are added."
    )


def test_efficiency_experiment_needs_six_points():
    result = run_efficiency_experiment(records(5), repetitions=5)
    assert result["available"] is False
    assert "six distinct measurements" in result["reason"]


def test_comparison_keeps_accuracy_verdict_separate_from_efficiency():
    result = compare_methods(records(), efficiency_repetitions=10)
    assert result["accuracy_statement"] in {
        "Both methods provide equivalent interpolation accuracy.",
        "Newton achieved the lowest validation MAE" if result["accuracy_winner"] == "newton" else "",
        "Lagrange achieved the lowest validation MAE" if result["accuracy_winner"] == "lagrange" else "",
    }
    assert result["computational_explanation"] != result["explanation"]
    assert "efficiency_chart" in result["chart_data"]
    assert len(result["chart_data"]["efficiency_chart"]) == 3
    assert "MAE = sum|actual - predicted|/n" in result["math_explanation"]


def test_comparison_api_exposes_dual_verdicts(client):
    response = client.post(
        "/api/datasets",
        json={
            "name": "Six-point survey",
            "unit": "metres",
            "measurements": records(),
        },
    )
    assert response.status_code == 201
    dataset_id = response.json()["id"]

    comparison = client.post(
        "/api/comparison",
        json={"dataset_id": dataset_id, "efficiency_repetitions": 10},
    )
    assert comparison.status_code == 200, comparison.text
    body = comparison.json()
    assert body["accuracy_winner"] in {"newton", "lagrange", "tie"}
    assert body["accuracy_statement"]
    assert body["efficiency"]["available"] is True
    assert body["computationally_preferred_method"] == "newton"
    assert body["computational_statement"] == (
        "Newton's Divided Difference is the preferred method for this application because it supports "
        "convenient incremental updates when new groundwater measurements are added."
    )
    assert "accuracy_statement" in body["chart_data"]
    assert "math_explanation" in body["chart_data"]
    assert body["project_verdict"]["winner"] == "newton"
    assert [row["initial_measurements"] for row in body["scaling_experiment"]["rows"]] == [5, 6, 10, 20, 50]
    assert body["final_conclusion"] == (
        "Newton's Divided Difference is selected as the preferred interpolation technique for our groundwater "
        "estimation system because of its convenient incremental updating capability, reusable divided differences "
        "and suitability for dynamically growing groundwater datasets. Lagrange interpolation also provides "
        "equivalent mathematical accuracy but is less convenient when repeatedly adding new measurements."
    )
