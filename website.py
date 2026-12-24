import streamlit as st

from auth import initialize_auth_state, render_sign_in


st.set_page_config(page_title="CyberBank", page_icon="🏦")
initialize_auth_state()

if st.session_state.user:
    st.switch_page("dashboard.py")

render_sign_in()
