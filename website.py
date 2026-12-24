import time
import streamlit as st

st.set_page_config(page_title="CyberBank", page_icon="🏦")
st.markdown("""<style>
.stApp {background:radial-gradient(circle at 50% 0%, #12377a, #06102b 60%)}
h1,h2,h3,p,label,[data-testid=stMetricValue] {color:#eaf1ff !important}
header[data-testid=stHeader] {background:transparent}
</style>""", unsafe_allow_html=True)

s = st.session_state
for k, v in {"user": None, "balance": 5000, "failed": 0, "locked": 0.0,
             "attacked": False, "log": []}.items():
    s.setdefault(k, v)

def note(text):
    s.log.insert(0, f"{time.strftime('%H:%M:%S')} · {text}")

if s.user is None:
    st.title("🏦 Welcome to CyberBank")
    st.write("A simulated bank that keeps working during a cyberattack.")
    st.info("Demo account: **alice** / **alice123**. Never enter a real password.")
    with st.form("signin"):
        name = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            wait = int(s.locked - time.time())
            if wait > 0:
                st.error(f"Locked after too many attempts. Try again in {wait} seconds.")
            elif (name, password) == ("alice", "alice123"):
                s.user, s.failed = "Alice", 0
                note("Signed in")
                st.rerun()
            else:
                s.failed += 1
                if s.failed >= 5:
                    s.locked, s.failed = time.time() + 60, 0
                    note("Brute force blocked: sign-in locked for 60 seconds")
                    st.error("Too many attempts. Sign-in locked for 60 seconds.")
                else:
                    st.error(f"Wrong username or password. {5 - s.failed} tries left.")
    st.caption("Try a wrong password five times to see the protection.")
else:
    st.title(f"Welcome, {s.user} 👋")
    server = "Backup" if s.attacked else "Primary"
    a, b = st.columns(2)
    a.metric("Balance", f"${s.balance:,}")
    b.metric("Payments server", server)
    with st.form("pay", clear_on_submit=True):
        amount = st.number_input("Send money to Bob ($)", min_value=1, value=100)
        if st.form_submit_button("Send"):
            if amount > s.balance:
                st.error("Insufficient funds")
            else:
                s.balance -= int(amount)
                note(f"Sent ${int(amount)} to Bob using the {server.lower()} server")
                st.rerun()
    st.subheader("Security demo")
    label = "Approve recovery (admin)" if s.attacked else "Simulate attack on payments"
    if st.button(label):
        s.attacked = not s.attacked
        note("Primary isolated, payments moved to backup" if s.attacked
             else "Recovery approved, payments back on primary")
        st.rerun()
    if st.button("Sign out"):
        s.user = None
        st.rerun()

if s.log:
    st.subheader("Activity")
    for line in s.log[:8]:
        st.write(line)
st.caption("Student prototype. All users, money and attacks are simulated.")
