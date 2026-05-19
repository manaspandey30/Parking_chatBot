"""
MCP client: sends approved reservation data to the FastAPI MCP server.
Used by both the admin agent tool and the Streamlit approve button.
"""

import logging
import httpx
from src.config import MCP_SERVER_URL, MCP_API_KEY

logger = logging.getLogger(__name__)


def notify_reservation_approved(reservation: dict) -> bool:
    """
    POST approved reservation to the MCP server.
    Returns True on success, False on failure (never raises).
    """
    payload = {
        "reservation_id": reservation["id"],
        "name": reservation["name"],
        "surname": reservation["surname"],
        "car_number": reservation["car_number"],
        "lot_id": reservation["lot_id"],
        "space_type": reservation.get("space_type", "standard"),
        "start_datetime": reservation["start_datetime"],
        "end_datetime": reservation["end_datetime"],
        "reviewed_by": reservation.get("reviewed_by", "admin"),
        "reviewed_at": reservation.get("reviewed_at", ""),
    }

    try:
        response = httpx.post(
            f"{MCP_SERVER_URL}/reservations/approve",
            json=payload,
            headers={"X-API-Key": MCP_API_KEY},
            timeout=5.0,
        )
        if response.status_code == 200:
            return True
        logger.warning(
            "MCP server returned %d: %s", response.status_code, response.text
        )
        return False
    except httpx.ConnectError:
        logger.warning("MCP server unreachable at %s", MCP_SERVER_URL)
        return False
    except Exception as e:
        logger.warning("MCP client error: %s", e)
        return False
