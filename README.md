# CyberBank / CyberPulse

Streamlit sign-in demo and financial security dashboard.

## Run locally

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Use the demo sign-in `alice` / `alice123`. The sign-in is a classroom demo,
not production authentication.

## Deploy on Streamlit Community Cloud

Connect this project’s GitHub repository, choose the branch containing the
latest code, and set **Main file path** to `app.py`. Streamlit installs the
packages listed in `requirements.txt`. Keep `random_forest.joblib`,
`isolation_forest.joblib`, and `replay.csv` in the repository root because the
dashboard loads them when it starts. After a push, check the app’s deployment
logs if Streamlit reports a dependency or model loading error.

The dashboard’s optional bank API status panel expects an API at
`http://127.0.0.1:8010`; on Streamlit Cloud that local service is not present,
so the panel reports the bank service offline. The dashboard and its recorded
traffic replay can still run without that API.
