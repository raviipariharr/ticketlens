"""Database-level validation: what is actually stored, not just what the API returns."""
import time

from sqlalchemy import func, select

from app.db import SessionLocal, Ticket
from conftest import make


def row(ticket_id):
    with SessionLocal() as db:
        return db.get(Ticket, ticket_id)


def count():
    with SessionLocal() as db:
        return db.scalar(select(func.count(Ticket.id)))


def test_row_matches_api_response(client):
    t = make(client).json()
    r = row(t["id"])
    assert (r.title, r.customer_email, r.category, r.priority, r.sentiment, r.status) == (
        t["title"], t["customer_email"], t["category"], t["priority"], t["sentiment"], "open")
    assert r.suggestion == t["suggestion"] and r.analysis_source == "rules"


def test_invalid_create_writes_no_row(client):
    make(client, customer_email="bad")
    make(client, title="ab")
    assert count() == 0


def test_patch_updates_row_and_bumps_updated_at(client):
    t = make(client).json()
    time.sleep(0.02)
    client.patch(f"/api/tickets/{t['id']}", json={"status": "in_progress"})
    r = row(t["id"])
    assert r.status == "in_progress"
    assert r.updated_at > r.created_at


def test_rejected_patch_leaves_row_unchanged(client):
    t = make(client).json()
    client.patch(f"/api/tickets/{t['id']}", json={"status": "bogus"})
    assert row(t["id"]).status == "open"


def test_delete_removes_only_that_row(client):
    a, b = make(client).json(), make(client, title="Second ticket here").json()
    client.delete(f"/api/tickets/{a['id']}")
    assert row(a["id"]) is None and row(b["id"]) is not None and count() == 1


def test_ids_are_unique_and_increasing(client):
    ids = [make(client, title=f"Ticket {i} here").json()["id"] for i in range(4)]
    assert ids == sorted(set(ids))


def test_sql_injection_in_fields_stored_as_text(client):
    evil = "x'); DROP TABLE tickets;--"
    t = make(client, title=evil).json()
    assert row(t["id"]).title == evil and count() == 1
