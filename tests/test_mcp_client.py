import pytest
from unittest.mock import patch, MagicMock
import httpx


SAMPLE_RESERVATION = {
    "id": 5,
    "name": "Alice",
    "surname": "Smith",
    "car_number": "XY-999",
    "lot_id": "lot_b",
    "space_type": "standard",
    "start_datetime": "2026-06-10 08:00",
    "end_datetime": "2026-06-10 18:00",
    "reviewed_by": "Admin",
    "reviewed_at": "2026-06-10 07:30:00",
}


class TestNotifyReservationApproved:
    def test_success_returns_true(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        with patch("src.mcp_client.httpx.post", return_value=mock_response):
            from src.mcp_client import notify_reservation_approved
            result = notify_reservation_approved(SAMPLE_RESERVATION)
            assert result is True

    def test_server_down_returns_false(self):
        with patch("src.mcp_client.httpx.post", side_effect=httpx.ConnectError("refused")):
            from src.mcp_client import notify_reservation_approved
            result = notify_reservation_approved(SAMPLE_RESERVATION)
            assert result is False

    def test_bad_status_returns_false(self):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        with patch("src.mcp_client.httpx.post", return_value=mock_response):
            from src.mcp_client import notify_reservation_approved
            result = notify_reservation_approved(SAMPLE_RESERVATION)
            assert result is False

    def test_posts_correct_payload(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        with patch("src.mcp_client.httpx.post", return_value=mock_response) as mock_post:
            from src.mcp_client import notify_reservation_approved
            notify_reservation_approved(SAMPLE_RESERVATION)
            call_kwargs = mock_post.call_args
            payload = call_kwargs.kwargs["json"] if "json" in call_kwargs.kwargs else call_kwargs[1]["json"]
            assert payload["name"] == "Alice"
            assert payload["car_number"] == "XY-999"
            assert payload["reservation_id"] == 5

    def test_sends_api_key_header(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        with patch("src.mcp_client.httpx.post", return_value=mock_response) as mock_post:
            from src.mcp_client import notify_reservation_approved
            notify_reservation_approved(SAMPLE_RESERVATION)
            call_kwargs = mock_post.call_args
            headers = call_kwargs.kwargs.get("headers", call_kwargs[1].get("headers", {}))
            assert "X-API-Key" in headers
