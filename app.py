import streamlit as st

pages = [st.Page("website.py", title="CyberBank", icon="🏦", default=True)]

if st.session_state.get("user"):   # only after signing in
    pages.append(st.Page("dashboard.py", title="CyberPulse", icon="🛡️"))

st.navigation(pages).run()
