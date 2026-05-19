"""
Streamlit UI for the Parking RAG Chatbot.
Run: streamlit run app.py
"""

import streamlit as st
from src.database import init_db, get_availability, get_pricing, get_recent_reservations
from src.chatbot import ChatBot

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CityPark Assistant",
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Global ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* ── Header banner ── */
.header-banner {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    border-radius: 16px;
    padding: 24px 32px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 18px;
}
.header-title { font-size: 28px; font-weight: 700; color: #ffffff; margin: 0; }
.header-sub { font-size: 14px; color: #94a3b8; margin: 4px 0 0 0; }
.header-badge {
    background: #22c55e;
    color: #fff;
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 12px;
    font-weight: 600;
    margin-left: auto;
    animation: pulse 2s infinite;
}
@keyframes pulse {
    0%,100% { opacity: 1; }
    50% { opacity: 0.6; }
}

/* ── Chat bubbles ── */
.chat-row { display: flex; margin: 8px 0; align-items: flex-end; gap: 10px; }
.chat-row.user { flex-direction: row-reverse; }

.bubble {
    max-width: 72%;
    padding: 12px 16px;
    border-radius: 18px;
    font-size: 14.5px;
    line-height: 1.6;
    word-wrap: break-word;
}
.bubble.bot {
    background: #1e293b;
    color: #e2e8f0;
    border-bottom-left-radius: 4px;
}
.bubble.user {
    background: linear-gradient(135deg, #0ea5e9, #2563eb);
    color: #ffffff;
    border-bottom-right-radius: 4px;
}
.avatar {
    width: 34px; height: 34px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 16px;
    flex-shrink: 0;
}
.avatar.bot { background: #0f172a; border: 2px solid #22c55e; }
.avatar.user { background: #1d4ed8; }

/* ── Booking card ── */
.booking-card {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-left: 4px solid #22c55e;
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
    font-size: 13px;
    color: #cbd5e1;
}
.booking-card .booking-id {
    font-size: 11px;
    color: #22c55e;
    font-weight: 600;
    margin-bottom: 4px;
}
.booking-card .booking-name {
    font-weight: 600;
    color: #f1f5f9;
    font-size: 14px;
}
.booking-card .booking-detail {
    color: #94a3b8;
    font-size: 12px;
    margin-top: 2px;
}
.booking-card .status-badge {
    display: inline-block;
    background: #14532d;
    color: #22c55e;
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
    margin-top: 6px;
}

/* ── Availability pill ── */
.avail-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: 6px 0;
    font-size: 13px;
    color: #cbd5e1;
}
.avail-pill {
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 600;
}
.avail-high { background: #14532d; color: #22c55e; }
.avail-med  { background: #713f12; color: #fbbf24; }
.avail-low  { background: #7f1d1d; color: #f87171; }

/* ── Quick action buttons ── */
.stButton > button {
    border-radius: 999px !important;
    font-size: 13px !important;
    padding: 6px 16px !important;
    border: 1px solid #334155 !important;
    background: #1e293b !important;
    color: #94a3b8 !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    background: #0ea5e9 !important;
    color: #fff !important;
    border-color: #0ea5e9 !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: #0a0f1e;
}
.sidebar-section-title {
    font-size: 11px;
    font-weight: 700;
    color: #475569;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    margin: 18px 0 10px 0;
}
.lot-card {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
.lot-name { font-weight: 600; color: #f1f5f9; font-size: 13px; }
.lot-sub  { color: #64748b; font-size: 11px; margin-top: 2px; }

/* ── Stat tiles ── */
.stat-row { display: flex; gap: 10px; margin-bottom: 12px; }
.stat-tile {
    flex: 1;
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 10px 12px;
    text-align: center;
}
.stat-value { font-size: 22px; font-weight: 700; color: #22c55e; }
.stat-label { font-size: 10px; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }

/* ── Divider ── */
hr { border-color: #1e293b !important; }

/* Hide default streamlit elements */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Session init ─────────────────────────────────────────────────────────────
if "db_ready" not in st.session_state:
    init_db()
    st.session_state.db_ready = True

if "bot" not in st.session_state:
    st.session_state.bot = ChatBot()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "👋 Hi! I'm your **CityPark Assistant**.\n\n"
                "I can help you with:\n"
                "- 🕐 Parking hours & availability\n"
                "- 💰 Prices and plans\n"
                "- 📍 Location details\n"
                "- 📋 Making a reservation\n\n"
                "What can I help you with today?"
            ),
        }
    ]

if "booking_count" not in st.session_state:
    st.session_state.booking_count = 0

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 16px 0 8px 0;">
        <div style="font-size:40px;">🅿️</div>
        <div style="font-size:18px; font-weight:700; color:#f1f5f9;">CityPark</div>
        <div style="font-size:11px; color:#64748b;">Smart Parking Solutions</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Live Availability ──
    st.markdown('<div class="sidebar-section-title">🟢 Live Availability</div>', unsafe_allow_html=True)

    try:
        availability = get_availability()
        lots = {}
        for row in availability:
            lid = row["lot_id"]
            if lid not in lots:
                lots[lid] = []
            lots[lid].append(row)

        lot_labels = {"lot_a": "Lot A · Main Entrance", "lot_b": "Lot B · East Wing"}

        for lot_id, spaces in lots.items():
            total = sum(r["total_spaces"] for r in spaces)
            avail = sum(r["available_spaces"] for r in spaces)
            pct = avail / total if total > 0 else 0
            pill_class = "avail-high" if pct > 0.5 else ("avail-med" if pct > 0.2 else "avail-low")
            pill_text = f"{avail} free"

            st.markdown(f"""
            <div class="lot-card">
                <div class="lot-name">{lot_labels.get(lot_id, lot_id)}</div>
                <div class="lot-sub">{total} total spaces</div>
                <div class="avail-row" style="margin-top:8px;">
                    <span>{avail}/{total} available</span>
                    <span class="avail-pill {pill_class}">{pill_text}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.progress(pct)

            with st.expander("Space breakdown", expanded=False):
                for r in spaces:
                    p = r["available_spaces"] / r["total_spaces"] if r["total_spaces"] > 0 else 0
                    pc = "avail-high" if p > 0.5 else ("avail-med" if p > 0.2 else "avail-low")
                    st.markdown(f"""
                    <div class="avail-row">
                        <span>{r["space_type"].title()}</span>
                        <span class="avail-pill {pc}">{r["available_spaces"]}/{r["total_spaces"]}</span>
                    </div>
                    """, unsafe_allow_html=True)

    except Exception as e:
        st.warning("Availability data unavailable")

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Quick Pricing ──
    st.markdown('<div class="sidebar-section-title">💰 Pricing</div>', unsafe_allow_html=True)
    try:
        pricing = get_pricing()
        for row in pricing:
            lot_label = "Lot A" if row["lot_id"] == "lot_a" else "Lot B"
            st.markdown(f"""
            <div class="avail-row">
                <span>{lot_label} · {row["space_type"].title()}</span>
                <span style="color:#f1f5f9; font-weight:600;">${row["hourly_rate"]}/hr</span>
            </div>
            """, unsafe_allow_html=True)
    except Exception:
        st.warning("Pricing data unavailable")

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Recent Bookings ──
    st.markdown('<div class="sidebar-section-title">📋 Recent Bookings</div>', unsafe_allow_html=True)

    try:
        reservations = get_recent_reservations(limit=6)
        if reservations:
            lot_short = {"lot_a": "Lot A", "lot_b": "Lot B"}
            for r in reservations:
                st.markdown(f"""
                <div class="booking-card">
                    <div class="booking-id">Reservation #{r["id"]}</div>
                    <div class="booking-name">{r["name"]} {r["surname"]}</div>
                    <div class="booking-detail">🚗 {r["car_number"]}</div>
                    <div class="booking-detail">📍 {lot_short.get(r["lot_id"], r["lot_id"])}</div>
                    <div class="booking-detail">🕐 {r["start_datetime"]}</div>
                    <div class="booking-detail">🔚 {r["end_datetime"]}</div>
                    <span class="status-badge">● {r["status"].upper()}</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown(
                '<div style="color:#475569; font-size:13px; text-align:center; padding:12px 0;">No bookings yet</div>',
                unsafe_allow_html=True
            )
    except Exception:
        st.warning("Could not load bookings")

# ── Main area ─────────────────────────────────────────────────────────────────
# Header banner
total_avail = 0
try:
    total_avail = sum(r["available_spaces"] for r in get_availability())
except Exception:
    pass

st.markdown(f"""
<div class="header-banner">
    <div style="font-size:42px;">🅿️</div>
    <div>
        <p class="header-title">CityPark Assistant</p>
        <p class="header-sub">Powered by RAG · Groq LLaMA 3.3 · ChromaDB</p>
    </div>
    <div class="header-badge">● {total_avail} spaces available</div>
</div>
""", unsafe_allow_html=True)

# Quick action buttons
st.markdown("**Quick actions:**")
cols = st.columns(5)
quick_actions = [
    ("🕐 Hours", "What are the parking hours?"),
    ("💰 Prices", "What are the parking prices?"),
    ("📍 Location", "Where is the parking lot?"),
    ("⚡ EV Spots", "Are there EV charging stations?"),
    ("📋 Reserve", "I want to make a reservation"),
]
for col, (label, prompt) in zip(cols, quick_actions):
    with col:
        if st.button(label, use_container_width=True):
            st.session_state.pending_quick = prompt

st.markdown("<hr>", unsafe_allow_html=True)

# ── Chat messages ─────────────────────────────────────────────────────────────
chat_container = st.container()

with chat_container:
    for msg in st.session_state.messages:
        role = msg["role"]
        content = msg["content"]
        if role == "assistant":
            st.markdown(f"""
            <div class="chat-row bot">
                <div class="avatar bot">🅿️</div>
                <div class="bubble bot">{content.replace(chr(10), '<br>')}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="chat-row user">
                <div class="avatar user">👤</div>
                <div class="bubble user">{content.replace(chr(10), '<br>')}</div>
            </div>
            """, unsafe_allow_html=True)

# ── Handle quick action ───────────────────────────────────────────────────────
def _process(user_input: str):
    st.session_state.messages.append({"role": "user", "content": user_input})
    response = st.session_state.bot.chat(user_input)
    st.session_state.messages.append({"role": "assistant", "content": response})
    # detect if a booking was just completed (reservation ID line in response)
    if "Reservation ID" in response or "reservation has been submitted" in response.lower():
        st.session_state.booking_count += 1
        st.toast("📋 Reservation submitted — pending admin approval", icon="⏳")

if "pending_quick" in st.session_state:
    _process(st.session_state.pop("pending_quick"))
    st.rerun()

# ── Chat input ────────────────────────────────────────────────────────────────
if user_input := st.chat_input("Ask about parking, prices, hours, or type 'reserve'..."):
    _process(user_input)
    st.rerun()
