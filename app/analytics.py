"""Local, deterministic calculations for AI tool adoption and spend."""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
TOOLS = ["A", "B", "C", "D", "E"]

REQUIRED = {
    "people.csv": {"user_id", "org_unit_id"},
    "org_units.csv": {"org_unit_id", "parent_id"},
    "seats.csv": {"user_id", "tool", "tier", "granted_on", "revoked_on"},
    "price_list.csv": {"tool", "tier", "monthly_price_usd"},
    "activity_events.csv": {"user_id", "tool", "event_ts"},
}


class DataProblem(ValueError):
    """Raised when a required source file or column is missing."""


def _read_csv(name: str) -> pd.DataFrame:
    """Read a source CSV, supporting both flat data/ and data/raw/ layouts."""
    candidates = [DATA_DIR / name, DATA_DIR / "cleaned" / name, DATA_DIR / "raw" / name, ROOT / name]
    path = next((candidate for candidate in candidates if candidate.exists()), None)
    if path is None:
        raise DataProblem(f"Missing required data file: {name}")

    df = pd.read_csv(path)
    missing = REQUIRED[name] - set(df.columns)
    if missing:
        raise DataProblem(f"{name} is missing columns: {', '.join(sorted(missing))}")

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace("", pd.NA)
    return df


@lru_cache(maxsize=1)
def load_data() -> dict[str, pd.DataFrame]:
    """Load and normalize local source data. No network calls are made."""
    people = _read_csv("people.csv")
    orgs = _read_csv("org_units.csv")
    seats = _read_csv("seats.csv")
    prices = _read_csv("price_list.csv")
    events = _read_csv("activity_events.csv")

    for df, col in [
        (people, "user_id"), (people, "org_unit_id"),
        (orgs, "org_unit_id"), (orgs, "parent_id"),
        (seats, "user_id"), (events, "user_id"),
    ]:
        df[col] = df[col].astype("string").str.strip().str.upper()

    for df in (seats, prices, events):
        df["tool"] = df["tool"].astype("string").str.strip().str.upper()

    seats["tier"] = seats["tier"].astype("string").str.strip().str.lower()
    prices["tier"] = prices["tier"].astype("string").str.strip().str.lower()
    seats["granted_on"] = pd.to_datetime(seats["granted_on"], errors="coerce").dt.date
    seats["revoked_on"] = pd.to_datetime(seats["revoked_on"], errors="coerce").dt.date
    events["event_ts"] = pd.to_datetime(events["event_ts"], errors="coerce")
    prices["monthly_price_usd"] = pd.to_numeric(prices["monthly_price_usd"], errors="coerce")

    # Repeated export rows must not inflate usage counts.
    events = events.drop_duplicates().copy()
    events = events[events["event_ts"].notna()].copy()
    # A missing price means unpriced, not free. Keep it missing.
    prices = prices.drop_duplicates(subset=["tool", "tier"], keep="first").copy()

    return {"people": people, "orgs": orgs, "seats": seats,
            "prices": prices, "events": events}


def descendants(org_id: str, orgs: pd.DataFrame) -> set[str]:
    """Return the requested org and all descendants, including deep levels."""
    known = set(orgs["org_unit_id"].dropna().astype(str))
    if org_id not in known:
        raise KeyError(org_id)
    included = {org_id}
    changed = True
    while changed:
        changed = False
        for _, row in orgs.iterrows():
            child, parent = row.get("org_unit_id"), row.get("parent_id")
            if (pd.notna(child) and pd.notna(parent) and str(parent) in included
                    and str(child) not in included):
                included.add(str(child))
                changed = True
    return included


def _held_days(start: date, end: date, granted: date, revoked: date | None) -> int:
    """Count held days; revoked_on is the first day without the seat."""
    held_end = end if revoked is None else min(end, revoked - timedelta(days=1))
    left = max(start, granted)
    return max(0, (held_end - left).days + 1) if left <= held_end else 0


def calculate(start: date, end: date, org: str | None = None) -> tuple[dict, list[dict]]:
    """Calculate metrics for an inclusive date window using Appendix P rules."""
    if start > end:
        raise ValueError("start date must be on or before end date")

    data = load_data()
    people = data["people"].copy()
    orgs = data["orgs"]
    seats = data["seats"].copy()
    prices = data["prices"]
    events = data["events"].copy()

    # Only people listed in people.csv are Helix Labs employees for this report.
    company_users = set(people["user_id"].dropna().astype(str))
    seats = seats[seats["user_id"].isin(company_users)].copy()
    events = events[events["user_id"].isin(company_users)].copy()

    if org:
        try:
            org_ids = descendants(org.strip().upper(), orgs)
        except KeyError:
            raise KeyError(org)
        allowed_users = set(people.loc[people["org_unit_id"].isin(org_ids), "user_id"].dropna().astype(str))
        seats = seats[seats["user_id"].isin(allowed_users)].copy()
        events = events[events["user_id"].isin(allowed_users)].copy()

    events = events[events["event_ts"].dt.date.between(start, end)].copy()
    price_map: dict[tuple[str, str], float] = {}
    for _, row in prices.iterrows():
        price = row["monthly_price_usd"]
        if pd.notna(price) and float(price) >= 0:
            price_map[(str(row["tool"]), str(row["tier"]))] = float(price)

    # Seat intervals are [granted_on, revoked_on), clipped to the request window.
    held_records: list[dict] = []
    held_intervals: dict[tuple[str, str], list[tuple[date, date]]] = {}
    for _, seat in seats.iterrows():
        granted = seat["granted_on"]
        revoked = seat["revoked_on"]
        if pd.isna(granted):
            continue
        revoked_date = None if pd.isna(revoked) else revoked
        days = _held_days(start, end, granted, revoked_date)
        if days <= 0:
            continue
        user, tool = str(seat["user_id"]), str(seat["tool"])
        held_records.append({"user_id": user, "tool": tool, "tier": str(seat["tier"]),
                             "held_days": days})
        left = max(start, granted)
        right = min(end, revoked_date - timedelta(days=1) if revoked_date else end)
        held_intervals.setdefault((user, tool), []).append((left, right))

    # Usage only counts when the person held that tool on the event's date.
    qualifying_pairs: set[tuple[str, str]] = set()
    for _, event in events.iterrows():
        user, tool = str(event["user_id"]), str(event["tool"])
        event_day = event["event_ts"].date()
        if any(left <= event_day <= right for left, right in held_intervals.get((user, tool), [])):
            qualifying_pairs.add((user, tool))

    tool_rows: list[dict] = []
    for tool in TOOLS:
        tool_seats = [seat for seat in held_records if seat["tool"] == tool]
        licensed_users = {seat["user_id"] for seat in tool_seats}
        active_users = len({user for user, active_tool in qualifying_pairs if active_tool == tool})

        # A tool with no known price at all is unpriced (Tool E in the supplied data).
        # Unknown individual seat prices are excluded rather than silently set to zero.
        has_tool_price = any(price_tool == tool for price_tool, _tier in price_map)
        if not has_tool_price:
            spend_value = idle_value = cost_per_active = None
        else:
            spend_total = 0.0
            idle_total = 0.0
            for seat in tool_seats:
                price = price_map.get((seat["tool"], seat["tier"]))
                if price is None:
                    continue
                seat_cost = float(price) * seat["held_days"] / 30.0
                spend_total += seat_cost
                if (seat["user_id"], tool) not in qualifying_pairs:
                    idle_total += seat_cost
            spend_value = round(spend_total + 1e-10, 2)
            idle_value = round(idle_total + 1e-10, 2)
            cost_per_active = round(spend_total / active_users + 1e-10, 2) if active_users else None

        engagement = round(active_users / len(licensed_users) * 100.0, 1) if licensed_users else 0.0
        tool_rows.append({"tool": tool, "licensed_users": len(licensed_users),
                          "active_users": active_users, "engagement_pct": engagement,
                          "spend": spend_value, "idle_spend": idle_value,
                          "cost_per_active": cost_per_active})

    licensed_summary = {seat["user_id"] for seat in held_records}
    active_summary = {user for user, _tool in qualifying_pairs if user in licensed_summary}
    # Unpriced tools are excluded from the overall spend totals.
    summary_spend = sum(row["spend"] for row in tool_rows if row["spend"] is not None)
    summary_idle = sum(row["idle_spend"] for row in tool_rows if row["idle_spend"] is not None)
    summary = {"licensed_users": len(licensed_summary), "active_users": len(active_summary),
               "engagement_pct": round(len(active_summary) / len(licensed_summary) * 100.0, 1) if licensed_summary else 0.0,
               "spend": round(summary_spend + 1e-10, 2),
               "idle_spend": round(summary_idle + 1e-10, 2)}
    return summary, tool_rows
