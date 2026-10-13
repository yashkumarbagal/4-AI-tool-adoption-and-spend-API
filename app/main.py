from contextlib import asynccontextmanager
from datetime import date
import logging
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from .analytics import calculate, load_data, DataProblem

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Clean and cache -> before server reports ready -> /health
    # answers once -> requests fast. failure logged, not fatal
    # first request retries & reports problem
    try:
        load_data()
    except Exception as exc:  # noqa: BLE001
        log.error("Data load failed at start-up: %s", exc)
    yield


app = FastAPI(title="AI Tool Adoption and Spend API", version="1.0.0", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}

def _parse_date(value: str, field: str) -> date:
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail=f"{field} must be a valid YYYY-MM-DD date")
    if parsed.isoformat() != value:
        raise HTTPException(status_code=422, detail=f"{field} must use YYYY-MM-DD format")
    return parsed

def _run(from_date: str, to_date: str, org: str | None):
    start = _parse_date(from_date, "from")
    end = _parse_date(to_date, "to")
    if start > end:
        raise HTTPException(status_code=422, detail="from must be on or before to")
    try:
        return calculate(start, end, org)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown org: {org}")
    except DataProblem as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@app.get("/api/summary")
def api_summary(
    from_date: str = Query(alias="from", description="Inclusive start date, YYYY-MM-DD"),
    to_date: str = Query(alias="to", description="Inclusive end date, YYYY-MM-DD"),
    org: str | None = Query(default=None),
):
    summary, _ = _run(from_date, to_date, org)
    return summary

@app.get("/api/tools")
def api_tools(
    from_date: str = Query(alias="from", description="Inclusive start date, YYYY-MM-DD"),
    to_date: str = Query(alias="to", description="Inclusive end date, YYYY-MM-DD"),
    org: str | None = Query(default=None),
):
    _, tools = _run(from_date, to_date, org)
    return tools

@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Tool Adoption & Spend</title><style>
body{font-family:system-ui,Arial;max-width:900px;margin:40px auto;padding:0 18px;color:#202938;background:#f7f8fa}
main{background:white;border:1px solid #e0e4ea;border-radius:14px;padding:24px}h1{margin-top:0}
form{display:flex;gap:12px;flex-wrap:wrap;align-items:end}label{display:grid;gap:5px;font-size:14px}input,button{padding:10px;border:1px solid #c7ced8;border-radius:7px;font:inherit}button{background:#1d4ed8;color:white;border:0;cursor:pointer}
pre{white-space:pre-wrap;background:#101827;color:#e6edf3;padding:16px;border-radius:9px;overflow:auto}.hint{color:#5c6675;font-size:14px}
</style></head><body><main><h1>AI Tool Adoption & Spend</h1><p class="hint">Choose a date range and optionally an organisation. Results come from the local API.</p>
<form id="query"><label>From<input id="from" type="date" value="2026-07-01" required></label><label>To<input id="to" type="date" value="2026-07-31" required></label><label>Organisation (optional)<input id="org" placeholder="e.g. ORG05"></label><button>Get summary</button><button type="button" id="toolBtn">Get tool details</button></form>
<h2>Response</h2><pre id="result">Submit a query to see the API response.</pre>
<script>
const out=document.getElementById('result');
async function fetchResult(path){const f=document.getElementById('from').value,t=document.getElementById('to').value,o=document.getElementById('org').value.trim();if(!f||!t){out.textContent='Please choose both dates.';return;}const p=new URLSearchParams({from:f,to:t});if(o)p.set('org',o);out.textContent='Loading...';try{const r=await fetch(path+'?'+p.toString());const body=await r.json();out.textContent=JSON.stringify({status:r.status,response:body},null,2);}catch(e){out.textContent='Request failed: '+e.message;}}
document.getElementById('query').addEventListener('submit',e=>{e.preventDefault();fetchResult('/api/summary')});document.getElementById('toolBtn').addEventListener('click',()=>fetchResult('/api/tools'));
</script></main></body></html>""")
