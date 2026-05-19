import pytest
import os
import sqlite3
from unittest.mock import patch

# Use a temp DB path for tests
TEST_DB = "data/dynamic/test_parking.db"


@pytest.fixture(autouse=True)
def use_test_db(tmp_path):
    test_db = str(tmp_path / "test.db")
    with patch("src.database.SQLITE_DB_PATH", test_db), \
         patch("src.config.SQLITE_DB_PATH", test_db):
        from src.database import init_db
        init_db()
        yield test_db
    # cleanup handled by tmp_path


class TestDatabase:
    def test_init_db_creates_tables(self, use_test_db):
        conn = sqlite3.connect(use_test_db)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = [t[0] for t in tables]
        conn.close()
        assert "parking_availability" in table_names
        assert "reservations" in table_names
        assert "pricing" in table_names
        assert "working_hours" in table_names

    def test_seed_data_availability(self, use_test_db):
        from src.database import get_availability
        rows = get_availability()
        assert len(rows) > 0
        assert all("lot_id" in r for r in rows)

    def test_seed_data_pricing(self, use_test_db):
        from src.database import get_pricing
        rows = get_pricing()
        assert len(rows) > 0
        assert all("hourly_rate" in r for r in rows)

    def test_seed_data_hours(self, use_test_db):
        from src.database import get_working_hours
        rows = get_working_hours()
        assert len(rows) > 0

    def test_save_reservation_returns_id(self, use_test_db):
        from src.database import save_reservation
        rid = save_reservation(
            name="John",
            surname="Doe",
            car_number="ABC-123",
            lot_id="lot_a",
            start_dt="2026-05-20 09:00",
            end_dt="2026-05-20 18:00",
        )
        assert isinstance(rid, int)
        assert rid > 0

    def test_save_multiple_reservations_unique_ids(self, use_test_db):
        from src.database import save_reservation
        id1 = save_reservation("A", "B", "X1", "lot_a", "2026-05-20 09:00", "2026-05-20 12:00")
        id2 = save_reservation("C", "D", "X2", "lot_b", "2026-05-21 09:00", "2026-05-21 12:00")
        assert id1 != id2
