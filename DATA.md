# Data sourcing, cleaning, metric rules, and tests

## Sources

The only sources are the five supplied CSV exports: `people.csv`, `org_units.csv`, `seats.csv`, `price_list.csv`, and `activity_events.csv`. The app uses no external data or network calls at request time. `data/raw/` keeps the original exports; `clean_data.py` writes normalized copies to `data/cleaned/` and a row-count report.

## Data-quality decisions

- Strip leading/trailing whitespace in text columns and treat empty text as missing.
- Remove exact duplicate rows in cleaned output. Exact duplicate activity exports must not inflate usage counts.
- Parse grant/revocation dates and event timestamps; rows with invalid dates cannot be reliably assigned to a reporting window and are ignored by metric calculation.
- Preserve blank `revoked_on`: it means the seat has not been revoked.
- Preserve blank prices as unknown, never as zero. Tool E has a missing standard-tier monthly price in the supplied data.
- Normalize user, org, tool and tier identifiers for matching.
- Use only user IDs present in `people.csv`; activity from unknown users does not count.
- An organisation filter includes the selected unit and all nested descendant units.

## Metric implementation (Appendix P)

- Both date boundaries are inclusive.
- Seat holding interval is `[granted_on, revoked_on)`: `revoked_on` is the first day without the seat.
- Licensed users are unique people who held at least one seat for at least one day in the window.
- A usage event qualifies only if its user held a seat for that tool on the event's date and the event date is in the requested window.
- Active users are unique people with at least one qualifying event; multiple events do not increase the user count.
- Daily seat cost is monthly price divided by 30, multiplied by the number of held days in the requested window.
- Idle spend is the cost of a held seat when its user/tool pair had no qualifying usage in the window.
- Missing-price tools are excluded from total spend. Per-tool money metrics are `null` when the tool has no known price.
- Engagement is rounded to one decimal place; monetary amounts and cost per active user are rounded to two decimal places.
- Summary counts unique users across tools; tool-level counts are unique users for that tool.

## Test design

`tests/` checks the health response, same-process HTML page, endpoint response shapes, A-to-E order, invalid dates, reversed date ranges, unknown org IDs, the Appendix P worked example, and an event on the first day after revocation. Tests use local data or in-memory fixtures and do not call the network. Run with `python -m pytest -q`.
