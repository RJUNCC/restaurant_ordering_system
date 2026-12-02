"""Shared test setup.

Every test gets a fresh in-memory SQLite database filled with the same demo
data as seed.py, and the real app is pointed at it through FastAPI's
dependency override. Tests therefore run without a MySQL server and never
touch the real `oros` database.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root, so seed.py can be imported
import seed
from api.dependencies.database import Base, get_db
from api.main import app
from api.models import model_loader  # noqa: F401  (imports every model so all tables exist)


@pytest.fixture(autouse=True)
def seeded_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enforce_foreign_keys(dbapi_connection, _):
        # MySQL enforces foreign keys; make SQLite do the same.
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    db = TestingSession()
    seed.seed(db)
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestingSession
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


@pytest.fixture
def api():
    """HTTP client for the real app (backed by the seeded test database)."""
    return TestClient(app)
