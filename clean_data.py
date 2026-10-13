from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "cleaned"
REJECTED = OUT / "rejected"
OUT.mkdir(parents=True, exist_ok=True)
REJECTED.mkdir(parents=True, exist_ok=True)


def text_columns(df, columns):
    for col in columns:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace("", pd.NA)
    return df


def save(df, name):
    df.to_csv(OUT / name, index=False)


def main():


    # Organizations Data
    org = pd.read_csv(RAW / "org_units.csv", dtype="string")
    org = text_columns(org, ["org_unit_id", "name", "parent_id", "level"])
    org["org_unit_id"] = org["org_unit_id"].str.upper()
    org["parent_id"] = org["parent_id"].str.upper()
    org["level"] = org["level"].str.upper()
    org = org.drop_duplicates()
    org_ids = set(org["org_unit_id"].dropna())
    bad_org = (org["org_unit_id"].isna() | org["name"].isna() | org["level"].isna() |
               org["org_unit_id"].duplicated(keep=False) |
               (org["parent_id"].notna() & ~org["parent_id"].isin(org_ids)) |
               (org["org_unit_id"] == org["parent_id"]).fillna(False))
    org.loc[bad_org].to_csv(REJECTED / "org_units.csv", index=False)
    org = org.loc[~bad_org].copy()
    save(org, "org_units.csv")



    # People Data
    people = pd.read_csv(RAW / "people.csv", dtype="string")
    people = text_columns(people, ["user_id", "name", "org_unit_id", "role", "location"])
    people["user_id"] = people["user_id"].str.upper()
    people["org_unit_id"] = people["org_unit_id"].str.upper()
    people["role"] = people["role"].str.title()
    people["location"] = people["location"].str.title()
    people = people.drop_duplicates()
    bad_people = (people["user_id"].isna() | people["name"].isna() | people["org_unit_id"].isna() |
                  people["role"].isna() | people["location"].isna() |
                  ~people["org_unit_id"].isin(set(org["org_unit_id"])) |
                  people["user_id"].duplicated(keep=False))
    people.loc[bad_people].to_csv(REJECTED / "people.csv", index=False)
    people = people.loc[~bad_people].copy()
    save(people, "people.csv")



    # Price list Data : keep unknown prices - missing (not replace with 0 )
    prices = pd.read_csv(RAW / "price_list.csv")
    prices = text_columns(prices, ["tool", "tier"])
    prices["tool"] = prices["tool"].str.upper()
    prices["tier"] = prices["tier"].str.lower()
    prices["monthly_price_usd"] = pd.to_numeric(prices["monthly_price_usd"], errors="coerce")
    bad_prices = (prices["tool"].isna() | prices["tier"].isna() |
                  prices.duplicated(["tool", "tier"], keep=False) |
                  (prices["monthly_price_usd"].notna() & (prices["monthly_price_usd"] < 0)))
    prices.loc[bad_prices].to_csv(REJECTED / "price_list.csv", index=False)
    prices = prices.loc[~bad_prices].copy()
    save(prices, "price_list.csv")



    # Seats: blank revoked_on -> seat hasn't revoked.
    seats_raw = pd.read_csv(RAW / "seats.csv", dtype="string")
    seats = text_columns(seats_raw.copy(), ["user_id", "tool", "tier", "granted_on", "revoked_on"])
    seats["user_id"] = seats["user_id"].str.upper()
    seats["tool"] = seats["tool"].str.upper()
    seats["tier"] = seats["tier"].str.lower()
    original_grant = seats["granted_on"].copy()
    original_revoke = seats["revoked_on"].copy()
    seats["granted_on"] = pd.to_datetime(original_grant, errors="coerce")
    seats["revoked_on"] = pd.to_datetime(original_revoke, errors="coerce")
    valid_pairs = set(zip(prices["tool"], prices["tier"]))
    bad_seats = (seats["user_id"].isna() | seats["tool"].isna() | seats["tier"].isna() |
                 ~seats["user_id"].isin(set(people["user_id"])) |
                 ~seats.apply(lambda r: (r["tool"], r["tier"]) in valid_pairs, axis=1) |
                 seats["granted_on"].isna() |
                 (original_revoke.notna() & seats["revoked_on"].isna()) |
                 (seats["revoked_on"].notna() & (seats["revoked_on"] < seats["granted_on"])))
    seats.loc[bad_seats].to_csv(REJECTED / "seats.csv", index=False)
    seats = seats.loc[~bad_seats].drop_duplicates().copy()
    for col in ["granted_on", "revoked_on"]:
        seats[col] = seats[col].dt.strftime("%Y-%m-%d")
    save(seats, "seats.csv")



    # Events: 1->remove exact duplicate rows 2->reject invalid references/timestamps.
    events = pd.read_csv(RAW / "activity_events.csv", dtype="string")
    events = text_columns(events, ["user_id", "tool", "event_type", "event_ts"])
    events["user_id"] = events["user_id"].str.upper()
    events["tool"] = events["tool"].str.upper()
    events["event_type"] = events["event_type"].str.lower()
    events["event_ts"] = pd.to_datetime(events["event_ts"], errors="coerce")
    bad_events = (events["user_id"].isna() | events["tool"].isna() | events["event_type"].isna() |
                  events["event_ts"].isna() | ~events["user_id"].isin(set(people["user_id"])) |
                  ~events["tool"].isin(set(prices["tool"])) )
    events.loc[bad_events].to_csv(REJECTED / "activity_events.csv", index=False)
    events = events.loc[~bad_events].drop_duplicates().copy()
    events["event_ts"] = events["event_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
    save(events, "activity_events.csv")



    # Quality report
    report = []
    for filename in ["people.csv", "org_units.csv", "seats.csv", "price_list.csv", "activity_events.csv"]:
        raw_df = pd.read_csv(RAW / filename)
        clean_df = pd.read_csv(OUT / filename)
        rejected_path = REJECTED / filename
        rejected_count = len(pd.read_csv(rejected_path)) if rejected_path.exists() else 0
        report.append({"file": filename, "raw_rows": len(raw_df), "clean_rows": len(clean_df),
                       "rejected_rows": rejected_count, "remaining_exact_duplicates": int(clean_df.duplicated().sum()),
                       "missing_cells": int(clean_df.isna().sum().sum())})
    pd.DataFrame(report).to_csv(OUT / "cleaning_report.csv", index=False)
    print(pd.DataFrame(report).to_string(index=False))
    print(f"\nClean files saved to: {OUT}")
    print(f"Rejected records saved to: {REJECTED}")

if __name__ == "__main__":
    main()
