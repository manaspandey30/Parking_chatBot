"""
Admin portal — password-gated Streamlit page.
Backed by a LangChain tool-calling agent that can list, approve, and reject reservations.
"""

import streamlit as st
from src.config import ADMIN_PASSWORD
from src.admin_agent import AdminAgent
from src.database import get_pending_reservations, get_recent_reservations

st.set_page_config(page_title="Admin Portal", page_icon="🔐", layout="wide")

# ---------------------------------------------------------------------------
# Auth gate
# ---------------------------------------------------------------------------

if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

if not st.session_state.admin_authenticated:
    st.title("🔐 Admin Portal")
    st.caption("Parking reservation management")
    with st.form("login_form"):
        admin_name = st.text_input("Your name")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        if submitted:
            if password == ADMIN_PASSWORD and admin_name.strip():
                st.session_state.admin_authenticated = True
                st.session_state.admin_name = admin_name.strip()
                st.session_state.admin_agent = AdminAgent(admin_name.strip())
                st.session_state.admin_messages = []
                st.rerun()
            else:
                st.error("Invalid credentials.")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown(f"### 👤 {st.session_state.admin_name}")
    pending = get_pending_reservations()
    pending_count = len(pending)
    if pending_count:
        st.warning(f"⏳ {pending_count} pending reservation(s)")
    else:
        st.success("✅ No pending reservations")

    st.divider()
    st.markdown("**Recent Activity**")
    recent = get_recent_reservations(limit=8)
    for r in recent:
        status = r["status"]
        badge = {"pending": "🟡", "approved": "🟢", "rejected": "🔴"}.get(status, "⚪")
        st.markdown(
            f"{badge} **#{r['id']}** {r['name']} {r['surname']}  \n"
            f"`{r['lot_id']}` · {r['status']}"
        )

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Refresh"):
            st.rerun()
    with col2:
        if st.button("🚪 Logout"):
            for key in ["admin_authenticated", "admin_name", "admin_agent", "admin_messages"]:
                st.session_state.pop(key, None)
            st.rerun()

# ---------------------------------------------------------------------------
# Main chat UI
# ---------------------------------------------------------------------------

st.title("🔐 Admin Portal")
st.caption("Chat with the admin agent — try: *'show pending'*, *'approve 3'*, *'reject 2 reason: lot full'*")

for msg in st.session_state.admin_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Type a command..."):
    st.session_state.admin_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Processing..."):
            response = st.session_state.admin_agent.chat(prompt)
        st.markdown(response)

    st.session_state.admin_messages.append({"role": "assistant", "content": response})
    st.rerun()
