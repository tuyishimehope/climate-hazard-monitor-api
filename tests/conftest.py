import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_session
from app.main import app
from app.model import models  # noqa: F401


@pytest.fixture(autouse=True)
def no_quota_tracking(monkeypatch):
    """The quota check and log use the real database, so tests skip them."""
    monkeypatch.setattr("app.service.rainfall.client.ensure_budget", lambda w: None)
    monkeypatch.setattr("app.service.rainfall.client.record_call", lambda **kw: None)


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as s:
        yield s


@pytest.fixture
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
