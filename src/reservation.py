"""
Slot-filling state machine for collecting reservation details.
Manages multi-turn conversation to gather: name, surname, car_number, lot, start, end.
"""

import re
from dataclasses import dataclass, field
from src.database import save_reservation


SLOTS = ["name", "surname", "car_number", "lot_id", "start_datetime", "end_datetime"]

PROMPTS = {
    "name": "Sure! Let's get your reservation set up. What is your **first name**?",
    "surname": "Got it. And your **last name (surname)**?",
    "car_number": "What is your **car plate number**?",
    "lot_id": "Which parking lot would you prefer?\n- **Lot A** (Main Entrance)\n- **Lot B** (East Wing)\n\nType `A` or `B`.",
    "start_datetime": "When do you want to **start** your reservation? (e.g. `2026-05-20 09:00`)",
    "end_datetime": "When do you want to **end** your reservation? (e.g. `2026-05-20 18:00`)",
}

LOT_MAP = {"a": "lot_a", "b": "lot_b", "lot a": "lot_a", "lot b": "lot_b", "lot_a": "lot_a", "lot_b": "lot_b"}
DATETIME_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}")


@dataclass
class ReservationSession:
    slots: dict = field(default_factory=dict)
    current_slot: str = "name"
    complete: bool = False


def _validate(slot: str, value: str) -> tuple[bool, str]:
    value = value.strip()
    if slot in ("name", "surname"):
        if len(value) < 2 or not value.replace(" ", "").isalpha():
            return False, f"Please enter a valid {slot} (letters only)."
    elif slot == "car_number":
        if len(value) < 3:
            return False, "Car plate number seems too short. Please try again."
    elif slot == "lot_id":
        if value.lower() not in LOT_MAP:
            return False, "Please type `A` for Lot A or `B` for Lot B."
    elif slot in ("start_datetime", "end_datetime"):
        if not DATETIME_PATTERN.match(value):
            return False, "Please use the format `YYYY-MM-DD HH:MM` (e.g. `2026-05-20 09:00`)."
    return True, ""


def process_reservation_turn(session: ReservationSession, user_input: str) -> str:
    """Process one user turn. Fills the current slot and advances to the next."""
    slot = session.current_slot
    value = user_input.strip()

    valid, error_msg = _validate(slot, value)
    if not valid:
        return error_msg

    if slot == "lot_id":
        session.slots[slot] = LOT_MAP[value.lower()]
    else:
        session.slots[slot] = value

    next_idx = SLOTS.index(slot) + 1

    if next_idx >= len(SLOTS):
        session.complete = True
        return _finalize(session)

    session.current_slot = SLOTS[next_idx]
    return PROMPTS[session.current_slot]


def _finalize(session: ReservationSession) -> str:
    s = session.slots
    reservation_id = save_reservation(
        name=s["name"],
        surname=s["surname"],
        car_number=s["car_number"],
        lot_id=s["lot_id"],
        start_dt=s["start_datetime"],
        end_dt=s["end_datetime"],
    )
    lot_display = "Lot A (Main Entrance)" if s["lot_id"] == "lot_a" else "Lot B (East Wing)"
    return (
        f"Your reservation has been submitted and is **pending admin approval**.\n\n"
        f"**Reservation ID:** #{reservation_id}\n"
        f"**Name:** {s['name']} {s['surname']}\n"
        f"**Lot:** {lot_display}\n"
        f"**From:** {s['start_datetime']}\n"
        f"**To:** {s['end_datetime']}\n\n"
        f"An administrator will review your request shortly. "
        f"To cancel, contact us at least 2 hours before your start time."
    )


def get_first_prompt() -> str:
    return PROMPTS["name"]
