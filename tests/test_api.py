from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_contract():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_home_page_is_served_by_same_app():
    response = client.get("/")
    assert response.status_code == 200
    assert "AI Tool Adoption" in response.text

def test_summary_shape_and_types():
    response = client.get("/api/summary", params={"from": "2026-07-01", "to": "2026-07-31"})
    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"licensed_users", "active_users", "engagement_pct", "spend", "idle_spend"}
    assert isinstance(data["licensed_users"], int)
    assert isinstance(data["active_users"], int)
    for key in ("engagement_pct", "spend", "idle_spend"):
        assert isinstance(data[key], (int, float))

def test_tools_order_and_shape():
    response = client.get("/api/tools", params={"from": "2026-07-01", "to": "2026-07-31"})
    assert response.status_code == 200
    rows = response.json()
    assert [r["tool"] for r in rows] == ["A", "B", "C", "D", "E"]
    assert all(set(r) == {"tool", "licensed_users", "active_users", "engagement_pct", "spend", "idle_spend", "cost_per_active"} for r in rows)

def test_bad_date_returns_4xx():
    response = client.get("/api/summary", params={"from": "2026-02-30", "to": "2026-03-01"})
    assert response.status_code in (400, 422)

def test_reversed_dates_returns_4xx():
    response = client.get("/api/summary", params={"from": "2026-08-01", "to": "2026-07-01"})
    assert response.status_code in (400, 422)

def test_unknown_org_returns_404():
    response = client.get("/api/summary", params={"from": "2026-07-01", "to": "2026-07-31", "org": "ORG_DOES_NOT_EXIST"})
    assert response.status_code == 404
