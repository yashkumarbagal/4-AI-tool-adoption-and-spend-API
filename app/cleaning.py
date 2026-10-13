"""Rule-based cleaning of the five Helix Labs exports.

Every rule works on the *shape* of a problem (case, whitespace, date format,
duplicates, unknown references ...), never on specific rows, so it also
works on a replacement export of the same files.

Source files are looked up per file in ``data/<file>`` first and then in
``data/raw/<file>``. Cleaned/rejected output is only an audit trail: the API
cleans the source files itself at start-up and never reads ``data/cleaned``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

TOOLS = ["A", "B", "C", "D", "E"]

REQUIRED = {
    "people.csv": ["user_id", "org_unit_id"],
    "org_units.csv": ["org_unit_id", "parent_id"],
    "seats.csv": ["user_id", "tool", "granted_on", "revoked_on"],
    "price_list.csv": ["tool", "tier", "monthly_price_usd"],
    "activity_events.csv": ["user_id", "tool", "event_ts"],
}
OPTIONAL = {
    "people.csv": ["name", "role", "location"],
    "org_units.csv": ["name", "level"],
    "seats.csv": ["tier"],
    "price_list.csv": [],
    "activity_events.csv": ["event_type"],
}
NULL_TOKENS = ["", "nan", "none", "null", "n/a", "na", "nat"]

# Timezone designators at the end of a timestamp ("Z", "+05:30", "+0530").
# event_ts is local time, so we keep the wall-clock reading and drop the suffix.
_TZ_SUFFIX = r"(?<=\d{2})(?:\s*Z|\s*[+-]\d{2}:\d{2}|\s*[+-]\d{4})$"
_OPEN_END = pd.Timestamp("2200-01-01")


class DataProblem(ValueError):
    """Raised when a required source file or column is missing."""


@dataclass
class CleanResult:
    cleaned: dict
    rejected: dict
    report: pd.DataFrame


# --------------------------------------------------------------------------
# Reading and small helpers
# --------------------------------------------------------------------------
def read_source(data_dir: Path, name: str) -> pd.DataFrame:
    """Read one source CSV as text from data/ or data/raw/."""
    path = next((p for p in (data_dir / name, data_dir / "raw" / name) if p.exists()), None)
    if path is None:
        raise DataProblem(f"Missing required data file: {name}")
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        df = pd.DataFrame(columns=REQUIRED[name])
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED[name] if c not in df.columns]
    if missing:
        raise DataProblem(f"{name} is missing columns: {', '.join(missing)}")
    for col in OPTIONAL[name]:
        if col not in df.columns:
            df[col] = ""
    return df.reset_index(drop=True)


def _text(series: pd.Series) -> pd.Series:
    """Trim spaces and turn blank / null-like tokens into real missing values."""
    s = series.astype("string").str.strip()
    return s.mask(s.str.lower().isin(NULL_TOKENS))


def _id(series: pd.Series) -> pd.Series:
    return _text(series).str.upper()


def _tool(series: pd.Series) -> pd.Series:
    """'a', ' A ', 'Tool A', 'TOOL_A' -> 'A'. Anything else -> missing."""
    s = _text(series).str.upper()
    return s.str.extract(r"^(?:TOOL[\s_\-]*)?([A-Z])$", expand=False)


def _datetime(series: pd.Series) -> pd.Series:
    """Parse timestamps/dates in any common layout; unparseable -> NaT."""
    s = _text(series).str.replace(_TZ_SUFFIX, "", regex=True)
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        todo = out.isna() & s.notna()
        if not todo.any():
            break
        out = out.fillna(pd.to_datetime(s[todo], format=fmt, errors="coerce"))
    todo = out.isna() & s.notna()
    if todo.any():
        try:
            out = out.fillna(pd.to_datetime(s[todo], format="mixed", errors="coerce"))
        except (ValueError, TypeError):
            pass
    if getattr(out.dt, "tz", None) is not None:
        out = out.dt.tz_localize(None)
    return out


def _price(series: pd.Series) -> pd.Series:
    s = _text(series).str.replace(r"[^0-9.\-]", "", regex=True)
    out = pd.to_numeric(s, errors="coerce")
    return out.where(out >= 0)  # negative prices are invalid -> unknown


def _split(df: pd.DataFrame, bad: pd.Series, reason: str, rejected: list) -> pd.DataFrame:
    """Move rows where ``bad`` is True into ``rejected`` and return the rest."""
    bad = bad.fillna(False).astype(bool)
    if bad.any():
        rejected.append(df[bad].assign(reject_reason=reason))
    return df[~bad]


def _collect(rejected: list, columns) -> pd.DataFrame:
    if rejected:
        return pd.concat(rejected).sort_index()
    return pd.DataFrame(columns=list(columns) + ["reject_reason"])


# --------------------------------------------------------------------------
# One cleaner per file
# --------------------------------------------------------------------------
def clean_orgs(raw: pd.DataFrame):
    df = raw.copy()
    df["org_unit_id"] = _id(raw["org_unit_id"])
    df["parent_id"] = _id(raw["parent_id"])
    df["name"] = _text(raw["name"])
    df["level"] = _id(raw["level"])
    rej: list = []
    df = _split(df, df["org_unit_id"].isna(), "missing org_unit_id", rej)
    df = _split(df, df.duplicated("org_unit_id", keep="first"), "duplicate org_unit_id", rej)
    # A unit that lists itself as parent is treated as a root.
    df.loc[df["parent_id"] == df["org_unit_id"], "parent_id"] = pd.NA
    return df, _collect(rej, raw.columns)


def clean_prices(raw: pd.DataFrame):
    df = raw.copy()
    df["tool"] = _tool(raw["tool"])
    df["tier"] = _text(raw["tier"]).str.lower()
    df["monthly_price_usd"] = _price(raw["monthly_price_usd"])
    rej: list = []
    df = _split(df, ~df["tool"].isin(TOOLS), "tool missing or not A-E", rej)
    df = _split(df, df["tier"].isna(), "missing tier", rej)
    # Duplicate tool/tier: keep a priced row over a blank one, else the last row.
    df["_priced"] = df["monthly_price_usd"].notna()
    ordered = df.sort_values("_priced", kind="stable")
    dup = ordered.duplicated(["tool", "tier"], keep="last").reindex(df.index)
    df = _split(df, dup, "duplicate tool/tier", rej).drop(columns="_priced")
    # A blank price is kept as missing (unpriced), never as zero.
    return df, _collect(rej, raw.columns)


def clean_people(raw: pd.DataFrame):
    df = raw.copy()
    df["user_id"] = _id(raw["user_id"])
    df["org_unit_id"] = _id(raw["org_unit_id"])
    df["name"] = _text(raw["name"])
    df["role"] = _text(raw["role"])
    df["location"] = _text(raw["location"])
    rej: list = []
    df = _split(df, df["user_id"].isna(), "missing user_id", rej)
    df = _split(df, df.duplicated("user_id", keep="first"), "duplicate user_id", rej)
    # People with a blank/unknown team are still Helix developers: they count
    # company-wide and simply never match an org filter.
    return df, _collect(rej, raw.columns)


def _resolve_overlaps(seats: pd.DataFrame):
    """One person has at most one seat per tool: never charge a day twice.

    Rows for the same user+tool are walked in grant order. A row inside
    days already covered is dropped; a partly overlapping row starts on the
    first uncovered day.
    """
    order = seats.sort_values(["user_id", "tool", "granted_on", "revoked_on"],
                              na_position="last", kind="stable")
    keep, drop, new_start = [], [], {}
    last_key, cover_end = None, None
    for idx, user, tool, granted, revoked in zip(order.index, order["user_id"], order["tool"],
                                                 order["granted_on"], order["revoked_on"]):
        if (user, tool) != last_key:
            last_key, cover_end = (user, tool), None
        end = _OPEN_END if pd.isna(revoked) else revoked
        if cover_end is not None and granted < cover_end:
            if end <= cover_end:
                drop.append(idx)
                continue
            new_start[idx] = cover_end
        keep.append(idx)
        cover_end = end if cover_end is None else max(cover_end, end)
    out = seats.loc[keep].copy()
    for idx, start in new_start.items():
        out.loc[idx, "granted_on"] = start
    rejected = seats.loc[drop].assign(reject_reason="overlapping duplicate seat for same user and tool")
    return out.sort_index(), rejected


def clean_seats(raw: pd.DataFrame, people_ids: set):
    df = raw.copy()
    df["user_id"] = _id(raw["user_id"])
    df["tool"] = _tool(raw["tool"])
    df["tier"] = _text(raw["tier"]).str.lower()
    df["granted_on"] = _datetime(raw["granted_on"]).dt.normalize()
    df["revoked_on"] = _datetime(raw["revoked_on"]).dt.normalize()
    rev_blank = _text(raw["revoked_on"]).isna()  # blank revoked_on = seat still held
    rej: list = []
    df = _split(df, df["user_id"].isna(), "missing user_id", rej)
    df = _split(df, ~df["tool"].isin(TOOLS), "tool missing or not A-E", rej)
    df = _split(df, ~df["user_id"].isin(list(people_ids)), "user not in people.csv", rej)
    df = _split(df, df["granted_on"].isna(), "missing or invalid granted_on", rej)
    df = _split(df, df["revoked_on"].isna() & ~rev_blank.reindex(df.index), "invalid revoked_on", rej)
    df = _split(df, df["revoked_on"] < df["granted_on"], "revoked_on before granted_on", rej)
    df = _split(df, df.duplicated(["user_id", "tool", "tier", "granted_on", "revoked_on"], keep="first"),
                "exact duplicate seat", rej)
    df, overlaps = _resolve_overlaps(df)
    if len(overlaps):
        rej.append(overlaps)
    # A tier that is not in the price list is kept: the seat still counts as
    # licensed, its price is simply unknown (excluded from spend).
    return df, _collect(rej, raw.columns)


def clean_events(raw: pd.DataFrame, people_ids: set):
    df = raw.copy()
    df["user_id"] = _id(raw["user_id"])
    df["tool"] = _tool(raw["tool"])
    df["event_type"] = _text(raw["event_type"]).str.lower()
    df["event_ts"] = _datetime(raw["event_ts"])  # local wall-clock time
    rej: list = []
    df = _split(df, df["user_id"].isna(), "missing user_id", rej)
    df = _split(df, ~df["tool"].isin(TOOLS), "tool missing or not A-E", rej)
    df = _split(df, df["event_ts"].isna(), "missing or invalid event_ts", rej)
    df = _split(df, ~df["user_id"].isin(list(people_ids)), "user not in people.csv", rej)
    df = _split(df, df.duplicated(["user_id", "tool", "event_type", "event_ts"], keep="first"),
                "exact duplicate event", rej)
    return df, _collect(rej, raw.columns)


# --------------------------------------------------------------------------
# Whole pipeline
# --------------------------------------------------------------------------
def clean_all(data_dir: Path) -> CleanResult:
    data_dir = Path(data_dir)
    raw = {name: read_source(data_dir, name) for name in REQUIRED}

    orgs, rej_orgs = clean_orgs(raw["org_units.csv"])
    prices, rej_prices = clean_prices(raw["price_list.csv"])
    people, rej_people = clean_people(raw["people.csv"])
    people_ids = set(people["user_id"])
    seats, rej_seats = clean_seats(raw["seats.csv"], people_ids)
    events, rej_events = clean_events(raw["activity_events.csv"], people_ids)

    cleaned = {"people": people, "orgs": orgs, "seats": seats, "prices": prices, "events": events}
    rejected = {"people": rej_people, "orgs": rej_orgs, "seats": rej_seats,
                "prices": rej_prices, "events": rej_events}
    file_of = {"people": "people.csv", "orgs": "org_units.csv", "seats": "seats.csv",
               "prices": "price_list.csv", "events": "activity_events.csv"}

    rows = []
    for key, fname in file_of.items():
        raw_rows, clean_rows, rej_rows = len(raw[fname]), len(cleaned[key]), len(rejected[key])
        reasons = rejected[key]["reject_reason"].value_counts().to_dict() if rej_rows else {}
        rows.append({
            "file": fname, "raw_rows": raw_rows, "clean_rows": clean_rows, "rejected_rows": rej_rows,
            "reconciled": raw_rows == clean_rows + rej_rows,
            "reject_reasons": "; ".join(f"{k}: {v}" for k, v in reasons.items()),
        })
    return CleanResult(cleaned, rejected, pd.DataFrame(rows))


def write_outputs(result: CleanResult, out_dir: Path) -> None:
    """Write cleaned CSVs, rejected rows and the quality report (audit trail)."""
    out_dir = Path(out_dir)
    rej_dir = out_dir / "rejected"
    rej_dir.mkdir(parents=True, exist_ok=True)
    for old in rej_dir.glob("*.csv"):
        old.unlink()
    file_of = {"people": "people.csv", "orgs": "org_units.csv", "seats": "seats.csv",
               "prices": "price_list.csv", "events": "activity_events.csv"}
    for key, fname in file_of.items():
        clean = result.cleaned[key].copy()
        for col in ("granted_on", "revoked_on"):
            if col in clean:
                clean[col] = clean[col].dt.strftime("%Y-%m-%d")
        if "event_ts" in clean:
            clean["event_ts"] = clean["event_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
        clean.to_csv(out_dir / fname, index=False)
        rejected = result.rejected[key]
        if len(rejected):
            rejected.to_csv(rej_dir / fname, index=False)
    result.report.to_csv(out_dir / "cleaning_report.csv", index=False)
