import os
import tempfile

# Must run before app imports. Defaults to a throwaway SQLite file; CI points DATABASE_URL at Postgres.
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
os.environ.pop("ANTHROPIC_API_KEY", None)

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    # WARNING: drops all tables in DATABASE_URL. Never point this at data you care about.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def make(client, **over):
    body = {"title": "Charged twice for subscription",
            "description": "I was charged twice this month. This is unacceptable and I am frustrated!",
            "customer_email": "a@example.com", **over}
    return client.post("/api/tickets", json=body)
