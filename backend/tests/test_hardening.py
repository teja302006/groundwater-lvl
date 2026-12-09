import json
import math

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.models import InterpolationCalculation
from app.utils.errors import ValidationError
from app.utils.math_helpers import load_json


def test_non_finite_estimation_point_rejected(client, sample_dataset_id):
    response = client.post(
        "/api/estimation",
        content=json.dumps({"dataset_id": sample_dataset_id, "x": math.nan, "method": "both"}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_non_finite_interpolation_point_rejected(client, sample_dataset_id):
    response = client.post(
        "/api/interpolation/newton",
        content=json.dumps({"dataset_id": sample_dataset_id, "x": math.inf}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_non_finite_error_metrics_rejected(client):
    response = client.post(
        "/api/errors/metrics",
        content=json.dumps({"actual": [1.0, 2.0], "predicted": [1.0, math.nan]}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_malformed_stored_json_raises_validation_error():
    with pytest.raises(ValidationError, match="Stored JSON data"):
        load_json("{not-json")


def test_dataset_update_with_null_name_keeps_existing_name(client, sample_dataset_id):
    response = client.patch(f"/api/datasets/{sample_dataset_id}", json={"name": None, "unit": None})
    assert response.status_code == 200
    assert response.json()["name"] == "Test Wells"
    assert response.json()["unit"] == "metres"


def test_history_detail_for_record_beyond_list_limit(db_session_factory, sample_dataset_id):
    with db_session_factory() as db:
        for index in range(505):
            db.add(
                InterpolationCalculation(
                    dataset_id=sample_dataset_id,
                    method="newton",
                    estimation_point=float(index),
                    estimated_level=float(index + 1),
                    calculation_type="interpolation",
                    result_json="{}",
                    input_snapshot_json="{}",
                )
            )
        db.commit()

    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client_app:
            oldest = client_app.get("/api/history?limit=1000").json()
            first_id = min(item["id"] for item in oldest if item["kind"] == "calculation")
            detail = client_app.get(f"/api/history/calculation/{first_id}")
            assert detail.status_code == 200, detail.text
            assert detail.json()["item"]["id"] == first_id
    finally:
        app.dependency_overrides.clear()


def test_visualization_exposes_holdout_predictions(client, sample_dataset_id):
    comparison = client.post("/api/comparison", json={"dataset_id": sample_dataset_id})
    assert comparison.status_code == 200, comparison.text

    chart = client.get(f"/api/visualization/data?dataset_id={sample_dataset_id}&x=42.5")
    assert chart.status_code == 200, chart.text
    payload = chart.json()
    assert len(payload["actual"]) == 5
    assert payload["estimated_point"]["newton"] == pytest.approx(payload["estimated_point"]["lagrange"], rel=1e-8)
    assert len(payload["error_metrics"]) == 3
    assert payload["actual_vs_predicted"]
    assert all(abs(row["actual"] - row["newton_predicted"]) >= 0 for row in payload["actual_vs_predicted"])
    assert payload["validation_strategy"] == "Leave-one-out holdout over interior measurements"


def test_report_conclusion_matches_saved_winner(client, sample_dataset_id):
    comparison = client.post("/api/comparison", json={"dataset_id": sample_dataset_id})
    assert comparison.status_code == 200
    winner = comparison.json()["winner"]

    estimation = client.post(
        "/api/estimation",
        json={"dataset_id": sample_dataset_id, "x": 42.5, "method": "both"},
    )
    assert estimation.status_code == 200
    calculation_id = estimation.json()["calculation_id"]

    response = client.get(
        f"/api/reports/pdf?dataset_id={sample_dataset_id}&estimation_id={calculation_id}"
    )
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 5000

    csv_report = client.get(
        f"/api/reports/csv?dataset_id={sample_dataset_id}&estimation_id={calculation_id}"
    )
    assert csv_report.status_code == 200
    assert f"winner={winner}" in csv_report.text
