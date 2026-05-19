"""
Admin Portal — reservation management dashboard + LangChain agent chat.
"""

import streamlit as st
from datetime import datetime
from src.config import ADMIN_PASSWORD
from src.admin_agent import AdminAgent
from src.database import (
    get_pending_reservations,
    get_recent_reservations,
    get_reservation_by_id,
    update_reservation_status,
    get_pricing,
    get_availability,
)
from src.mcp_client import notify_reservation_approved

# ---------------------------------------------------------------------------
# Auth gate
# ---------------------------------------------------------------------------

if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

if not st.session_state.admin_authenticated:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("")
        st.markdown("")
        st.markdown("## 🔐 Admin Portal")
        st.caption("Parking reservation management system")
        st.markdown("---")
        with st.form("login_form"):
            admin_name = st.text_input("👤 Your name")
            password = st.text_input("🔑 Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                if password == ADMIN_PASSWORD and admin_name.strip():
                    st.session_state.admin_authenticated = True
                    st.session_state.admin_name = admin_name.strip()
                    st.session_state.admin_agent = AdminAgent(admin_name.strip())
                    st.session_state.admin_messages = []
                    st.rerun()
                else:
                    st.error("Invalid credentials. Try again.")
    st.stop()

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
.admin-header {
    background: linear-gradient(135deg, #1e1b4b, #312e81, #3730a3);
    border-radius: 12px;
    padding: 20px 28px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.admin-header-title { font-size: 22px; font-weight: 700; color: #fff; margin: 0; }
.admin-header-sub { font-size: 12px; color: #a5b4fc; margin: 2px 0 0 0; }
.stat-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}
.stat-num { font-size: 28px; font-weight: 700; }
.stat-label { font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
.pending-color { color: #fbbf24; }
.approved-color { color: #22c55e; }
.rejected-color { color: #ef4444; }
.total-color { color: #60a5fa; }
.revenue-color { color: #a78bfa; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _calculate_hours(start_str: str, end_str: str) -> float:
    try:
        fmt = "%Y-%m-%d %H:%M"
        start = datetime.strptime(start_str.strip(), fmt)
        end = datetime.strptime(end_str.strip(), fmt)
        delta = (end - start).total_seconds() / 3600
        return max(delta, 0)
    except Exception:
        return 0.0


def _get_rate(lot_id: str, space_type: str) -> float:
    pricing = get_pricing()
    for p in pricing:
        if p["lot_id"] == lot_id and p["space_type"] == space_type:
            return p["hourly_rate"]
    for p in pricing:
        if p["lot_id"] == lot_id:
            return p["hourly_rate"]
    return 2.50


def _calc_cost(r: dict) -> float:
    hours = _calculate_hours(r["start_datetime"], r["end_datetime"])
    rate = _get_rate(r["lot_id"], r.get("space_type", "standard"))
    return round(hours * rate, 2)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown(f"""
<div class="admin-header">
    <div style="font-size:36px;">🔐</div>
    <div>
        <p class="admin-header-title">Admin Portal</p>
        <p class="admin-header-sub">Logged in as {st.session_state.admin_name}</p>
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

all_reservations = get_recent_reservations(limit=200)
pending = [r for r in all_reservations if r["status"] == "pending"]
approved = [r for r in all_reservations if r["status"] == "approved"]
rejected = [r for r in all_reservations if r["status"] == "rejected"]

total_revenue = sum(_calc_cost(r) for r in approved)

# ---------------------------------------------------------------------------
# Stats row
# ---------------------------------------------------------------------------

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-num pending-color">{len(pending)}</div>
        <div class="stat-label">Pending</div>
    </div>""", unsafe_allow_html=True)
with col2:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-num approved-color">{len(approved)}</div>
        <div class="stat-label">Approved</div>
    </div>""", unsafe_allow_html=True)
with col3:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-num rejected-color">{len(rejected)}</div>
        <div class="stat-label">Rejected</div>
    </div>""", unsafe_allow_html=True)
with col4:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-num total-color">{len(all_reservations)}</div>
        <div class="stat-label">Total</div>
    </div>""", unsafe_allow_html=True)
with col5:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-num revenue-color">${total_revenue:.2f}</div>
        <div class="stat-label">Revenue</div>
    </div>""", unsafe_allow_html=True)

st.markdown("")

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tab_pending, tab_approved, tab_rejected, tab_revenue, tab_occupancy, tab_chat = st.tabs(
    ["⏳ Pending", "✅ Approved", "❌ Rejected", "💰 Revenue", "🅿️ Occupancy", "💬 Agent Chat"]
)

# --- Pending tab ---
with tab_pending:
    if not pending:
        st.info("No pending reservations. All caught up!")
    else:
        for r in pending:
            cost = _calc_cost(r)
            with st.container():
                c1, c2, c3 = st.columns([5, 1, 1])
                with c1:
                    st.markdown(
                        f"**#{r['id']}** — {r['name']} {r['surname']}  \n"
                        f"🚗 `{r['car_number']}` · 📍 {r['lot_id'].replace('_', ' ').title()} · "
                        f"🕐 {r['start_datetime']} → {r['end_datetime']} · "
                        f"💰 **${cost:.2f}**"
                    )
                with c2:
                    if st.button("✅ Approve", key=f"approve_{r['id']}"):
                        update_reservation_status(
                            r["id"], "approved", "", st.session_state.admin_name
                        )
                        record = get_reservation_by_id(r["id"])
                        if record:
                            notify_reservation_approved(record)
                        st.toast(f"Reservation #{r['id']} approved & recorded!", icon="✅")
                        st.rerun()
                with c3:
                    if st.button("❌ Reject", key=f"reject_{r['id']}"):
                        update_reservation_status(
                            r["id"], "rejected", "Rejected by admin", st.session_state.admin_name
                        )
                        st.toast(f"Reservation #{r['id']} rejected.", icon="❌")
                        st.rerun()
                st.divider()

# --- Approved tab ---
with tab_approved:
    if not approved:
        st.info("No approved reservations yet.")
    else:
        for r in approved:
            cost = _calc_cost(r)
            hours = _calculate_hours(r["start_datetime"], r["end_datetime"])
            st.markdown(
                f"🟢 **#{r['id']}** — {r['name']} {r['surname']} · "
                f"`{r['car_number']}` · {r['lot_id'].replace('_', ' ').title()} · "
                f"{r['start_datetime']} → {r['end_datetime']} · "
                f"⏱ {hours:.1f}h · 💰 **${cost:.2f}**"
            )
            st.divider()

# --- Rejected tab ---
with tab_rejected:
    if not rejected:
        st.info("No rejected reservations.")
    else:
        for r in rejected:
            st.markdown(
                f"🔴 **#{r['id']}** — {r['name']} {r['surname']} · "
                f"`{r['car_number']}` · {r['lot_id'].replace('_', ' ').title()} · "
                f"{r['start_datetime']} → {r['end_datetime']}"
            )
            st.divider()

# --- Revenue tab ---
with tab_revenue:
    st.subheader("💰 Revenue Breakdown")

    if not approved:
        st.info("No approved reservations — no revenue yet.")
    else:
        st.markdown("**Revenue per vehicle:**")
        car_revenue = {}
        for r in approved:
            cost = _calc_cost(r)
            key = f"{r['car_number']} ({r['name']} {r['surname']})"
            car_revenue[key] = car_revenue.get(key, 0) + cost

        for car, rev in sorted(car_revenue.items(), key=lambda x: -x[1]):
            st.markdown(f"- 🚗 **{car}** — ${rev:.2f}")

        st.divider()

        st.markdown("**Revenue per lot:**")
        lot_revenue = {}
        for r in approved:
            cost = _calc_cost(r)
            lot_label = r["lot_id"].replace("_", " ").title()
            lot_revenue[lot_label] = lot_revenue.get(lot_label, 0) + cost

        col1, col2 = st.columns(len(lot_revenue) if lot_revenue else 1)
        for i, (lot, rev) in enumerate(lot_revenue.items()):
            with [col1, col2][i % 2]:
                st.metric(lot, f"${rev:.2f}")

        st.divider()

        total_hours = sum(_calculate_hours(r["start_datetime"], r["end_datetime"]) for r in approved)
        avg_cost = total_revenue / len(approved) if approved else 0
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Total Revenue", f"${total_revenue:.2f}")
        with c2:
            st.metric("Avg per Booking", f"${avg_cost:.2f}")
        with c3:
            st.metric("Total Hours Sold", f"{total_hours:.1f}h")

# --- Occupancy tab ---
with tab_occupancy:
    st.subheader("🅿️ Lot Occupancy Overview")

    availability = get_availability()
    lots = {}
    for row in availability:
        lid = row["lot_id"]
        if lid not in lots:
            lots[lid] = []
        lots[lid].append(row)

    lot_labels = {"lot_a": "Lot A — Main Entrance", "lot_b": "Lot B — East Wing"}

    for lot_id, spaces in lots.items():
        total = sum(s["total_spaces"] for s in spaces)
        avail = sum(s["available_spaces"] for s in spaces)
        occupied = total - avail
        pct = occupied / total if total > 0 else 0

        st.markdown(f"### {lot_labels.get(lot_id, lot_id)}")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Spaces", total)
        with col2:
            st.metric("Occupied", occupied)
        with col3:
            st.metric("Available", avail)

        st.progress(pct, text=f"{pct*100:.0f}% occupied")

        with st.expander("Space type breakdown"):
            for s in spaces:
                occ = s["total_spaces"] - s["available_spaces"]
                st.markdown(
                    f"- **{s['space_type'].title()}**: "
                    f"{occ}/{s['total_spaces']} occupied, "
                    f"{s['available_spaces']} free"
                )
        st.divider()

    st.markdown("### 💰 Pricing Table")
    pricing = get_pricing()
    pricing_data = []
    for p in pricing:
        pricing_data.append({
            "Lot": p["lot_id"].replace("_", " ").title(),
            "Space Type": p["space_type"].title(),
            "Hourly": f"${p['hourly_rate']:.2f}",
            "Daily Max": f"${p['daily_max']:.2f}",
            "Monthly": f"${p['monthly_rate']:.2f}",
        })
    st.table(pricing_data)

# --- Agent Chat tab ---
with tab_chat:
    st.caption(
        "Chat with the AI admin agent — try: "
        "*'show pending'*, *'approve 3'*, *'reject 2 reason: lot full'*, *'details of 1'*"
    )

    for msg in st.session_state.admin_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Type a command...", key="admin_chat"):
        st.session_state.admin_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Processing..."):
                response = st.session_state.admin_agent.chat(prompt)
            st.markdown(response)

        st.session_state.admin_messages.append({"role": "assistant", "content": response})
        st.rerun()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown(f"### 👤 {st.session_state.admin_name}")
    st.markdown(
        f"**{len(pending)}** pending · **{len(approved)}** approved · "
        f"**{len(rejected)}** rejected"
    )
    st.metric("💰 Total Revenue", f"${total_revenue:.2f}")
    st.divider()
    if st.button("🔄 Refresh", use_container_width=True):
        st.rerun()
    if st.button("🚪 Logout", use_container_width=True):
        for key in ["admin_authenticated", "admin_name", "admin_agent", "admin_messages"]:
            st.session_state.pop(key, None)
        st.rerun()
