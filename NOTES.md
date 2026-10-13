# Implementation notes

## Architecture

The service follows this flow: raw CSV exports → Pandas cleaning → cleaned data → FastAPI metrics → HTML interface. Pytest checks API behaviour and metric calculations offline.

![AI Tool Adoption and Spend API architecture](/data/architecture.png)

**Main components:**
- **Data input:** Five supplied CSV files in `data/raw/`.
- **Cleaning:** `clean_data.py` standardizes and validates the data.
- **Analytics/API:** `app/analytics.py` calculates metrics; `app/main.py` serves the FastAPI endpoints and HTML page using `HTMLResponse`.
- **Testing:** `tests/` contains local tests.

## Decisions

- FastAPI serves the API and the single-page HTML form from the same process on port 8000.
- Pandas loads and normalizes the CSV data; calculations are deterministic Python rules, not a trained ML model.
- No LLM, external API, database, GPU, or network access is needed at request time.
- A cross-platform `run.py` creates a local virtual environment, installs dependencies, cleans the supplied files, and starts the service.
- The Appendix P worked example is included as an expected-value test.

## Scope and trade-offs

- No authentication or deployment container was added because these are outside the requested local evaluation scope.
- Missing prices are not guessed. Tool E's per-tool money metrics are returned as `null`, and unpriced tools do not contribute to summary spend.
- The cleaning step preserves the source files and removes exact duplicate rows in the cleaned copies. More extensive schema validation and rejected-row reporting could be added later.

## Next steps

- Add more tests for multi-level org filtering, overlapping/reissued seats, and mixed priced/unpriced tiers if these occur in future source exports.
- Review any additional evaluator edge cases while keeping the Appendix P definitions unchanged.
