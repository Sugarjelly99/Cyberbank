import glob
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

files = glob.glob("data/*.csv")
if not files:
    raise SystemExit("No CSV files found. Put them in the data folder.")

frames = []
for path in files:
    print("Loading", path)
    df = pd.read_csv(path, encoding="latin-1", low_memory=False)
    df.columns = df.columns.str.strip()
    frames.append(df.sample(frac=0.3, random_state=42))   # 30% to save memory

data = pd.concat(frames, ignore_index=True)
data = data.drop(columns=["Destination Port"], errors="ignore")
data = data.replace([np.inf, -np.inf], np.nan).dropna()
data = data[data.groupby("Label")["Label"].transform("size") >= 10]   # skip very rare attacks
print(data["Label"].value_counts())

X = data.drop(columns=["Label"])
y = data["Label"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=42)

print("Training Random Forest...")
forest = RandomForestClassifier(n_estimators=50, n_jobs=-1, random_state=42)
forest.fit(X_train, y_train)
print(classification_report(y_test, forest.predict(X_test), digits=3))

print("Training Isolation Forest on normal traffic...")
iso = IsolationForest(contamination=0.02, n_jobs=-1, random_state=42)
iso.fit(X_train[y_train == "BENIGN"])
flagged = iso.predict(X_test) == -1
print("Normal traffic wrongly flagged:", round(flagged[y_test == "BENIGN"].mean(), 3))
print("Attack traffic flagged:", round(flagged[y_test != "BENIGN"].mean(), 3))

joblib.dump(forest, "random_forest.joblib")
joblib.dump(iso, "isolation_forest.joblib")
X_test.assign(Label=y_test).sample(min(2000, len(X_test)), random_state=1).to_csv("replay.csv", index=False)
print("Done. Saved both models and replay.csv")