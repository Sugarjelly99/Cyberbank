import streamlit as st

st.set_page_config(page_title="CyberBank | CyberPulse", page_icon="🏦", layout="wide")

login_page = st.Page("website.py", title="Sign in", icon="🏦", default=True)
dashboard_page = st.Page("dashboard.py", title="CyberPulse", icon="🛡️")

# Keep both pages registered so sign-in and sign-out can always switch pages.
# The dashboard itself stops before rendering when the session is signed out.
st.navigation([login_page, dashboard_page], position="hidden").run()
