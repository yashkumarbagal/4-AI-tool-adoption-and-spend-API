"""Cleaning-rule tests on small synthetic exports. No network, no server needed."""
from datetime import date

import pytest

from app import analytics
from app.cleaning import DataProblem, clean_all

PEOPLE = "user_id,name,org_unit_id,role,location\n{rows}\n"
ORGS = ("org_unit_id,name,parent_id,level\nORG01,Co,,L3\nORG02,Dept,ORG01,L4\nORG03,Team,ORG02,L6\n")
PRICES = "tool,tier,monthly_price_usd\nA,standard,30\nB,standard,\n"
SEATS = "user_id,tool,tier,granted_on,revoked_on\n{rows}\n"
EVENTS = "user_id,tool,event_type,event_ts\n{rows}\n"


def write(folder, people, seats, events, prices=PRICES, orgs=ORGS):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "people.csv").write_text(PEOPLE.format(rows=people))
    (folder / "org_units.csv").write_text(orgs)
    (folder / "price_list.csv").write_text(prices)
    (folder / "seats.csv").write_text(SEATS.format(rows=seats))
    (folder / "activity_events.csv").write_text(EVENTS.format(rows=events))


def use(monkeypatch, folder):
    monkeypatch.setattr(analytics, "DATA_DIR", folder)
    analytics.load_data.cache_clear()


def test_flat_and_raw_layouts_both_load(tmp_path):
    for sub in (tmp_path / "flat", tmp_path / "nested" / "raw"):
        write(sub, "U1,Ann,ORG03,Dev,Pune", "U1,A,standard,2026-07-01,", "U1,A,chat,2026-07-02 10:00:00")
    assert len(clean_all(tmp_path / "flat").cleaned["seats"]) == 1
    assert len(clean_all(tmp_path / "nested").cleaned["seats"]) == 1


def test_missing_file_is_a_clear_error(tmp_path):
    with pytest.raises(DataProblem):
        clean_all(tmp_path)


def test_messy_ids_dates_and_duplicates(tmp_path):
    write(tmp_path,
          " u1 ,Ann,org03,dev,pune\nU1,Ann,ORG03,Dev,Pune\nU2,Bo,ORG03,,",
          " u1 ,tool a,STANDARD,01/07/2026,\nU2,A,standard,2026-07-01T00:00:00,",
          "u1,A,chat,2026-07-02 10:00:00\nU1,a,CHAT,2026-07-02T10:00:00+05:30\nU9,A,chat,2026-07-02 10:00:00")
    result = clean_all(tmp_path)
    assert list(result.cleaned["people"]["user_id"]) == ["U1", "U2"]  # duplicate dropped, blank role kept
    assert len(result.cleaned["seats"]) == 2                       # both date styles parsed
    assert len(result.cleaned["events"]) == 1                      # dup + unknown user rejected
    assert result.report["reconciled"].all()


def test_overlapping_seats_are_never_charged_twice(tmp_path, monkeypatch):
    write(tmp_path, "U1,Ann,ORG03,Dev,Pune",
          "U1,A,standard,2026-07-01,2026-07-11\nU1,A,standard,2026-07-06,2026-07-21\nU1,A,standard,2026-07-08,2026-07-10",
          "U1,A,chat,2026-07-02 10:00:00")
    use(monkeypatch, tmp_path)
    summary, _ = analytics.calculate(date(2026, 7, 1), date(2026, 7, 31))
    assert summary["spend"] == 20.0  # July 1-20 = 20 days at 30/30, no double charge


def test_unknown_tier_keeps_seat_but_not_price(tmp_path, monkeypatch):
    write(tmp_path, "U1,Ann,ORG03,Dev,Pune", "U1,A,gold,2026-07-01,", "U1,A,chat,2026-07-02 10:00:00")
    use(monkeypatch, tmp_path)
    summary, tools = analytics.calculate(date(2026, 7, 1), date(2026, 7, 30))
    assert summary["licensed_users"] == 1 and summary["active_users"] == 1
    assert summary["spend"] == 0.0 and tools[0]["spend"] == 0.0


def test_unpriced_tool_is_null_but_still_counted(tmp_path, monkeypatch):
    write(tmp_path, "U1,Ann,ORG03,Dev,Pune", "U1,B,standard,2026-07-01,", "U1,B,chat,2026-07-02 10:00:00")
    use(monkeypatch, tmp_path)
    summary, tools = analytics.calculate(date(2026, 7, 1), date(2026, 7, 30))
    row = {r["tool"]: r for r in tools}["B"]
    assert (row["spend"], row["idle_spend"], row["cost_per_active"]) == (None, None, None)
    assert summary["licensed_users"] == 1 and summary["spend"] == 0.0


def test_org_filter_includes_descendants_and_unknown_org_raises(tmp_path, monkeypatch):
    write(tmp_path, "U1,Ann,ORG03,Dev,Pune\nU2,Bo,ORG01,Dev,Pune",
          "U1,A,standard,2026-07-01,\nU2,A,standard,2026-07-01,", "")
    use(monkeypatch, tmp_path)
    assert analytics.calculate(date(2026, 7, 1), date(2026, 7, 30), "ORG02")[0]["licensed_users"] == 1
    assert analytics.calculate(date(2026, 7, 1), date(2026, 7, 30), "org01")[0]["licensed_users"] == 2
    with pytest.raises(KeyError):
        analytics.calculate(date(2026, 7, 1), date(2026, 7, 30), "NOPE")


def test_event_on_revoked_day_does_not_count(tmp_path, monkeypatch):
    write(tmp_path, "U1,Ann,ORG03,Dev,Pune", "U1,A,standard,2026-07-01,2026-07-10",
          "U1,A,chat,2026-07-10 09:00:00")
    use(monkeypatch, tmp_path)
    summary, _ = analytics.calculate(date(2026, 7, 1), date(2026, 7, 31))
    assert summary["active_users"] == 0 and summary["idle_spend"] == 9.0
