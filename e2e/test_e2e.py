"""End-to-end test through the real UI. Assumes the stack is up (docker compose up)
and ANTHROPIC_API_KEY is unset, so the deterministic rule-based analyser runs."""
import os
import uuid

from playwright.sync_api import Page, expect

BASE = os.getenv("E2E_BASE_URL", "http://localhost:5173")


def create_ticket(page: Page, title: str, description: str):
    page.get_by_role("button", name="New ticket").click()
    page.get_by_label("Customer email").fill("e2e@example.com")
    page.get_by_label("Title").fill(title)
    page.get_by_label("Description").fill(description)
    page.get_by_role("button", name="Create ticket").click()


def test_create_triage_search_and_dashboard(page: Page):
    tag = uuid.uuid4().hex[:8]
    title = f"Charged twice for subscription {tag}"
    page.goto(BASE)

    create_ticket(page, title, "I was charged twice this month. This is unacceptable and I am frustrated!")

    page.get_by_label("Search tickets").fill(tag)
    row = page.get_by_test_id("ticket-row").filter(has_text=tag)
    expect(row).to_have_count(1)
    expect(row).to_contain_text("Billing")
    expect(row).to_contain_text("High")
    expect(row).to_contain_text("Negative")

    row.click()
    expect(page.get_by_test_id("suggestion")).to_contain_text("refund")
    page.get_by_test_id("status-select").select_option("resolved")
    expect(row).to_contain_text("resolved")

    page.get_by_label("Status filter").select_option("open")
    expect(page.get_by_test_id("ticket-row").filter(has_text=tag)).to_have_count(0)

    page.get_by_role("button", name="Dashboard").click()
    expect(page.get_by_test_id("kpi-total")).not_to_have_text("0")


def test_critical_ticket_counts_on_dashboard(page: Page):
    tag = uuid.uuid4().hex[:8]
    page.goto(BASE)
    create_ticket(page, f"Production outage {tag}", "Complete outage in production, all users get 500 errors.")
    page.get_by_label("Search tickets").fill(tag)
    expect(page.get_by_test_id("ticket-row").filter(has_text=tag)).to_contain_text("Critical")
    page.get_by_role("button", name="Dashboard").click()
    expect(page.get_by_test_id("kpi-critical")).not_to_have_text("0")


def test_invalid_email_is_blocked(page: Page):
    page.goto(BASE)
    page.get_by_role("button", name="New ticket").click()
    page.get_by_label("Customer email").fill("not-an-email")
    page.get_by_label("Title").fill("Hello")
    page.get_by_label("Description").fill("Long enough description here.")
    page.get_by_role("button", name="Create ticket").click()
    expect(page.get_by_role("heading", name="New ticket")).to_be_visible()
