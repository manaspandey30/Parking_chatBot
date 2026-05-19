import streamlit as st

st.set_page_config(
    page_title="CityPark",
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded",
)

chatbot_page = st.Page("pages/chatbot.py", title="CityPark Assistant", icon="🅿️", default=True)
admin_page   = st.Page("pages/admin.py",   title="Admin Portal",       icon="🔐")

pg = st.navigation([chatbot_page, admin_page])
pg.run()
