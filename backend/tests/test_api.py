import pytest
from conftest import make

OUTAGE = dict(title="Production API down", description="Complete outage, all users get 500 errors.")
HELLO = dict(title="Hello there", description="Just wanted to say hi to your team today.")


# ---- create + input validation ----
def test_create_returns_analysed_ticket(client):
    r = make(client)
    assert r.status_code == 201
    t = r.json()
    assert (t["category"], t["priority"], t["sentiment"], t["status"]) == ("Billing", "High", "Negative", "open")
    assert t["suggestion"] and t["analysis_source"] == "rules" and t["id"] > 0


@pytest.mark.parametrize("field,value", [
    ("customer_email", "not-an-email"), ("customer_email", ""),
    ("title", "ab"), ("title", ""), ("title", "x" * 201),
    ("description", "too short"), ("description", "x" * 10001),
])
def test_create_rejects_invalid_input(client, field, value):
    assert make(client, **{field: value}).status_code == 422


@pytest.mark.parametrize("missing", ["title", "description", "customer_email"])
def test_create_rejects_missing_field(client, missing):
    body = {"title": "Valid title", "description": "A valid description here.", "customer_email": "a@b.com"}
    del body[missing]
    assert client.post("/api/tickets", json=body).status_code == 422


def test_create_rejects_whitespace_only_title(client):
    assert make(client, title="     ").status_code == 422


def test_create_trims_whitespace(client):
    t = make(client, title="  Padded title  ").json()
    assert t["title"] == "Padded title"


def test_create_rejects_malformed_json(client):
    r = client.post("/api/tickets", content="{bad", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_unicode_and_markup_stored_verbatim(client):
    t = make(client, title="<script>alert(1)</script> नमस्ते").json()
    assert t["title"] == "<script>alert(1)</script> नमस्ते"
    assert client.get(f"/api/tickets/{t['id']}").json()["title"] == t["title"]


# ---- get / 404 ----
def test_get_ticket_and_404(client):
    t = make(client).json()
    assert client.get(f"/api/tickets/{t['id']}").json() == t
    assert client.get("/api/tickets/999999").status_code == 404
    assert client.get("/api/tickets/abc").status_code == 422


# ---- update ----
def test_patch_status_and_overrides_persist(client):
    t = make(client).json()
    r = client.patch(f"/api/tickets/{t['id']}", json={"status": "resolved", "priority": "Low", "category": "General"})
    assert r.status_code == 200
    got = client.get(f"/api/tickets/{t['id']}").json()
    assert (got["status"], got["priority"], got["category"]) == ("resolved", "Low", "General")


@pytest.mark.parametrize("body", [{"status": "done"}, {"priority": "Urgent"}, {"category": "Sales"}])
def test_patch_rejects_invalid_values(client, body):
    t = make(client).json()
    assert client.patch(f"/api/tickets/{t['id']}", json=body).status_code == 422
    assert client.get(f"/api/tickets/{t['id']}").json()["status"] == "open"


def test_patch_empty_body_changes_nothing(client):
    t = make(client).json()
    r = client.patch(f"/api/tickets/{t['id']}", json={})
    assert r.status_code == 200 and r.json()["status"] == "open"


def test_patch_404(client):
    assert client.patch("/api/tickets/999999", json={"status": "closed"}).status_code == 404


def test_reanalyze_restores_analysis_after_override(client):
    t = make(client).json()
    client.patch(f"/api/tickets/{t['id']}", json={"priority": "Low"})
    assert client.post(f"/api/tickets/{t['id']}/reanalyze").json()["priority"] == "High"
    assert client.post("/api/tickets/999999/reanalyze").status_code == 404


# ---- delete ----
def test_delete_then_gone(client):
    t = make(client).json()
    assert client.delete(f"/api/tickets/{t['id']}").status_code == 204
    assert client.get(f"/api/tickets/{t['id']}").status_code == 404
    assert client.delete(f"/api/tickets/{t['id']}").status_code == 404


# ---- list: search / filter / sort / paginate ----
@pytest.fixture
def seeded(client):
    ids = {
        "billing": make(client, customer_email="bill@x.com").json()["id"],
        "outage": make(client, customer_email="ops@x.com", **OUTAGE).json()["id"],
        "hello": make(client, customer_email="hi@x.com", **HELLO).json()["id"],
    }
    client.patch(f"/api/tickets/{ids['hello']}", json={"status": "closed"})
    return ids


def titles(client, qs=""):
    return [t["title"] for t in client.get("/api/tickets" + qs).json()["items"]]


def test_filters(client, seeded):
    assert titles(client, "?priority=Critical") == ["Production API down"]
    assert titles(client, "?category=Billing") == ["Charged twice for subscription"]
    assert titles(client, "?status=closed") == ["Hello there"]
    assert titles(client, "?sentiment=Negative&category=Billing") == ["Charged twice for subscription"]
    assert titles(client, "?priority=Critical&category=Billing") == []


def test_search_matches_title_description_email_case_insensitive(client, seeded):
    assert titles(client, "?q=OUTAGE") == ["Production API down"]
    assert titles(client, "?q=ops@x.com") == ["Production API down"]
    assert titles(client, "?q=say%20hi") == ["Hello there"]
    assert titles(client, "?q=zzzznomatch") == []


@pytest.mark.parametrize("q", ["%", "_", "'; DROP TABLE tickets;--", "\\"])
def test_search_special_characters_are_literal_and_safe(client, seeded, q):
    r = client.get("/api/tickets", params={"q": q})
    assert r.status_code == 200 and r.json()["total"] == 0
    assert client.get("/api/tickets").json()["total"] == 3  # table survived


def test_sort_orders(client, seeded):
    assert titles(client, "?sort=priority")[0] == "Production API down"
    assert titles(client, "?sort=priority")[-1] == "Hello there"
    assert titles(client, "?sort=oldest")[0] == "Charged twice for subscription"
    assert titles(client, "?sort=newest")[0] == "Hello there"


def test_pagination(client):
    for i in range(5):
        make(client, title=f"Ticket number {i}")
    page1 = client.get("/api/tickets?limit=2&offset=0").json()
    page3 = client.get("/api/tickets?limit=2&offset=4").json()
    assert page1["total"] == 5 and len(page1["items"]) == 2 and len(page3["items"]) == 1
    assert client.get("/api/tickets?offset=50").json()["items"] == []


@pytest.mark.parametrize("qs", ["?limit=0", "?limit=101", "?offset=-1", "?sort=random", "?limit=abc"])
def test_list_rejects_bad_params(client, qs):
    assert client.get("/api/tickets" + qs).status_code == 422


# ---- stats ----
def test_stats_match_data(client, seeded):
    s = client.get("/api/stats").json()
    assert s["total"] == 3 and s["open_critical"] == 1
    assert s["by_status"] == {"open": 2, "closed": 1}
    assert s["by_priority"]["Critical"] == 1
    assert len(s["last7"]) == 7 and sum(d["count"] for d in s["last7"]) == 3
    client.patch(f"/api/tickets/{seeded['outage']}", json={"status": "resolved"})
    assert client.get("/api/stats").json()["open_critical"] == 0


def test_stats_empty_db(client):
    s = client.get("/api/stats").json()
    assert s["total"] == 0 and s["by_status"] == {} and len(s["last7"]) == 7
