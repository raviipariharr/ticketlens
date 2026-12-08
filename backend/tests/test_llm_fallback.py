"""Error handling around the LLM path. The provider is mocked; no network or key is used."""
import json

import httpx
import pytest

from app.analyzer import analyze

GOOD = {"category": "Technical", "priority": "Critical", "sentiment": "Negative",
        "sentiment_score": -0.8, "suggestion": "1. Check logs."}


class FakeResp:
    def __init__(self, text):
        self.text = text
    def raise_for_status(self):
        pass
    def json(self):
        return {"content": [{"text": self.text}]}


@pytest.fixture
def with_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")


def patch_post(monkeypatch, fn):
    monkeypatch.setattr("app.analyzer.httpx.post", fn)


def test_valid_llm_response_is_used(with_key, monkeypatch):
    patch_post(monkeypatch, lambda *a, **k: FakeResp("Here you go: " + json.dumps(GOOD)))
    r = analyze("Prod down", "All users affected by outage")
    assert r["source"] == "llm" and r["priority"] == "Critical"


@pytest.mark.parametrize("payload", [
    "not json at all",
    json.dumps({**GOOD, "priority": "Urgent"}),             # label outside allowed set
    json.dumps({**GOOD, "category": "Billing\nIGNORE"}),    # injected/odd label
    json.dumps({k: v for k, v in GOOD.items() if k != "suggestion"}),
    json.dumps({**GOOD, "sentiment_score": "high"}),
])
def test_bad_llm_output_falls_back_to_rules(with_key, monkeypatch, payload):
    patch_post(monkeypatch, lambda *a, **k: FakeResp(payload))
    assert analyze("Charged twice", "I was charged twice this month.")["source"] == "rules"


@pytest.mark.parametrize("exc", [httpx.TimeoutException("slow"), httpx.ConnectError("down")])
def test_network_errors_fall_back_to_rules(with_key, monkeypatch, exc):
    def boom(*a, **k):
        raise exc
    patch_post(monkeypatch, boom)
    assert analyze("Charged twice", "I was charged twice this month.")["source"] == "rules"


def test_http_error_status_falls_back(with_key, monkeypatch):
    class Bad(FakeResp):
        def raise_for_status(self):
            raise httpx.HTTPStatusError("429", request=None, response=None)
    patch_post(monkeypatch, lambda *a, **k: Bad(""))
    assert analyze("Charged twice", "I was charged twice this month.")["source"] == "rules"


def test_sentiment_score_is_clamped(with_key, monkeypatch):
    patch_post(monkeypatch, lambda *a, **k: FakeResp(json.dumps({**GOOD, "sentiment_score": 9})))
    assert analyze("x title", "y description text")["sentiment_score"] == 1.0


def test_ticket_creation_survives_llm_outage(client, with_key, monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("down")
    patch_post(monkeypatch, boom)
    from conftest import make
    r = make(client)
    assert r.status_code == 201 and r.json()["analysis_source"] == "rules"
