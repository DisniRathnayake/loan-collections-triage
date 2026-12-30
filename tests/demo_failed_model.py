"""Local demonstration: a model that never flags anyone is refused by the gate."""
import sys
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import recall_score, roc_auc_score
sys.path.insert(0, "src")
from gate import passes_gate

df = pd.read_csv("data/loans.csv")
X, y = df.drop(columns="delinquent"), df.delinquent
m = DummyClassifier(strategy="most_frequent").fit(X, y)
metrics = {"recall": recall_score(y, m.predict(X)), "roc_auc": roc_auc_score(y, m.predict_proba(X)[:, 1])}
print(metrics)
print("GATE PASSED" if passes_gate(metrics) else "GATE FAILED: model not eligible for registration")
