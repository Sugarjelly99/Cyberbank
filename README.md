# Cyberbank

**Detect attacks, respond, and keep banking services running.**

Cyberbank is a student prototype built around a simulated bank. All users and money are fictitious.

## Research question
Can a small system combine attack detection with targeted response, so that one compromised service does not stop the whole bank?

## What it does
| Feature | How it works | Status |
|---|---|---|
| Brute force blocking | 5 failed logins in 60 s locks that IP and username pair | Runs live on the local bank |
| Known attack classification | Random Forest | Runs on replayed dataset flows |
| Unusual traffic warning | Isolation Forest | Runs on replayed flows, limited recall |
| Payments failover | Backup service takes over if the primary is isolated or unreachable | Runs live locally |
| Recovery | An administrator approves the return to the primary | Runs live locally |
| Dashboard | Streamlit: alerts, transactions, analytics | Runs locally |

The models are **not** connected to live bank traffic, and their suggested responses in the dashboard are simulated.

## Architecture
```mermaid
flowchart LR
  U[User or test script] --> B[CyberBank API]
  B --> P1[Payments primary :8001]
  B -. failover .-> P2[Payments backup :8002]
  P1 --> DB[(SQLite)]
  P2 --> DB
  D[CIC-IDS2017 replay] --> M[Random Forest + Isolation Forest] --> UI[CyberPulse dashboard]
  UI -- isolate / recover --> B
```

## Data and method
- **Dataset:** CIC-IDS2017 (`MachineLearningCSV`), Monday, Tuesday, Wednesday and Friday afternoon DDoS files.
- **Preparation:** 30% random sample of each file; removed infinite and missing values; dropped `Destination Port` to reduce shortcut learning; removed classes with fewer than 10 rows.
- **Split:** 70% training, 30% testing, stratified.
- **Random Forest:** 50 trees.
- **Isolation Forest:** trained on normal training rows only, contamination 0.02.

## Results (test set)
| Class | Precision | Recall | F1 | Rows |
|---|---|---|---|---|
| Benign | 0.999 | 1.000 | 0.999 | 134,885 |
| DDoS | 1.000 | 0.999 | 0.999 | 11,538 |
| DoS GoldenEye | 0.998 | 0.993 | 0.996 | 914 |
| DoS Hulk | 0.998 | 0.998 | 0.998 | 20,731 |
| DoS Slowhttptest | 0.960 | 0.986 | 0.973 | 493 |
| DoS slowloris | 0.992 | 0.988 | 0.990 | 501 |
| FTP-Patator | 0.999 | 0.997 | 0.998 | 711 |
| SSH-Patator | 0.998 | 0.993 | 0.995 | 537 |

Isolation Forest flagged **28.1%** of attack rows and **2.0%** of benign rows.

**Interpretation:** the Random Forest scores are high partly because training and test rows come from the same capture sessions. They do not show performance on a real network. The Isolation Forest misses most attacks, so it only raises a warning for an administrator.

## Run it
```
python -m pip install -r requirements.txt
```
Download the dataset from the [University of New Brunswick](https://www.unb.ca/cic/datasets/ids-2017.html), put the four CSV files in `data/`, then run `python train.py`.

Start each of these in its own terminal:
```
python -m uvicorn payments:app --port 8001
python -m uvicorn payments:app --port 8002
python -m uvicorn bank:app --port 8010
python -m streamlit run dashboard.py
```
The API test page is at `http://127.0.0.1:8010/docs`. Run `python trafficbank.py attack` to test brute force blocking (only against your own local bank).

## Development notes
1. Built the bank API and request logging.
2. Added normal and attack traffic scripts, then login lockout.
3. Trained and evaluated both models.
4. Added a backup payments service, unique payment IDs to prevent double charging, and admin recovery.
5. Built the dashboard.

Problems solved along the way: a missing module caused by file location, a port already in use (moved the bank to 8010), and an unreachable primary that correctly triggered failover.

## Limitations and future work
- Demo passwords and keys are written in the code. Not for public deployment.
- Both payment services share one database, so failover does not protect against corrupted data.
- Lockout and sessions are held in memory, and an attacker sharing a user's IP could lock that user out.
- Time to detect, time to fail over and request success during attacks have not yet been measured.
- Future: live feature extraction, testing on unseen attack types, a separate backup database.

## Use of AI
An AI assistant (Claude) helped with planning, code and documentation.

## References
- Sharafaldin, Lashkari and Ghorbani (2018). *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.* ICISSP.
- Breiman (2001). *Random Forests.* Machine Learning 45.
- Liu, Ting and Zhou (2008). *Isolation Forest.* IEEE ICDM.
- Engelen, Rimmer and Joosen (2021). *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study.* IEEE SPW. Reports flaws in this dataset.
