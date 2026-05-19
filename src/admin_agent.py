"""
Admin agent: LangChain tool-calling agent for reservation management.
Allows an administrator to list, approve, and reject pending reservations
via natural language. Uses the LangChain 1.x create_agent API.
"""

from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from src.config import GROQ_API_KEY, LLM_MODEL
from src.database import (
    get_pending_reservations,
    get_reservation_by_id,
    update_reservation_status,
)
from src.mcp_client import notify_reservation_approved


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def list_pending_reservations() -> str:
    """List all reservations currently awaiting admin approval."""
    rows = get_pending_reservations()
    if not rows:
        return "No pending reservations."
    lines = ["**Pending Reservations:**\n"]
    for r in rows:
        lines.append(
            f"- ID #{r['id']} | {r['name']} {r['surname']} | "
            f"Car: {r['car_number']} | Lot: {r['lot_id']} | "
            f"{r['start_datetime']} → {r['end_datetime']}"
        )
    return "\n".join(lines)


@tool
def get_reservation_details(reservation_id: int) -> str:
    """Get full details for a specific reservation by its ID."""
    r = get_reservation_by_id(reservation_id)
    if not r:
        return f"No reservation found with ID #{reservation_id}."
    return (
        f"**Reservation #{r['id']}**\n"
        f"- Name: {r['name']} {r['surname']}\n"
        f"- Car: {r['car_number']}\n"
        f"- Lot: {r['lot_id']} ({r['space_type']})\n"
        f"- Start: {r['start_datetime']}\n"
        f"- End: {r['end_datetime']}\n"
        f"- Status: {r['status']}\n"
        f"- Submitted: {r['created_at']}\n"
        f"- Admin notes: {r['admin_notes'] or 'none'}"
    )


@tool
def approve_reservation(reservation_id: int, notes: str = "") -> str:
    """
    Approve a reservation by ID.
    Optionally include a note for the guest (e.g. 'Space B-12 assigned').
    """
    success = update_reservation_status(reservation_id, "approved", notes)
    if success:
        record = get_reservation_by_id(reservation_id)
        if record:
            notify_reservation_approved(record)
        return f"Reservation #{reservation_id} has been **approved** and recorded to file. Notes: '{notes or 'none'}'"
    return f"Could not find reservation #{reservation_id}."


@tool
def reject_reservation(reservation_id: int, reason: str = "") -> str:
    """
    Reject a reservation by ID.
    Always provide a reason so the guest can be informed.
    """
    success = update_reservation_status(reservation_id, "rejected", reason)
    if success:
        return f"Reservation #{reservation_id} has been **rejected**. Reason: '{reason or 'none'}'"
    return f"Could not find reservation #{reservation_id}."


ADMIN_TOOLS = [
    list_pending_reservations,
    get_reservation_details,
    approve_reservation,
    reject_reservation,
]

_SYSTEM_PROMPT = """You are a parking lot admin assistant. You help administrators manage reservation requests.

You have access to four tools:
- list_pending_reservations: show all reservations waiting for a decision
- get_reservation_details: view full details for a specific reservation ID
- approve_reservation: approve a reservation (optionally add a note)
- reject_reservation: reject a reservation (always give a reason)

Guidelines:
- When the admin asks what's pending, call list_pending_reservations.
- When approving or rejecting, confirm the action clearly in your response.
- Be concise and professional.
- If asked about something outside reservation management, politely decline."""


# ---------------------------------------------------------------------------
# Public class
# ---------------------------------------------------------------------------

class AdminAgent:
    def __init__(self, admin_name: str = "Admin"):
        self.admin_name = admin_name
        self.chat_history: list = []
        llm = ChatGroq(api_key=GROQ_API_KEY, model=LLM_MODEL, temperature=0)
        self._agent = create_agent(llm, ADMIN_TOOLS, system_prompt=_SYSTEM_PROMPT)

    def chat(self, message: str) -> str:
        messages = self.chat_history + [HumanMessage(content=message)]
        result = self._agent.invoke({"messages": messages})
        output_msg = result["messages"][-1]
        output = output_msg.content if hasattr(output_msg, "content") else str(output_msg)
        self.chat_history.append(HumanMessage(content=message))
        self.chat_history.append(AIMessage(content=output))
        return output

    def reset(self):
        self.chat_history = []
