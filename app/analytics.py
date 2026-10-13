from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .cleaning import TOOLS, DataProblem, clean_all  # noqa: F401  (DataProblem re-exported)

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


@lru_cache(maxsize=1)
def load_data() -> dict[str, pd.DataFrame]:
    """Clean the source CSVs (data/ or data/raw/) in memory. No network calls."""
    result = clean_all(DATA_DIR)
    return dict(result.cleaned)


def _norm(value) -> str:
    return str(value).strip().upper()


def descendants(org_id: str, orgs: pd.DataFrame) -> set[str]:
    """The org itself plus every unit beneath it, at any depth."""
    org_id = _norm(org_id)
    known = {_norm(v) for v in orgs["org_unit_id"].dropna()}
    if org_id not in known:
        raise KeyError(org_id)
    children: dict[str, list[str]] = {}
    for child, parent in zip(orgs["org_unit_id"], orgs["parent_id"]):
        if pd.notna(child) and pd.notna(parent):
            children.setdefault(_norm(parent), []).append(_norm(child))
    seen, stack = {org_id}, [org_id]
    while stack:
        for kid in children.get(stack.pop(), []):
            if kid not in seen:
                seen.add(kid)
                stack.append(kid)
    return seen


def _ids(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.upper()


def calculate(start: date, end: date, org: str | None = None) -> tuple[dict, list[dict]]:
    """Inclusive date window [start, end], optional org (with all descendants)."""
    if start > end:
        raise ValueError("start date must be on or before end date")

    data = load_data()
    people, orgs, prices = data["people"], data["orgs"], data["prices"]

    # ---- who counts -------------------------------------------------------
    people_ids = _ids(people["user_id"])
    if org is not None and str(org).strip():
        org_ids = descendants(str(org), orgs)  # KeyError -> unknown org (404)
        in_org = _ids(people["org_unit_id"]).isin(org_ids)
        allowed = set(people_ids[in_org])
    else:
        allowed = set(people_ids)

    # ---- seats held in the window ----------------------------------------
    seats = data["seats"].copy()
    seats["user_id"] = _ids(seats["user_id"])
    seats["tool"] = _ids(seats["tool"])
    seats["tier"] = seats["tier"].astype(str).str.strip().str.lower()
    seats = seats[seats["user_id"].isin(allowed) & seats["tool"].isin(TOOLS)]

    win_start, win_end = pd.Timestamp(start), pd.Timestamp(end)
    granted = pd.to_datetime(seats["granted_on"], errors="coerce")
    revoked = pd.to_datetime(seats["revoked_on"], errors="coerce")
    seats = seats[granted.notna()]
    granted, revoked = granted[granted.notna()], revoked[granted.notna()]

    # A seat held from granted_on up to the day BEFORE revoked_on
    first_day = granted.clip(lower=win_start)
    last_day = (revoked - pd.Timedelta(days=1)).fillna(win_end).clip(upper=win_end)
    held = pd.DataFrame({
        "user_id": seats["user_id"], "tool": seats["tool"], "tier": seats["tier"],
        "first": first_day, "last": last_day,
        "days": (last_day - first_day).dt.days + 1,
    })
    held = held[held["days"] > 0].reset_index(drop=True)

    # ---- usage that counts: only on days person held that tool --------
    events = data["events"][["user_id", "tool", "event_ts"]].copy()
    events["user_id"] = _ids(events["user_id"])
    events["tool"] = _ids(events["tool"])
    events["day"] = pd.to_datetime(events["event_ts"], errors="coerce").dt.normalize()
    events = events[events["user_id"].isin(allowed) & events["tool"].isin(TOOLS)
                    & events["day"].between(win_start, win_end)]
    events = events[["user_id", "tool", "day"]].drop_duplicates()
    joined = events.merge(held[["user_id", "tool", "first", "last"]], on=["user_id", "tool"])
    joined = joined[(joined["day"] >= joined["first"]) & (joined["day"] <= joined["last"])]
    active_pairs = set(zip(joined["user_id"], joined["tool"]))
    held["active"] = [(u, t) in active_pairs for u, t in zip(held["user_id"], held["tool"])]

    # ---- money: monthly price covers 30 days -- unpriced stays out ----------
    price_map: dict[tuple[str, str], float] = {}
    for tool, tier, price in zip(_ids(prices["tool"]),
                                 prices["tier"].astype(str).str.strip().str.lower(),
                                 pd.to_numeric(prices["monthly_price_usd"], errors="coerce")):
        if pd.notna(price) and float(price) >= 0:
            price_map[(tool, tier)] = float(price)
    priced_tools = {tool for tool, _tier in price_map}
    held["cost"] = pd.Series(
        [price_map.get((t, ti)) for t, ti in zip(held["tool"], held["tier"])],
        index=held.index, dtype="float64") * held["days"] / 30.0

    # ---- per tool ---------------------------------------------------------
    tool_rows: list[dict] = []
    for tool in TOOLS:
        h = held[held["tool"] == tool]
        licensed = h["user_id"].nunique()
        active = h.loc[h["active"], "user_id"].nunique()
        row = {"tool": tool, "licensed_users": int(licensed), "active_users": int(active),
               "engagement_pct": round(active / licensed * 100.0, 1) if licensed else 0.0}
        if tool in priced_tools:
            spend = float(h["cost"].sum())
            idle = float(h.loc[~h["active"], "cost"].sum())
            row.update(spend=round(spend, 2), idle_spend=round(idle, 2),
                       cost_per_active=round(spend / active, 2) if active else None)
        else:
            row.update(spend=None, idle_spend=None, cost_per_active=None)
        tool_rows.append(row)

    # ---- company / org summary -------------------------------------------
    licensed_all = held["user_id"].nunique()
    active_all = held.loc[held["active"], "user_id"].nunique()
    priced = held[held["tool"].isin(priced_tools)]
    summary = {
        "licensed_users": int(licensed_all),
        "active_users": int(active_all),
        "engagement_pct": round(active_all / licensed_all * 100.0, 1) if licensed_all else 0.0,
        "spend": round(float(priced["cost"].sum()), 2),  # summed unrounded, rounded once
        "idle_spend": round(float(priced.loc[~priced["active"], "cost"].sum()), 2),
    }
    return summary, tool_rows
