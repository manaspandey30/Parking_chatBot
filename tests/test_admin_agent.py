import pytest
import sqlite3
from unittest.mock import patch, MagicMock
from langchain_core.messages import AIMessage


# ---------------------------------------------------------------------------
# DB-level tests (no mocking needed — use tmp_path fixture)
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def use_test_db(tmp_path):
    test_db = str(tmp_path / "test.db")
    with patch("src.database.SQLITE_DB_PATH", test_db), \
         patch("src.config.SQLITE_DB_PATH", test_db):
        from src.database import init_db
        init_db()
        yield test_db


class TestAdminDatabaseFunctions:
    def test_get_pending_reservations_empty(self, use_test_db):
        from src.database import get_pending_reservations
        rows = get_pending_reservations()
        assert rows == []

    def test_get_pending_reservations_after_insert(self, use_test_db):
        from src.database import save_reservation, get_pending_reservations
        save_reservation("Alice", "Smith", "XY-999", "lot_a", "2026-06-01 09:00", "2026-06-01 17:00")
        rows = get_pending_reservations()
        assert len(rows) == 1
        assert rows[0]["name"] == "Alice"
        assert rows[0]["status"] == "pending"

    def test_get_reservation_by_id_found(self, use_test_db):
        from src.database import save_reservation, get_reservation_by_id
        rid = save_reservation("Bob", "Jones", "AB-123", "lot_b", "2026-06-02 10:00", "2026-06-02 12:00")
        r = get_reservation_by_id(rid)
        assert r is not None
        assert r["id"] == rid
        assert r["surname"] == "Jones"

    def test_get_reservation_by_id_not_found(self, use_test_db):
        from src.database import get_reservation_by_id
        r = get_reservation_by_id(9999)
        assert r is None

    def test_update_status_approve(self, use_test_db):
        from src.database import save_reservation, update_reservation_status, get_reservation_by_id
        rid = save_reservation("Carol", "White", "ZZ-000", "lot_a", "2026-06-03 08:00", "2026-06-03 10:00")
        ok = update_reservation_status(rid, "approved", "Space A-5 assigned", "admin")
        assert ok is True
        r = get_reservation_by_id(rid)
        assert r["status"] == "approved"
        assert r["admin_notes"] == "Space A-5 assigned"
        assert r["reviewed_by"] == "admin"
        assert r["reviewed_at"] is not None

    def test_update_status_reject_with_reason(self, use_test_db):
        from src.database import save_reservation, update_reservation_status, get_reservation_by_id
        rid = save_reservation("Dave", "Black", "QQ-777", "lot_b", "2026-06-04 09:00", "2026-06-04 18:00")
        ok = update_reservation_status(rid, "rejected", "Lot B full on that date", "admin")
        assert ok is True
        r = get_reservation_by_id(rid)
        assert r["status"] == "rejected"
        assert "full" in r["admin_notes"]

    def test_update_status_returns_false_for_missing_id(self, use_test_db):
        from src.database import update_reservation_status
        ok = update_reservation_status(9999, "approved")
        assert ok is False

    def test_pending_count_decreases_after_review(self, use_test_db):
        from src.database import save_reservation, update_reservation_status, get_pending_reservations
        rid1 = save_reservation("Eve", "Green", "EE-001", "lot_a", "2026-06-05 08:00", "2026-06-05 09:00")
        rid2 = save_reservation("Frank", "Blue", "FF-002", "lot_b", "2026-06-05 10:00", "2026-06-05 11:00")
        assert len(get_pending_reservations()) == 2
        update_reservation_status(rid1, "approved")
        assert len(get_pending_reservations()) == 1


# ---------------------------------------------------------------------------
# AdminAgent tests (mock the LangChain executor so no real API calls)
# ---------------------------------------------------------------------------

class TestAdminAgent:
    @pytest.fixture
    def mock_agent(self):
        mock_graph = MagicMock()
        with patch("src.admin_agent.create_agent", return_value=mock_graph), \
             patch("src.admin_agent.ChatGroq"):
            from src.admin_agent import AdminAgent
            agent = AdminAgent(admin_name="TestAdmin")
            agent._agent = mock_graph
            yield agent, mock_graph

    def test_agent_chat_returns_string(self, mock_agent):
        agent, mock_graph = mock_agent
        mock_graph.invoke.return_value = {
            "messages": [AIMessage(content="No pending reservations.")]
        }
        result = agent.chat("show pending")
        assert isinstance(result, str)
        assert result == "No pending reservations."

    def test_agent_chat_history_grows(self, mock_agent):
        agent, mock_graph = mock_agent
        mock_graph.invoke.return_value = {"messages": [AIMessage(content="Done.")]}
        agent.chat("approve 1")
        assert len(agent.chat_history) == 2

    def test_agent_reset_clears_history(self, mock_agent):
        agent, mock_graph = mock_agent
        mock_graph.invoke.return_value = {"messages": [AIMessage(content="Done.")]}
        agent.chat("approve 1")
        agent.reset()
        assert agent.chat_history == []

    def test_agent_name_stored(self, mock_agent):
        agent, _ = mock_agent
        assert agent.admin_name == "TestAdmin"
