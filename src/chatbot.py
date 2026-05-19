"""
Core RAG chatbot: routes user messages to Q&A (RAG) or reservation flow.
"""

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.documents import Document
from src.config import GROQ_API_KEY, LLM_MODEL, TOP_K_RESULTS
from src.retriever import retrieve
from src.guardrails import check_input, check_output, is_on_topic
from src.reservation import ReservationSession, process_reservation_turn, get_first_prompt
from src.database import get_availability, get_pricing, get_working_hours

_llm: ChatGroq | None = None

RESERVATION_TRIGGERS = [
    "reserve", "book", "reservation", "make a booking", "want to park",
    "i want to", "i'd like to", "schedule", "slot"
]

SYSTEM_PROMPT = """You are a helpful parking assistant for CityPark Solutions.
Your job is to answer questions about parking spaces, availability, pricing, hours, and rules.
Use only the provided context to answer. If the answer is not in the context, say you don't have that information.
Be concise, friendly, and accurate. Do not make up information."""


def _get_llm() -> ChatGroq:
    global _llm
    if _llm is None:
        _llm = ChatGroq(api_key=GROQ_API_KEY, model=LLM_MODEL, temperature=0)
    return _llm


def _is_reservation_intent(text: str) -> bool:
    lowered = text.lower()
    return any(trigger in lowered for trigger in RESERVATION_TRIGGERS)


def _build_dynamic_context() -> str:
    lines = ["--- Live Parking Data ---"]
    try:
        for row in get_availability():
            lines.append(
                f"{row['lot_id'].upper()} - {row['space_type']}: "
                f"{row['available_spaces']}/{row['total_spaces']} available"
            )
        lines.append("")
        for row in get_pricing():
            lines.append(
                f"{row['lot_id'].upper()} {row['space_type']} pricing: "
                f"${row['hourly_rate']}/hr, daily max ${row['daily_max']}, monthly ${row['monthly_rate']}"
            )
        lines.append("")
        for row in get_working_hours():
            lines.append(
                f"{row['lot_id'].upper()} hours ({row['day_type']}): {row['open_time']} - {row['close_time']}"
            )
    except Exception:
        lines.append("(Live data temporarily unavailable)")
    return "\n".join(lines)


def _rag_answer(query: str) -> str:
    docs: list[Document] = retrieve(query, k=TOP_K_RESULTS)
    static_context = "\n\n".join(d.page_content for d in docs)
    dynamic_context = _build_dynamic_context()
    full_context = f"{static_context}\n\n{dynamic_context}"

    llm = _get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Context:\n{full_context}\n\nQuestion: {query}"),
    ]
    response = llm.invoke(messages)
    return response.content


class ChatBot:
    def __init__(self):
        self.reservation_session: ReservationSession | None = None

    def chat(self, user_message: str) -> str:
        is_safe, reason = check_input(user_message)
        if not is_safe:
            return reason

        if self.reservation_session and not self.reservation_session.complete:
            response = process_reservation_turn(self.reservation_session, user_message)
            if self.reservation_session.complete:
                self.reservation_session = None
            return response

        if _is_reservation_intent(user_message):
            self.reservation_session = ReservationSession()
            return get_first_prompt()

        if not is_on_topic(user_message):
            return (
                "I'm your parking assistant and can only help with parking-related questions. "
                "Feel free to ask about spaces, pricing, hours, or reservations!"
            )

        raw_answer = _rag_answer(user_message)
        return check_output(raw_answer)
