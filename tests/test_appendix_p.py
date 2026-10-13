from datetime import date

import pandas as pd

from app import analytics


def test_appendix_p_worked_example(monkeypatch):
    # Appendix P: P1 has A for all 30 days and C for 10 days; P2's A
    # seat ends on July 16, so July 1-15 are charged. Only P1 used A.
    people = pd.DataFrame([
        {"user_id": "P1", "org_unit_id": "ORG01"},
        {"user_id": "P2", "org_unit_id": "ORG01"},
    ])
    orgs = pd.DataFrame([
        {"org_unit_id": "ORG01", "parent_id": pd.NA},
    ])
    seats = pd.DataFrame([
        {"user_id": "P1", "tool": "A", "tier": "standard",
         "granted_on": date(2026, 3, 1), "revoked_on": None},
        {"user_id": "P1", "tool": "C", "tier": "standard",
         "granted_on": date(2026, 7, 21), "revoked_on": None},
        {"user_id": "P2", "tool": "A", "tier": "standard",
         "granted_on": date(2026, 3, 1), "revoked_on": date(2026, 7, 16)},
    ])
    prices = pd.DataFrame([
        {"tool": "A", "tier": "standard", "monthly_price_usd": 19.0},
        {"tool": "C", "tier": "standard", "monthly_price_usd": 30.0},
        {"tool": "E", "tier": "standard", "monthly_price_usd": float("nan")},
    ])
    events = pd.DataFrame([
        {"user_id": "P1", "tool": "A", "event_ts": pd.Timestamp("2026-07-25 10:00:00")},
    ])
    monkeypatch.setattr(analytics, "load_data", lambda: {
        "people": people, "orgs": orgs, "seats": seats,
        "prices": prices, "events": events,
    })

    summary, tools = analytics.calculate(date(2026, 7, 1), date(2026, 7, 30))
    assert summary == {
        "licensed_users": 2,
        "active_users": 1,
        "engagement_pct": 50.0,
        "spend": 38.5,
        "idle_spend": 19.5,
    }
    by_tool = {row["tool"]: row for row in tools}
    assert by_tool["A"]["licensed_users"] == 2
    assert by_tool["A"]["active_users"] == 1
    assert by_tool["A"]["spend"] == 28.5
    assert by_tool["A"]["idle_spend"] == 9.5
    assert by_tool["C"]["spend"] == 10.0
    assert by_tool["C"]["idle_spend"] == 10.0
    assert by_tool["E"]["spend"] is None
    assert by_tool["E"]["idle_spend"] is None
    assert by_tool["E"]["cost_per_active"] is None


def test_event_outside_held_period_does_not_count(monkeypatch):
    people = pd.DataFrame([{"user_id": "P1", "org_unit_id": "ORG01"}])
    orgs = pd.DataFrame([{"org_unit_id": "ORG01", "parent_id": pd.NA}])
    seats = pd.DataFrame([{"user_id": "P1", "tool": "A", "tier": "standard",
                           "granted_on": date(2026, 7, 1), "revoked_on": date(2026, 7, 10)}])
    prices = pd.DataFrame([{"tool": "A", "tier": "standard", "monthly_price_usd": 30.0}])
    events = pd.DataFrame([{"user_id": "P1", "tool": "A",
                            "event_ts": pd.Timestamp("2026-07-10 12:00:00")}])
    monkeypatch.setattr(analytics, "load_data", lambda: {
        "people": people, "orgs": orgs, "seats": seats,
        "prices": prices, "events": events,
    })

    summary, tools = analytics.calculate(date(2026, 7, 1), date(2026, 7, 10))
    assert summary["licensed_users"] == 1
    assert summary["active_users"] == 0  # July 10 is the first day without the seat
    assert summary["spend"] == 9.0  # Nine held days: July 1 through July 9
    assert tools[0]["idle_spend"] == 9.0
