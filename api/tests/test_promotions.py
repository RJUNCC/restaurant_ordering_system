import pytest
from fastapi.testclient import TestClient

from ..controllers import promotions as controller
from ..main import app
from ..models import promotions as model

# Create a test client for the app
client = TestClient(app)


@pytest.fixture
def db_session(mocker):
    return mocker.Mock()


def test_valid_promo(db_session):
    pass
