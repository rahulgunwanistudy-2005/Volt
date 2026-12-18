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
    with TestClient(app) as client, TestClient(app) as stranger:
        raw = Path("data/sample/statement.csv").read_bytes()
        result = client.post("/api/workspace/upload/statement", content=raw)
        assert result.status_code == 200, result.text
        assert result.json()["audit"]["line_count"] > 150
        merchant = result.json()["audit"]["charges"][0]
        assert stranger.get("/api/workspace").json()["audit"]["line_count"] == 0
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
