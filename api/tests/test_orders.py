
from unittest.mock import MagicMock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.dependencies.database import get_db
from api.routers.orders import router


@pytest.fixture
def client():
    db = MagicMock()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db

    return TestClient(app), db


def test_revenue_for_day(client):
    test_client, db = client

    db.query.return_value.filter.return_value.scalar.return_value = 45.50

    response = test_client.get(
        "/orders/revenue?date=2026-11-30"
    )

    assert response.status_code == 200
    assert response.json()["date"] == "2026-11-30"
    assert float(response.json()["total_revenue"]) == 45.50


def test_revenue_for_day_no_orders(client):
    test_client, db = client

    db.query.return_value.filter.return_value.scalar.return_value = 0

    response = test_client.get(
        "/orders/revenue?date=2026-11-30"
    )

    assert response.status_code == 200
    assert float(response.json()["total_revenue"]) == 0


def test_orders_within_date_range(client):
    test_client, db = client

    db.query.return_value.filter.return_value.all.return_value = []

    response = test_client.get(
        "/orders/date-range?start_date=2026-11-01&end_date=2026-11-30"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_invalid_date_range(client):
    test_client, db = client

    response = test_client.get(
        "/orders/date-range?start_date=2026-11-30&end_date=2026-11-01"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "End date cannot be before start date"
    db.query.assert_not_called()

