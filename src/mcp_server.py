"""
FastAPI MCP Server for processing confirmed parking reservations.
Receives approved reservation data and writes it to a persistent text file.

Run: uvicorn src.mcp_server:app --port 8001
"""

import os
from datetime import datetime
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel

# Load config independently (server may run as separate process)
from dotenv import load_dotenv
load_dotenv()

MCP_API_KEY = os.getenv("MCP_API_KEY", "parking-mcp-secret-key")
CONFIRMED_RESERVATIONS_FILE = os.getenv(
    "CONFIRMED_RESERVATIONS_FILE", "data/confirmed_reservations.txt"
)

app = FastAPI(
    title="Parking MCP Server",
    description="Processes confirmed reservations and writes them to storage.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class ApprovedReservation(BaseModel):
    reservation_id: int
    name: str
    surname: str
    car_number: str
    lot_id: str
    space_type: str
    start_datetime: str
    end_datetime: str
    reviewed_by: str
    reviewed_at: str


class ConfirmedEntry(BaseModel):
    line: str


# ---------------------------------------------------------------------------
# Auth dependency
# ---------------------------------------------------------------------------

def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")):
    if x_api_key != MCP_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return x_api_key


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health_check():
    return {"status": "ok", "server": "parking-mcp", "timestamp": datetime.utcnow().isoformat()}


@app.post("/reservations/approve", dependencies=[Depends(verify_api_key)])
def approve_reservation(reservation: ApprovedReservation):
    entry = (
        f"{reservation.name} {reservation.surname} | "
        f"{reservation.car_number} | "
        f"{reservation.start_datetime} → {reservation.end_datetime} | "
        f"Approved at {reservation.reviewed_at} by {reservation.reviewed_by}"
    )

    os.makedirs(os.path.dirname(CONFIRMED_RESERVATIONS_FILE) or ".", exist_ok=True)
    with open(CONFIRMED_RESERVATIONS_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

    return {
        "status": "recorded",
        "reservation_id": reservation.reservation_id,
        "entry": entry,
    }


@app.get("/reservations/confirmed", dependencies=[Depends(verify_api_key)])
def get_confirmed_reservations():
    if not os.path.exists(CONFIRMED_RESERVATIONS_FILE):
        return {"entries": [], "count": 0}

    with open(CONFIRMED_RESERVATIONS_FILE, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    return {"entries": lines, "count": len(lines)}
