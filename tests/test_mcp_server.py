import pytest
import os
from fastapi.testclient import TestClient
from unittest.mock import patch


@pytest.fixture
def client(tmp_path):
    test_file = str(tmp_path / "confirmed.txt")
    with patch.dict(os.environ, {
        "MCP_API_KEY": "test-key",
        "CONFIRMED_RESERVATIONS_FILE": test_file,
    }):
        # Re-import to pick up patched env
        import importlib
        import src.mcp_server
        importlib.reload(src.mcp_server)
        from src.mcp_server import app
        yield TestClient(app), test_file


VALID_PAYLOAD = {
    "reservation_id": 1,
    "name": "John",
    "surname": "Doe",
    "car_number": "ABC-123",
    "lot_id": "lot_a",
    "space_type": "standard",
    "start_datetime": "2026-06-01 09:00",
    "end_datetime": "2026-06-01 17:00",
    "reviewed_by": "Admin",
    "reviewed_at": "2026-06-01 08:45:00",
}


class TestHealthEndpoint:
    def test_health_returns_ok(self, client):
        c, _ = client
        resp = c.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestApproveEndpoint:
    def test_approve_without_api_key_returns_422(self, client):
        c, _ = client
        resp = c.post("/reservations/approve", json=VALID_PAYLOAD)
        assert resp.status_code == 422

    def test_approve_with_wrong_key_returns_403(self, client):
        c, _ = client
        resp = c.post(
            "/reservations/approve",
            json=VALID_PAYLOAD,
            headers={"X-API-Key": "wrong-key"},
        )
        assert resp.status_code == 403

    def test_approve_with_valid_key_writes_file(self, client):
        c, test_file = client
        resp = c.post(
            "/reservations/approve",
            json=VALID_PAYLOAD,
            headers={"X-API-Key": "test-key"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "recorded"
        assert os.path.exists(test_file)
        with open(test_file, "r") as f:
            content = f.read()
        assert "John Doe" in content
        assert "ABC-123" in content

    def test_approve_invalid_payload_returns_422(self, client):
        c, _ = client
        resp = c.post(
            "/reservations/approve",
            json={"name": "incomplete"},
            headers={"X-API-Key": "test-key"},
        )
        assert resp.status_code == 422

    def test_file_format_matches_spec(self, client):
        c, test_file = client
        c.post(
            "/reservations/approve",
            json=VALID_PAYLOAD,
            headers={"X-API-Key": "test-key"},
        )
        with open(test_file, "r", encoding="utf-8") as f:
            line = f.readline().strip()
        parts = line.split(" | ")
        assert len(parts) == 4
        assert parts[0] == "John Doe"
        assert parts[1] == "ABC-123"
        assert "2026-06-01 09:00" in parts[2]
        assert "2026-06-01 17:00" in parts[2]
        assert "Approved at" in parts[3]
        assert "by Admin" in parts[3]


class TestGetConfirmedEndpoint:
    def test_get_confirmed_empty(self, client):
        c, _ = client
        resp = c.get("/reservations/confirmed", headers={"X-API-Key": "test-key"})
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    def test_get_confirmed_after_approve(self, client):
        c, _ = client
        c.post(
            "/reservations/approve",
            json=VALID_PAYLOAD,
            headers={"X-API-Key": "test-key"},
        )
        resp = c.get("/reservations/confirmed", headers={"X-API-Key": "test-key"})
        assert resp.status_code == 200
        assert resp.json()["count"] == 1
        assert "John Doe" in resp.json()["entries"][0]
