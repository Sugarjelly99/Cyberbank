import time

import streamlit as st


def initialize_auth_state():
    defaults = {
        "user": None,
        "balance": 5000,
        "failed": 0,
        "locked": 0.0,
        "attacked": False,
        "log": [],
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def render_sign_in():
    initialize_auth_state()
    s = st.session_state

    st.markdown(
        """<style>
        .stApp {background:radial-gradient(circle at 50% 0%, #12377a, #06102b 60%)}
        h1,h2,h3,p,label,[data-testid="stMetricValue"] {color:#eaf1ff !important}
        header[data-testid="stHeader"] {background:transparent}
        </style>""",
        unsafe_allow_html=True,
    )
    st.title("🏦 Welcome to CyberBank")
    st.write("A simulated bank that keeps working during a cyberattack.")
    st.info("Demo account: **alice** / **alice123**. Never enter a real password.")

    with st.form("signin"):
        name = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        wait = int(s.locked - time.time())
        if wait > 0:
            st.error(f"Locked after too many attempts. Try again in {wait} seconds.")
        elif (name, password) == ("alice", "alice123"):
            s.user, s.failed = "Alice", 0
            s.log.insert(0, f"{time.strftime('%H:%M:%S')} · Signed in")
            st.rerun()
        else:
            s.failed += 1
            if s.failed >= 5:
                s.locked, s.failed = time.time() + 60, 0
                s.log.insert(0, f"{time.strftime('%H:%M:%S')} · Sign-in locked for 60 seconds")
                st.error("Too many attempts. Sign-in locked for 60 seconds.")
            else:
                st.error(f"Wrong username or password. {5 - s.failed} tries left.")

    st.caption("Try a wrong password five times to see the protection.")
