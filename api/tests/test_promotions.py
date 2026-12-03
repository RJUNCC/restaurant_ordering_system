from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from ..controllers import promotions as controller
from ..main import app
from ..models import promotions as model
from ..schemas import promotions as schema

# Create a test client for the app
client = TestClient(app)
now = datetime.now(timezone.utc)


@pytest.fixture
def db_session(mocker):
    return mocker.Mock()


def test_create_promo_valid(db_session):
    promo_data = {
        "promo_code": "SUMMER15",
        "start_date": now,
        "end_date": now + timedelta(days=30),
        "discount": 15.0,
    }

    promo = controller.create(db_session, schema.PromotionCreate(**promo_data))

    assert isinstance(promo, model.Promotion)
    assert promo.promo_code == "SUMMER15"
    assert promo.discount == 15.0


def test_create_promo_already_expired(db_session):
    promo = schema.PromotionCreate(
        promo_code="EXPIRED",
        start_date=now - timedelta(days=10),
        end_date=now - timedelta(days=1),
        discount=15.0,
    )

    with pytest.raises(HTTPException) as error:
        controller.create(db_session, promo)

    assert error.value.status_code == 400
    assert error.value.detail == "End date cannot be before today"


def test_create_promo_end_before_start(db_session):
    promo = schema.PromotionCreate(
        promo_code="BACKWARDS",
        start_date=now + timedelta(days=20),
        end_date=now + timedelta(days=10),
        discount=15.0,
    )

    with pytest.raises(HTTPException) as error:
        controller.create(db_session, promo)

    assert error.value.status_code == 400
    assert error.value.detail == "End date cannot be before start date"


def test_create_promo_bad_discount(db_session):
    promo = schema.PromotionCreate(
        promo_code="TOOMUCH",
        start_date=now,
        end_date=now + timedelta(days=30),
        discount=150.0,
    )

    with pytest.raises(HTTPException) as error:
        controller.create(db_session, promo)

    assert error.value.status_code == 400
    assert error.value.detail == "Discount must be between 0 and 100"


def test_update_promo_valid(db_session):
    changes = schema.PromotionUpdate(discount=25.0)

    promo = controller.update(db_session, 1, changes)

    assert promo is not None
    db_session.commit.assert_called_once()


def test_update_promo_end_before_start(db_session):
    changes = schema.PromotionUpdate(
        start_date=now + timedelta(days=20), end_date=now + timedelta(days=10)
    )

    with pytest.raises(HTTPException) as error:
        controller.update(db_session, 1, changes)

    assert error.value.status_code == 400
    assert error.value.detail == "End date cannot be before start date"


def test_update_promo_bad_discount(db_session):
    # the discount test for create was positive, so this one's negative
    changes = schema.PromotionUpdate(discount=-5.0)

    with pytest.raises(HTTPException) as error:
        controller.update(db_session, 1, changes)

    assert error.value.status_code == 400
    assert error.value.detail == "Discount must be between 0 and 100"
