import io

import pandas as pd

from tests.conftest import SAMPLE_X, SAMPLE_Y


def test_health_and_openapi(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    assert "/api/interpolation/newton" in schema.json()["paths"]


def test_dataset_crud_and_validation(client):
    response = client.post(
        "/api/datasets",
        json={
            "name": "Field Survey",
            "unit": "metres",
            "measurements": [
                {"time_position": x, "level": y, "date_time": f"Day {x:g}"} for x, y in zip(SAMPLE_X, SAMPLE_Y)
            ],
        },
    )
    assert response.status_code == 201
    dataset = response.json()
    assert dataset["measurement_count"] == 5
    dataset_id = dataset["id"]

    duplicate = client.post(
        "/api/datasets",
        json={
            "name": "Duplicates",
            "measurements": [
                {"time_position": 0.0, "level": 10.0},
                {"time_position": 0.0, "level": 11.0},
            ],
        },
    )
    assert duplicate.status_code == 409
    assert "Duplicate time position" in duplicate.json()["detail"]

    invalid = client.post(
        "/api/datasets",
        json={"name": "Invalid", "measurements": [{"time_position": 0.0, "level": "abc"}]},
    )
    assert invalid.status_code == 422

    added = client.post(
        f"/api/datasets/{dataset_id}/measurements",
        json={"time_position": 100.0, "level": 25.0, "date_time": "Day 100"},
    )
    assert added.status_code == 201
    measurement_id = added.json()["id"]
    patched = client.patch(
        f"/api/datasets/measurements/{measurement_id}", json={"level": 26.0}
    )
    assert patched.status_code == 200
    assert patched.json()["level"] == 26.0
    assert client.delete(f"/api/datasets/measurements/{measurement_id}").status_code == 204
    assert client.patch(f"/api/datasets/{dataset_id}", json={"name": "Renamed"}).json()["name"] == "Renamed"
    assert client.delete(f"/api/datasets/{dataset_id}").status_code == 204
    assert client.get(f"/api/datasets/{dataset_id}").status_code == 404


def test_sample_dataset_and_dashboard(client):
    response = client.post("/api/datasets/sample")
    assert response.status_code == 201
    assert response.json()["is_sample"] is True
    assert response.json()["measurement_count"] == 5

    stats = client.get("/api/stats/dashboard").json()
    assert stats["total_datasets"] == 1
    assert stats["total_records"] == 5
    assert abs(stats["average_level"] - 16.0) < 1e-9
    assert stats["latest_measurement"]["level"] == 24.0
    assert len(stats["trend"]) == 5


def test_interpolation_and_estimation_endpoints(client, sample_dataset_id):
    newton = client.post(
        "/api/interpolation/newton", json={"dataset_id": sample_dataset_id, "x": 20.0}
    )
    assert newton.status_code == 200
    body = newton.json()
    assert len(body["coefficients"]) == 5
    assert len(body["divided_difference_table"]) == 5
    assert body["estimate"] > 0

    lagrange = client.post(
        "/api/interpolation/lagrange", json={"dataset_id": sample_dataset_id, "x": 20.0}
    )
    assert lagrange.status_code == 200
    assert len(lagrange.json()["basis_functions"]) == 5
    assert abs(lagrange.json()["estimate"] - body["estimate"]) < 1e-8

    blocked = client.post(
        "/api/estimation", json={"dataset_id": sample_dataset_id, "x": 200.0, "method": "both"}
    )
    assert blocked.status_code == 400
    allowed = client.post(
        "/api/estimation",
        json={"dataset_id": sample_dataset_id, "x": 100.0, "method": "both", "allow_extrapolation": True},
    )
    assert allowed.status_code == 200
    assert allowed.json()["classification"] == "extrapolation"
    assert len(allowed.json()["calculation_ids"]) == 2

    saved = client.post(
        "/api/estimation", json={"dataset_id": sample_dataset_id, "x": 25.0, "method": "newton"}
    )
    assert saved.status_code == 200
    history = client.get("/api/history").json()
    assert len(history) == 5
    detail = client.get(f"/api/history/calculation/{saved.json()['calculation_id']}")
    assert detail.status_code == 200
    assert detail.json()["data"]["result"]["steps"]
    assert client.delete(f"/api/history/calculation/{saved.json()['calculation_id']}").status_code == 204


def test_comparison_endpoint(client, sample_dataset_id):
    response = client.post("/api/comparison", json={"dataset_id": sample_dataset_id})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["winner"] in {"newton", "lagrange", "tie"}
    assert len(body["predictions"]) == 3
    assert body["metrics"]["newton"]["mae"] >= 0
    assert body["metrics"]["lagrange"]["rmse"] >= 0
    assert body["execution_time_ms"]["newton_ms"] > 0

    latest = client.get(f"/api/comparison/latest?dataset_id={sample_dataset_id}")
    assert latest.status_code == 200
    assert latest.json()["comparison_id"] == body["comparison_id"]

    history = client.get("/api/history").json()
    assert any(item["kind"] == "comparison" for item in history)


def test_visualization_and_error_endpoints(client, sample_dataset_id):
    chart = client.get(
        f"/api/visualization/data?dataset_id={sample_dataset_id}&x=30&allow_extrapolation=false"
    )
    assert chart.status_code == 200
    body = chart.json()
    assert len(body["actual"]) == 5
    assert len(body["curves"]) == 2
    assert body["estimated_point"]["x"] == 30.0
    assert len(body["curves"][0]["points"]) >= 20

    metrics = client.post(
        "/api/errors/metrics", json={"actual": [1, 2, 3], "predicted": [1, 4, 3]}
    )
    assert metrics.status_code == 200
    assert abs(metrics.json()["mae"] - 2 / 3) < 1e-9


def test_csv_upload(client):
    content = "day,level,unit,location\n0,10,metres,A\n15,12,metres,A\n35,15,metres,A\n60,19,metres,A\n90,24,metres,A\n"
    response = client.post(
        "/api/upload/csv",
        data={"name": "CSV Wells", "unit": "metres"},
        files={"file": ("wells.csv", content.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["rows_imported"] == 5
    assert body["dataset"]["measurement_count"] == 5

    download = client.get(f"/api/datasets/{body['dataset']['id']}/download/csv")
    assert download.status_code == 200
    assert "time_position" in download.text


def test_excel_upload(client):
    frame = pd.DataFrame(
        {
            "time_position": SAMPLE_X,
            "groundwater_level": SAMPLE_Y,
            "unit": ["metres"] * 5,
            "location": ["Well B"] * 5,
        }
    )
    buffer = io.BytesIO()
    frame.to_excel(buffer, index=False)
    response = client.post(
        "/api/upload/excel",
        data={"name": "Excel Wells"},
        files={"file": ("wells.xlsx", buffer.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 201, response.text
    assert response.json()["rows_imported"] == 5


def test_reports(client, sample_dataset_id):
    client.post("/api/estimation", json={"dataset_id": sample_dataset_id, "x": 25.0, "method": "both"})
    comparison = client.post("/api/comparison", json={"dataset_id": sample_dataset_id}).json()

    pdf = client.get(
        f"/api/reports/pdf?dataset_id={sample_dataset_id}&comparison_id={comparison['comparison_id']}"
    )
    assert pdf.status_code == 200, pdf.text[:500]
    assert pdf.content[:4] == b"%PDF"
    assert len(pdf.content) > 10000

    csv = client.get(f"/api/reports/csv?dataset_id={sample_dataset_id}")
    assert csv.status_code == 200
    assert "measurement" in csv.text
    assert "comparison_metric" in csv.text
