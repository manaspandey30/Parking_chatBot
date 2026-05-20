"""
LangGraph workflow: orchestrates the full parking reservation pipeline.

Graph nodes:
1. user_interaction — RAG Q&A + reservation slot filling
2. admin_review — human-in-the-loop approval/rejection
3. record_confirmation — MCP server file recording

The graph models the complete lifecycle:
  user_interaction → (reservation submitted) → admin_review → (approved) → record_confirmation
"""

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, END

from src.chatbot import ChatBot, _is_reservation_intent, _rag_answer
from src.guardrails import check_input, check_output, is_on_topic
from src.reservation import ReservationSession, process_reservation_turn, get_first_prompt
from src.database import (
    get_pending_reservations,
    get_reservation_by_id,
    update_reservation_status,
    save_reservation,
)
from src.mcp_client import notify_reservation_approved


# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------

class WorkflowState(TypedDict):
    user_message: str
    response: str
    reservation_id: int | None
    reservation_status: str  # "none", "pending", "approved", "rejected"
    admin_decision: str  # "approve", "reject", ""
    admin_notes: str
    admin_name: str
    mcp_recorded: bool
    node_path: list[str]  # tracks which nodes were visited


# ---------------------------------------------------------------------------
# Node: User Interaction
# ---------------------------------------------------------------------------

def user_interaction_node(state: WorkflowState) -> WorkflowState:
    """Handles user messages: guardrails, RAG Q&A, or reservation slot filling."""
    user_message = state["user_message"]
    node_path = state.get("node_path", []) + ["user_interaction"]

    # Safety check
    is_safe, reason = check_input(user_message)
    if not is_safe:
        return {**state, "response": reason, "node_path": node_path}

    # Check reservation intent
    if _is_reservation_intent(user_message):
        return {
            **state,
            "response": get_first_prompt(),
            "reservation_status": "none",
            "node_path": node_path,
        }

    # Topic check
    if not is_on_topic(user_message):
        return {
            **state,
            "response": "I'm your parking assistant and can only help with parking-related questions.",
            "node_path": node_path,
        }

    # RAG answer
    raw_answer = _rag_answer(user_message)
    return {**state, "response": check_output(raw_answer), "node_path": node_path}


# ---------------------------------------------------------------------------
# Node: Admin Review (human-in-the-loop)
# ---------------------------------------------------------------------------

def admin_review_node(state: WorkflowState) -> WorkflowState:
    """Processes admin decision on a pending reservation."""
    reservation_id = state.get("reservation_id")
    decision = state.get("admin_decision", "")
    admin_notes = state.get("admin_notes", "")
    admin_name = state.get("admin_name", "admin")
    node_path = state.get("node_path", []) + ["admin_review"]

    if not reservation_id:
        return {
            **state,
            "response": "No reservation ID provided for review.",
            "node_path": node_path,
        }

    if decision == "approve":
        success = update_reservation_status(reservation_id, "approved", admin_notes, admin_name)
        if success:
            return {
                **state,
                "reservation_status": "approved",
                "response": f"Reservation #{reservation_id} approved by {admin_name}.",
                "node_path": node_path,
            }
        return {**state, "response": f"Reservation #{reservation_id} not found.", "node_path": node_path}

    elif decision == "reject":
        success = update_reservation_status(reservation_id, "rejected", admin_notes, admin_name)
        if success:
            return {
                **state,
                "reservation_status": "rejected",
                "response": f"Reservation #{reservation_id} rejected. Reason: {admin_notes}",
                "node_path": node_path,
            }
        return {**state, "response": f"Reservation #{reservation_id} not found.", "node_path": node_path}

    return {**state, "response": "Invalid decision. Use 'approve' or 'reject'.", "node_path": node_path}


# ---------------------------------------------------------------------------
# Node: Record Confirmation (MCP server)
# ---------------------------------------------------------------------------

def record_confirmation_node(state: WorkflowState) -> WorkflowState:
    """Sends approved reservation to MCP server for file recording."""
    reservation_id = state.get("reservation_id")
    node_path = state.get("node_path", []) + ["record_confirmation"]

    if not reservation_id:
        return {**state, "mcp_recorded": False, "node_path": node_path}

    record = get_reservation_by_id(reservation_id)
    if not record:
        return {
            **state,
            "mcp_recorded": False,
            "response": f"Could not find reservation #{reservation_id} for recording.",
            "node_path": node_path,
        }

    success = notify_reservation_approved(record)
    return {
        **state,
        "mcp_recorded": success,
        "response": (
            f"Reservation #{reservation_id} recorded to file."
            if success
            else f"Reservation #{reservation_id} approved but MCP server unavailable."
        ),
        "node_path": node_path,
    }


# ---------------------------------------------------------------------------
# Routing logic
# ---------------------------------------------------------------------------

def route_after_admin(state: WorkflowState) -> Literal["record_confirmation", "__end__"]:
    """After admin review, route to MCP recording if approved, otherwise end."""
    if state.get("reservation_status") == "approved":
        return "record_confirmation"
    return END


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_workflow() -> StateGraph:
    """Constructs the LangGraph workflow for the parking reservation pipeline."""
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("user_interaction", user_interaction_node)
    workflow.add_node("admin_review", admin_review_node)
    workflow.add_node("record_confirmation", record_confirmation_node)

    # Edges
    workflow.add_edge("user_interaction", END)
    workflow.add_conditional_edges("admin_review", route_after_admin)
    workflow.add_edge("record_confirmation", END)

    # Entry points — the graph can be entered at different nodes
    # depending on who is acting (user vs admin)
    workflow.set_entry_point("user_interaction")

    return workflow


def compile_workflow():
    """Returns a compiled, runnable graph."""
    return build_workflow().compile()


# ---------------------------------------------------------------------------
# Convenience runners
# ---------------------------------------------------------------------------

def run_user_query(message: str) -> dict:
    """Run the user interaction node for a single message."""
    graph = compile_workflow()
    result = graph.invoke({
        "user_message": message,
        "response": "",
        "reservation_id": None,
        "reservation_status": "none",
        "admin_decision": "",
        "admin_notes": "",
        "admin_name": "",
        "mcp_recorded": False,
        "node_path": [],
    })
    return result


def run_admin_approval(reservation_id: int, decision: str,
                       admin_name: str = "admin", notes: str = "") -> dict:
    """Run the admin review → MCP recording pipeline for a reservation."""
    workflow = StateGraph(WorkflowState)
    workflow.add_node("admin_review", admin_review_node)
    workflow.add_node("record_confirmation", record_confirmation_node)
    workflow.add_conditional_edges("admin_review", route_after_admin)
    workflow.add_edge("record_confirmation", END)
    workflow.set_entry_point("admin_review")

    graph = workflow.compile()
    result = graph.invoke({
        "user_message": "",
        "response": "",
        "reservation_id": reservation_id,
        "reservation_status": "pending",
        "admin_decision": decision,
        "admin_notes": notes,
        "admin_name": admin_name,
        "mcp_recorded": False,
        "node_path": [],
    })
    return result
