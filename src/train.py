"""Train and evaluate the baseline locally. Exits non-zero if the gate fails."""
import json, sys
import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from gate import passes_gate

df = pd.read_csv("data/loans.csv")
X, y = df.drop(columns="delinquent"), df.delinquent
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))
model.fit(Xtr, ytr)
pred, prob = model.predict(Xte), model.predict_proba(Xte)[:, 1]
metrics = {"recall": recall_score(yte, pred), "precision": precision_score(yte, pred),
           "roc_auc": roc_auc_score(yte, prob)}
print(json.dumps({k: round(v, 3) for k, v in metrics.items()}))
if not passes_gate(metrics):
    sys.exit("GATE FAILED: model not eligible for registration")
joblib.dump(model, "model.joblib")
print("GATE PASSED")
