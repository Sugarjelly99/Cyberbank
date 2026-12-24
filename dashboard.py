
import json
import sqlite3
import urllib.request
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from auth import initialize_auth_state, render_sign_in

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="CyberPulse | Financial Security",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_auth_state()
if not st.session_state.user:
    render_sign_in()
    st.stop()

# =========================================================
# 2. CYBERPULSE THEME
# =========================================================

st.markdown("""
<style>

/* Main application */

.stApp {
    background:
        radial-gradient(ellipse at 85% 0%, #10295a 0%, transparent 40%),
        linear-gradient(135deg, #050d20, #08152e 65%, #071126);
    color: #eaf1ff;
}

.block-container {
    padding-top: 1.7rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #081a3d, #06132d);
    border-right: 1px solid #193b70;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #dce9ff;
}

[data-testid="stSidebar"] .stRadio label {
    color: #dce9ff !important;
    font-size: 15px;
    padding: 5px 0;
}

/* Headers and text */

h1, h2, h3, h4, p, label {
    color: #eaf1ff;
}

h1 {
    font-size: 36px !important;
    font-weight: 750 !important;
}

h2 {
    font-size: 24px !important;
}

h3 {
    font-size: 19px !important;
}

/* Metrics */

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #102650, #0a1938);
    border: 1px solid #244b83;
    border-radius: 12px;
    padding: 17px;
    min-height: 112px;
}

[data-testid="stMetricLabel"] {
    color: #9fb8dc !important;
}

[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-weight: 750;
}

/* Containers */

[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(12, 29, 62, 0.72);
    border: 1px solid #1c3d70;
    border-radius: 13px;
}

/* Buttons */

.stButton button {
    background: linear-gradient(90deg, #1265d8, #258cff);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    transition: 0.2s;
}

.stButton button:hover {
    background: #378fff;
    color: white;
    border: 1px solid #66b4ff;
}

/* Inputs */

.stTextInput input,
.stNumberInput input,
.stSelectbox div[data-baseweb="select"] {
    background-color: #0c2045;
    color: white;
    border-color: #28518a;
}

/* Dataframes */

[data-testid="stDataFrame"] {
    border: 1px solid #244574;
    border-radius: 10px;
}

/* Dividers */

hr {
    border-color: #1c3762;
}

/* Custom CyberPulse components */

.cp-logo {
    text-align: center;
    padding: 10px 0 20px;
}

.cp-shield {
    font-size: 48px;
    color: #36a5ff;
    text-shadow: 0 0 20px #168cff;
}

.cp-brand {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
}

.cp-brand span {
    color: #399cff;
}

.cp-tagline {
    color: #829ec8;
    font-size: 11px;
    letter-spacing: 2px;
    text-align: center;
}

.cp-hero {
    background: linear-gradient(110deg, #0b1b3c, #102b59 70%, #092044);
    border: 1px solid #24569a;
    border-radius: 15px;
    padding: 25px 28px;
    margin-bottom: 22px;
    position: relative;
    overflow: hidden;
}

.cp-hero h1 {
    font-size: 39px !important;
    margin-bottom: 5px;
}

.cp-hero h1 span {
    color: #3d9dff;
}

.cp-hero p {
    color: #a8c2e8;
    margin-bottom: 0;
}

.cp-hero-icon {
    font-size: 75px;
    text-align: center;
    color: #36a5ff;
    text-shadow: 0 0 30px #168cff;
}

.cp-panel-title {
    color: #eaf1ff;
    font-size: 18px;
    font-weight: 700;
    margin-bottom: 14px;
}

.cp-status {
    display: inline-block;
    padding: 7px 13px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 700;
}

.cp-green {
    background: #073e35;
    color: #35e6ae;
    border: 1px solid #13785d;
}

.cp-red {
    background: #4b1829;
    color: #ff8294;
    border: 1px solid #9e3450;
}

.cp-blue {
    background: #102e5b;
    color: #68b8ff;
    border: 1px solid #2869af;
}

.cp-footer {
    color: #7894bc;
    font-size: 12px;
    text-align: center;
    padding: 25px 0 5px;
}

.cp-muted {
    color: #8da8ce;
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 3. SESSION STATE
# =========================================================

s = st.session_state

s.setdefault("alerts", [])
s.setdefault("traffic", [])
s.setdefault("bank", "http://127.0.0.1:8010")
s.setdefault("replays", 0)


# =========================================================
# 4. BANK API CONNECTION
# =========================================================

def call(path, key=None):

    req = urllib.request.Request(
        s.bank.rstrip("/") + path,
        method="POST" if key else "GET",
        headers={"admin-key": key} if key else {}
    )

    try:
        with urllib.request.urlopen(req, timeout=3) as response:
            return json.load(response)

    except (OSError, ValueError):
        return None


status = call("/status")


# =========================================================
# 5. LOAD MACHINE LEARNING MODELS
# =========================================================

@st.cache_resource
def load():

    return (
        joblib.load("random_forest.joblib"),
        joblib.load("isolation_forest.joblib"),
        pd.read_csv("replay.csv")
    )


# =========================================================
# 6. NETWORK TRAFFIC REPLAY
# =========================================================

def replay():

    forest, iso, data = load()

    batch = data.sample(
        min(100, len(data))
    ).drop(columns=["Label"])

    known = forest.predict(batch)
    odd = iso.predict(batch) == -1

    now = datetime.now().strftime("%H:%M:%S")

    found = pd.Series(
        known[known != "BENIGN"]
    ).value_counts()

    for name, n in found.items():

        flood = "DoS" in name

        s.alerts.insert(0, {
            "Time": now,
            "Severity": "Critical" if flood else "Warning",
            "Type": name,
            "Flows": int(n),
            "Response (simulated)": (
                "Rate-limit source" if flood else "Lock source"
            )
        })

    unknown = int(
        ((known == "BENIGN") & odd).sum()
    )

    if unknown:

        s.alerts.insert(0, {
            "Time": now,
            "Severity": "Info",
            "Type": "Unusual traffic",
            "Flows": unknown,
            "Response (simulated)": "Admin review"
        })

    bad = int(
        ((known != "BENIGN") | odd).sum()
    )

    s.traffic.append({
        "Batch": s.replays + 1,
        "Normal": len(batch) - bad,
        "Suspicious": bad
    })

    s.replays += 1

    # Keep the most recent records
    s.alerts = s.alerts[:100]
    s.traffic = s.traffic[-30:]


# =========================================================
# 7. HELPER FUNCTIONS
# =========================================================

def panel_title(title, subtitle=None):

    st.markdown(
        f'<div class="cp-panel-title">{title}</div>',
        unsafe_allow_html=True
    )

    if subtitle:
        st.markdown(
            f'<div class="cp-muted">{subtitle}</div>',
            unsafe_allow_html=True
        )


def dark(fig, height=320):

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#dceaff"),
        margin=dict(l=15, r=15, t=35, b=15),
        height=height,
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color="#dceaff")
        ),
        xaxis=dict(
            gridcolor="#1c345a",
            zerolinecolor="#1c345a"
        ),
        yaxis=dict(
            gridcolor="#1c345a",
            zerolinecolor="#1c345a"
        )
    )

    st.plotly_chart(
        fig,
        width="stretch",
        theme=None
    )


def status_badge(is_online):

    if is_online:
        st.markdown(
            '<span class="cp-status cp-green">● SYSTEM ONLINE</span>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<span class="cp-status cp-red">● BANK OFFLINE</span>',
            unsafe_allow_html=True
        )


# =========================================================
# 8. MODEL PERFORMANCE DATA
# =========================================================

results = pd.DataFrame(
    [
        ["BENIGN", .999, 1.0, .999],
        ["DDoS", 1.0, .999, .999],
        ["DoS GoldenEye", .998, .993, .996],
        ["DoS Hulk", .998, .998, .998],
        ["DoS Slowhttptest", .960, .986, .973],
        ["DoS slowloris", .992, .988, .990],
        ["FTP-Patator", .999, .997, .998],
        ["SSH-Patator", .998, .993, .995]
    ],
    columns=["Class", "Precision", "Recall", "F1"]
)

average_f1 = results["F1"].mean()


# =========================================================
# 9. SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown("""
    <div class="cp-logo">
        <div class="cp-shield">🛡️</div>
        <div class="cp-brand">Cyber<span>Pulse</span></div>
        <div class="cp-tagline">FINANCIAL CYBERSECURITY</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.caption(f"Signed in as {s.user}")
    if st.button("Sign out", key="dashboard_sign_out"):
        s.user = None
        st.switch_page("website.py")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Transactions",
            "Alerts",
            "Analytics",
            "Settings",
            "About"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("### SYSTEM STATUS")

    if status is None:

        st.error("Bank service offline")

    elif status.get("primary") == "healthy":

        st.success("Primary server online")

    else:

        st.warning("Using backup server")

    st.markdown("---")

    st.markdown("""
    <div class="cp-tagline">
        SMARTER SECURITY.<br>
        SAFER FINANCE.
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# 10. TOP STATUS BAR
# =========================================================

top1, top2 = st.columns([5, 2])

with top1:

    st.caption("CYBERPULSE / FINANCIAL SECURITY PLATFORM")

with top2:

    st.markdown(
        f'<div style="text-align:right;color:#8faed6;font-size:12px">'
        f'● DEMO SESSION &nbsp; | &nbsp; {datetime.now().strftime("%d %b %Y, %I:%M %p")}'
        f'</div>',
        unsafe_allow_html=True
    )

st.divider()


# =========================================================
# PAGE 1: DASHBOARD
# =========================================================

if page == "Dashboard":

    # Hero section

    st.markdown("""
    <div class="cp-hero">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:15px">
            <div>
                <h1>Cyber<span>Pulse</span></h1>
                <h3>Intelligent Threat Detection & Financial System Protection</h3>
                <p>Recorded traffic replay. Advanced detection. Enhanced security.</p>
            </div>
            <div class="cp-hero-icon">🛡️</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # KPI cards

    a, b, c, d = st.columns(4)

    a.metric(
        "NETWORK FLOWS ANALYSED",
        f"{s.replays * 100:,}",
        "Recorded flow replays"
    )

    b.metric(
        "SUSPICIOUS ACTIVITY",
        sum(x["Flows"] for x in s.alerts),
        "Detected flows in session"
    )

    c.metric(
        "RANDOM FOREST AVG. F1",
        f"{average_f1 * 100:.1f}%",
        "Held-out test results"
    )

    d.metric(
        "BANK SERVICE",
        "Offline" if status is None else (
            "Primary" if status.get("primary") == "healthy" else "Backup"
        )
    )

    st.write("")

    # Replay button

    left, right = st.columns([3, 1])

    with left:

        st.markdown("### Network Security Overview")
        st.caption(
            "Analyse recorded CIC-IDS2017 network traffic using both ML models."
        )

    with right:

        if st.button("▶ Replay 100 Network Flows", width="stretch"):

            try:
                replay()
                st.rerun()

            except Exception as e:
                st.error(f"Replay failed: {e}")

    # Charts

    chart1, chart2 = st.columns([2, 1])

    with chart1:

        with st.container(border=True):

            panel_title(
                "📊 Network Traffic Overview",
                "Normal versus suspicious network flows across replay batches."
            )

            if s.traffic:

                traffic_df = pd.DataFrame(s.traffic)

                fig = px.area(
                    traffic_df,
                    markers=True,
                    x="Batch",
                    y=["Normal", "Suspicious"],
                    color_discrete_sequence=["#278fff", "#ff506b"]
                )

                dark(fig, 330)

            else:

                st.info("Replay network traffic to generate the chart.")

    with chart2:

        with st.container(border=True):

            panel_title("◉ Threat Distribution")

            if s.alerts:

                alert_df = pd.DataFrame(s.alerts)

                distribution = (
                    alert_df.groupby("Type")["Flows"]
                    .sum()
                    .reset_index()
                )

                fig = px.pie(
                    distribution,
                    names="Type",
                    values="Flows",
                    hole=0.68,
                    color_discrete_sequence=[
                        "#278fff", "#ff506b", "#ffb02e",
                        "#a36bff", "#24d6ad"
                    ]
                )

                fig.update_traces(
                    textposition="inside",
                    textinfo="percent"
                )

                dark(fig, 330)

            else:

                st.info("No suspicious traffic recorded yet.")

    # Bottom panels

    bottom1, bottom2 = st.columns([1, 1.5])

    with bottom1:

        with st.container(border=True):

            panel_title("⚙️ Model Performance")

            st.markdown("**Random Forest**")

            st.progress(float(average_f1))

            st.caption(
                f"Average class F1-score: {average_f1 * 100:.2f}%"
            )

            st.divider()

            st.markdown("**Isolation Forest**")

            st.metric(
                "Attack traffic flagged",
                "28.1%"
            )

            st.caption(
                "Reported test-set detection rate. "
                "Normal traffic flagged: 2.0%."
            )

    with bottom2:

        with st.container(border=True):

            panel_title("🔔 Recent Security Alerts")

            if s.alerts:

                recent = pd.DataFrame(s.alerts[:5])

                st.dataframe(
                    recent,
                    hide_index=True,
                    width="stretch"
                )

            else:

                st.success("No alerts generated in this session.")

    # Security status

    st.write("")

    if status is None:

        st.error("Banking service is offline. Payment operations are unavailable.")

    elif status.get("primary") == "healthy":

        st.success(
            "● PRIMARY BANKING SERVICE ONLINE — CyberPulse can communicate "
            "with the primary payment service."
        )

    else:

        st.warning(
            "Backup banking service is active. Check the primary server."
        )


# =========================================================
# PAGE 2: TRANSACTIONS
# =========================================================

elif page == "Transactions":

    st.title("💳 Transactions")

    st.caption(
        "Monitor and review financial transactions processed by CyberBank."
    )

    try:

        with sqlite3.connect("bank.db") as db:

            t = pd.read_sql_query("""
                SELECT
                    id AS 'Transaction ID',
                    sender AS Sender,
                    receiver AS Receiver,
                    amount AS Amount
                FROM payments
                ORDER BY rowid DESC
            """, db)

        # Metrics

        a, b, c, d = st.columns(4)

        a.metric("TOTAL TRANSACTIONS", len(t))

        b.metric(
            "TOTAL VALUE",
            f"${t['Amount'].sum():,.0f}" if len(t) else "$0"
        )

        c.metric(
            "AVERAGE PAYMENT",
            f"${t['Amount'].mean():,.0f}" if len(t) else "$0"
        )

        c_amount = len(t["Sender"].unique()) if len(t) else 0

        d.metric("ACTIVE SENDERS", c_amount)

        st.write("")

        # Search

        search = st.text_input(
            "🔎 Search transactions",
            placeholder="Search by ID, sender or receiver..."
        )

        filtered = t.copy()

        if search:

            filtered = filtered[
                filtered.astype(str).apply(
                    lambda col: col.str.contains(
                        search,
                        case=False,
                        na=False
                    )
                ).any(axis=1)
            ]

        with st.container(border=True):

            panel_title("Recent Transactions")

            st.dataframe(
                filtered,
                hide_index=True,
                width="stretch",
                height=350
            )

        # Transaction details

        st.write("")

        with st.container(border=True):

            panel_title("Transaction Details")

            if len(t):

                selected = st.selectbox(
                    "Select transaction",
                    t["Transaction ID"].tolist()
                )

                row = t[t["Transaction ID"] == selected].iloc[0]

                x1, x2, x3 = st.columns(3)

                x1.metric("Sender", row["Sender"])
                x2.metric("Receiver", row["Receiver"])
                x3.metric("Amount", f"${row['Amount']:,}")

            else:

                st.info("No payment records available yet.")

    except Exception as e:

        st.warning(
            "Could not access the banking database. "
            "Make sure bank.db exists and the banking service has been initialized."
        )


# =========================================================
# PAGE 3: ALERTS
# =========================================================

elif page == "Alerts":

    st.title("🚨 Security Alerts")

    st.caption(
        "Investigate detected threats and review suspicious network activity."
    )

    # Alert counters

    critical = sum(x["Severity"] == "Critical" for x in s.alerts)
    warning = sum(x["Severity"] == "Warning" for x in s.alerts)
    info = sum(x["Severity"] == "Info" for x in s.alerts)

    a, b, c, d = st.columns(4)

    a.metric("CRITICAL", critical)
    b.metric("WARNING", warning)
    c.metric("INFORMATIONAL", info)
    d.metric("TOTAL ALERTS", len(s.alerts))

    st.write("")

    # Alert filtering

    with st.container(border=True):

        panel_title("Security Event Log")

        severity = st.selectbox(
            "Filter by severity",
            ["All", "Critical", "Warning", "Info"]
        )

        if severity == "All":

            filtered_alerts = s.alerts

        else:

            filtered_alerts = [
                x for x in s.alerts
                if x["Severity"] == severity
            ]

        if filtered_alerts:

            st.dataframe(
                pd.DataFrame(filtered_alerts),
                hide_index=True,
                width="stretch"
            )

        else:

            st.info("No alerts match this filter.")

    # Investigation panel

    st.write("")

    with st.container(border=True):

        panel_title("🔍 Alert Investigation")

        if s.alerts:

            alert_options = [
                f"{x['Time']} | {x['Severity']} | {x['Type']}"
                for x in s.alerts
            ]

            chosen = st.selectbox(
                "Select an alert to investigate",
                range(len(alert_options)),
                format_func=lambda i: alert_options[i]
            )

            alert = s.alerts[chosen]

            st.markdown(f"**Threat type:** {alert['Type']}")
            st.markdown(f"**Severity:** {alert['Severity']}")
            st.markdown(f"**Affected flows:** {alert['Flows']}")
            st.markdown(
                f"**Suggested response:** {alert['Response (simulated)']}"
            )

            st.caption(
                "These responses are simulated recommendations. "
                "They do not automatically block network traffic."
            )

        else:

            st.info("Replay traffic to generate alerts for investigation.")

    # Bank service administration

    st.write("")

    with st.container(border=True):

        panel_title("🛡️ Banking Service Control")

        st.warning(
            "Administrative actions affect your simulated banking service. "
            "Use only in your test environment."
        )

        key = st.text_input(
            "Administrator key",
            type="password"
        )

        a, b = st.columns(2)

        with a:

            if st.button("Isolate Primary", width="stretch"):

                if key:

                    result = call("/admin/compromise", key)

                    if result is not None:
                        st.success("Isolation request accepted.")
                        st.rerun()

                    else:
                        st.error("Action failed. Check the key and bank service.")

                else:

                    st.error("Enter administrator key.")

        with b:

            if st.button("Approve Recovery", width="stretch"):

                if key:

                    result = call("/admin/recover", key)

                    if result is not None:
                        st.success("Recovery request accepted.")
                        st.rerun()

                    else:
                        st.error("Action failed. Check the key and bank service.")

                else:

                    st.error("Enter administrator key.")


# =========================================================
# PAGE 4: ANALYTICS
# =========================================================

elif page == "Analytics":

    st.title("📈 Security Analytics")

    st.caption(
        "Evaluate machine learning performance and examine network threats."
    )

    # Model performance

    a, b, c = st.columns(3)

    a.metric(
        "AVERAGE PRECISION",
        f"{results['Precision'].mean() * 100:.2f}%"
    )

    b.metric(
        "AVERAGE RECALL",
        f"{results['Recall'].mean() * 100:.2f}%"
    )

    c.metric(
        "AVERAGE F1-SCORE",
        f"{average_f1 * 100:.2f}%"
    )

    st.write("")

    # Performance comparison

    chart1, chart2 = st.columns([1.7, 1])

    with chart1:

        with st.container(border=True):

            panel_title("Random Forest Performance by Attack Class")

            fig = px.bar(
                results,
                x="Class",
                y=["Precision", "Recall", "F1"],
                barmode="group",
                range_y=[0.9, 1.02],
                color_discrete_sequence=[
                    "#278fff", "#25d6ad", "#a36bff"
                ]
            )

            dark(fig, 380)

    with chart2:

        with st.container(border=True):

            panel_title("Threat Distribution")

            if s.alerts:

                alert_df = pd.DataFrame(s.alerts)

                distribution = (
                    alert_df.groupby("Type")["Flows"]
                    .sum()
                    .reset_index()
                )

                fig = px.pie(
                    distribution,
                    names="Type",
                    values="Flows",
                    hole=0.65,
                    color_discrete_sequence=[
                        "#278fff", "#ff506b", "#ffb02e",
                        "#a36bff", "#25d6ad"
                    ]
                )

                dark(fig, 380)

            else:

                st.info("No traffic has been replayed yet.")

    # Model comparison

    with st.container(border=True):

        panel_title("Model Comparison")

        comparison = pd.DataFrame({
            "Model": ["Random Forest", "Isolation Forest"],
            "Purpose": [
                "Known attack classification",
                "Anomaly detection"
            ],
            "Learning approach": [
                "Supervised",
                "Unsupervised"
            ],
            "Reported metric": [
                "Average class F1-score",
                "Attack detection rate"
            ],
            "Result": [
                f"{average_f1 * 100:.2f}%",
                "28.1%"
            ]
        })

        st.dataframe(
            comparison,
            hide_index=True,
            width="stretch"
        )

        st.caption(
            "Isolation Forest also flagged 2.0% of normal traffic in the "
            "reported evaluation. These figures are based on your existing "
            "test-set results, not live performance."
        )

    # Traffic history

    with st.container(border=True):

        panel_title("Network Traffic Replay History")

        if s.traffic:

            traffic_df = pd.DataFrame(s.traffic)

            fig = px.bar(
                traffic_df,
                x="Batch",
                y=["Normal", "Suspicious"],
                barmode="group",
                color_discrete_sequence=["#278fff", "#ff506b"]
            )

            dark(fig, 330)

        else:

            st.info("Replay network flows from the Dashboard to see analytics.")


# =========================================================
# PAGE 5: SETTINGS
# =========================================================

elif page == "Settings":

    st.title("⚙️ Settings")

    st.caption(
        "Manage application preferences and banking service connection."
    )

    # Connection settings

    with st.container(border=True):

        panel_title("Bank API Configuration")

        st.write("Configure the address of your simulated banking API.")

        new_bank = st.text_input(
            "Bank API address",
            value=s.bank
        )

        if st.button("Save Bank Configuration"):

            if new_bank.startswith(("http://", "https://")):

                s.bank = new_bank.rstrip("/")
                st.success("Bank API address updated.")

            else:

                st.error("Enter a valid HTTP or HTTPS address.")

    # Data management

    with st.container(border=True):

        panel_title("Session Data Management")

        st.write(
            "Clear temporary alerts and traffic charts generated "
            "during this dashboard session."
        )

        if st.button("Clear Session Data"):

            s.alerts = []
            s.traffic = []
            s.replays = 0

            st.success("Session data cleared.")
            st.rerun()

    # Current connection status

    with st.container(border=True):

        panel_title("Bank Connection Status")

        current_status = call("/status")

        if current_status is None:

            st.error("Bank API is currently unavailable.")

        else:

            st.success("Bank API is responding.")

            st.json(current_status)


# =========================================================
# PAGE 6: ABOUT
# =========================================================

elif page == "About":

    st.title("About CyberPulse")

    st.markdown("""
    <div class="cp-hero">
        <h1>Cyber<span>Pulse</span></h1>
        <h3>Detect. Protect. Secure.</h3>
        <p>
        Building a safer financial future through intelligent
        cybersecurity and machine learning.
        </p>
    </div>
    """, unsafe_allow_html=True)

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            panel_title("🎯 Our Mission")

            st.write("""
            CyberPulse is a student-developed financial cybersecurity
            prototype designed to detect suspicious network activity
            and demonstrate protective mechanisms for simulated
            banking infrastructure.

            Its objective is to explore how machine learning can
            contribute to identifying known attacks and unusual
            network behaviour.
            """)

    with right:

        with st.container(border=True):

            panel_title("🛡️ Our Technology")

            technologies = [
                ("Random Forest", "Known attack classification"),
                ("Isolation Forest", "Unusual traffic detection"),
                ("FastAPI", "Banking API and payment operations"),
                ("SQLite", "Account and payment database"),
                ("Streamlit", "Interactive security dashboard"),
                ("Plotly", "Data visualisation")
            ]

            for name, description in technologies:

                st.markdown(f"**{name}**")
                st.caption(description)

                st.write("")

    st.write("")

    with st.container(border=True):

        panel_title("System Architecture")

        architecture = pd.DataFrame({
            "Component": [
                "Network Dataset",
                "Random Forest",
                "Isolation Forest",
                "Security Dashboard",
                "CyberBank API",
                "SQLite Database"
            ],
            "Function": [
                "CIC-IDS2017 traffic replay",
                "Supervised attack classification",
                "Unsupervised anomaly detection",
                "Threat monitoring and visualisation",
                "Simulated financial transactions",
                "Account and payment storage"
            ]
        })

        st.dataframe(
            architecture,
            hide_index=True,
            width="stretch"
        )

    st.markdown("""
    <div class="cp-footer">
        CYBERPULSE — DETECT. PROTECT. SECURE.<br>
        Student Cybersecurity Research Prototype
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# FOOTER
# =========================================================

st.markdown("""
<div class="cp-footer">
    CYBERPULSE FINANCIAL SECURITY PLATFORM
    &nbsp; • &nbsp;
    MACHINE LEARNING POWERED THREAT DETECTION
</div>
""", unsafe_allow_html=True)
