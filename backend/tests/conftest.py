import os

os.environ["TESTING"] = "true"
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

SAMPLE_X = [0.0, 15.0, 35.0, 60.0, 90.0]
SAMPLE_Y = [10.0, 12.0, 15.0, 19.0, 24.0]


@pytest.fixture()
def db_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


@pytest.fixture()
def client(db_session_factory):
    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_records():
    return [
        {"time_position": x, "level": y, "date_time": f"Day {x:g}", "unit": "metres", "location": "Well A"}
        for x, y in zip(SAMPLE_X, SAMPLE_Y)
    ]


@pytest.fixture()
def sample_dataset_id(client):
    response = client.post(
        "/api/datasets",
        json={
            "name": "Test Wells",
            "unit": "metres",
            "location": "Well A",
            "measurements": [
                {"time_position": x, "level": y, "date_time": f"Day {x:g}"} for x, y in zip(SAMPLE_X, SAMPLE_Y)
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]
