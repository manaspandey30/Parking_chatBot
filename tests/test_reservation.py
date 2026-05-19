import pytest
from unittest.mock import patch
from src.reservation import ReservationSession, process_reservation_turn, get_first_prompt, PROMPTS


class TestReservationFlow:
    def _make_session(self):
        return ReservationSession()

    def test_first_prompt_returned(self):
        prompt = get_first_prompt()
        assert "first name" in prompt.lower() or "name" in prompt.lower()

    def test_valid_name_advances_to_surname(self):
        session = self._make_session()
        response = process_reservation_turn(session, "John")
        assert session.current_slot == "surname"
        assert "surname" in response.lower() or "last name" in response.lower()

    def test_invalid_name_does_not_advance(self):
        session = self._make_session()
        response = process_reservation_turn(session, "1234")
        assert session.current_slot == "name"
        assert "valid" in response.lower()

    def test_short_name_rejected(self):
        session = self._make_session()
        response = process_reservation_turn(session, "A")
        assert session.current_slot == "name"

    def test_lot_id_mapping_a(self):
        session = self._make_session()
        session.current_slot = "lot_id"
        process_reservation_turn(session, "A")
        assert session.slots["lot_id"] == "lot_a"

    def test_lot_id_mapping_b(self):
        session = self._make_session()
        session.current_slot = "lot_id"
        process_reservation_turn(session, "B")
        assert session.slots["lot_id"] == "lot_b"

    def test_invalid_lot_rejected(self):
        session = self._make_session()
        session.current_slot = "lot_id"
        response = process_reservation_turn(session, "C")
        assert session.current_slot == "lot_id"
        assert "A" in response or "B" in response

    def test_invalid_datetime_rejected(self):
        session = self._make_session()
        session.current_slot = "start_datetime"
        response = process_reservation_turn(session, "tomorrow morning")
        assert session.current_slot == "start_datetime"
        assert "YYYY" in response or "format" in response.lower()

    def test_valid_datetime_accepted(self):
        session = self._make_session()
        session.current_slot = "start_datetime"
        response = process_reservation_turn(session, "2026-05-20 09:00")
        assert session.slots.get("start_datetime") == "2026-05-20 09:00"

    @patch("src.reservation.save_reservation", return_value=42)
    def test_full_flow_completes(self, mock_save):
        session = self._make_session()
        steps = [
            ("John", "surname"),
            ("Doe", "car_number"),
            ("ABC-1234", "lot_id"),
            ("A", "start_datetime"),
            ("2026-05-20 09:00", "end_datetime"),
            ("2026-05-20 18:00", None),
        ]
        for user_input, expected_next_slot in steps:
            response = process_reservation_turn(session, user_input)
            if expected_next_slot:
                assert session.current_slot == expected_next_slot
            else:
                assert session.complete is True
                assert "42" in response or "reservation" in response.lower()
