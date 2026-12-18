from pathlib import Path

from fastapi.testclient import TestClient

from services.api.main import app


def test_decision_checkpoint_and_simulation():
    with TestClient(app) as client:
        preview = client.get("/api/sample")
        assert "set-cookie" not in preview.headers
        loaded = client.post("/api/workspace/sample")
        assert loaded.status_code == 200
        assert "httponly" in loaded.headers["set-cookie"].lower()
        decision = {"workflow": "meetings", "action": "Reject", "option": "Consolidate", "reason": "Quality"}
        assert client.post("/api/workspace/decision", json=decision).status_code == 409
        assert client.put("/api/workspace/gut", json={"workflow": "meetings", "option": "Keep"}).is_success
        confirmed = client.post("/api/workspace/decision", json=decision)
        assert confirmed.json()["suppressed"] == ["meetings"]
        moved = client.post("/api/workspace/advance?days=7")
        assert moved.status_code == 200
        assert moved.json()["market"][0]["workflow"] == "decks"
        assert "meetings" in moved.json()["suppressed"]
        assert client.delete("/api/workspace/preference/meetings").json()["suppressed"] == []
        assert client.delete("/api/workspace").status_code == 204
        assert not client.get("/api/workspace").json()["sample"]


def test_founder_upload_isolated_and_deletable():
    with TestClient(app) as client:
        raw = Path("data/sample/statement.csv").read_bytes()
        result = client.post("/api/workspace/upload/statement", content=raw)
        assert result.status_code == 200, result.text
        assert result.json()["audit"]["line_count"] > 150
        merchant = result.json()["audit"]["charges"][0]
        original = client.cookies.get("qm_workspace")
        client.cookies.clear()
        assert client.get("/api/workspace").json()["audit"]["line_count"] == 0
        client.cookies.clear()
        client.cookies.set("qm_workspace", original)
        assert client.put("/api/workspace/mapping", json={"key": merchant["key"], "tool": merchant["tool"]}).is_success
        assert client.post("/api/workspace/advance?days=7").status_code == 409
        assert client.post("/api/workspace/sample").status_code == 409
        assert client.delete("/api/workspace").is_success
        assert not client.get("/api/workspace").json()["audit"]["charges"]


def test_cross_site_write_is_blocked():
    with TestClient(app) as client:
        assert client.post("/api/workspace/sample", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
        assert client.post("/api/workspace/cancel_subscription").status_code == 404
        assert client.post("/api/workspace/upload/statement", content=b"x" * (2 * 1024 * 1024 + 1)).status_code == 413


def test_catalogue_json_and_csv():
    with TestClient(app) as client:
        catalogue = client.get("/api/catalogue").json()
        assert catalogue["license"] == "CC BY 4.0"
        assert len(catalogue["tools"]) >= 30
        csv = client.get("/api/catalogue.csv")
        assert csv.is_success and "retrieved" in csv.text


def test_founder_pilot_and_followup_capture():
    with TestClient(app) as client:
        assert client.post("/api/workspace/sample").is_success
        assert client.put("/api/workspace/gut", json={"workflow": "meetings", "option": "Consolidate"}).is_success
        action = {"workflow": "meetings", "action": "Pilot", "option": "Consolidate"}
        pending = client.post("/api/workspace/decision", json=action).json()["decisions"][-1]
        pilot = {"decision_id": pending["id"], "baseline_minutes": 12, "trial_minutes": 8,
                 "baseline_quality": 3, "trial_quality": 3}
        assert client.put("/api/workspace/pilot", json=pilot).json()["pilots"][pending["id"]]["trial_minutes"] == 8
        adopted = client.post("/api/workspace/decision", json=action | {"action": "Adopt"}).json()["decisions"][-1]
        outcome = {"decision_id": adopted["id"], "checkpoint": 30, "monthly_minutes": 192, "monthly_cost": "0"}
        assert client.put("/api/workspace/outcome", json=outcome).status_code == 409
        advanced = client.post("/api/workspace/advance?days=30").json()
        assert any(signal["title"] == "30-day outcome check" for signal in advanced["brief"])
        complete = client.put("/api/workspace/outcome", json=outcome).json()
        assert complete["outcomes"][0]["monthly_minutes"] == 192
        assert not any(signal["title"] == "30-day outcome check" for signal in complete["brief"])


def test_public_catalogue_keyword_search_works_without_models():
    with TestClient(app) as client:
        result = client.get("/api/catalogue/search", params={"q": "meeting notes"})
        assert result.is_success
        tools = result.json()["tools"]
        assert tools and tools[0]["job"] == "Meeting notes"
