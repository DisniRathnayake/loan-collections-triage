"""SageMaker processing step: score the held-out split and write evaluation.json."""
import json, os, sys, tarfile
import joblib
import pandas as pd
from sklearn.metrics import recall_score, roc_auc_score

base = os.environ.get("BASE", "/opt/ml/processing")
sys.path.insert(0, f"{base}/lib")
from sm_train import split

with tarfile.open(f"{base}/model/model.tar.gz") as t:
    t.extractall(f"{base}/model")
model = joblib.load(f"{base}/model/model.joblib")
_, Xte, _, yte = split(pd.read_csv(f"{base}/data/loans.csv"))
metrics = {"recall": float(recall_score(yte, model.predict(Xte.values))),
           "roc_auc": float(roc_auc_score(yte, model.predict_proba(Xte.values)[:, 1]))}
os.makedirs(f"{base}/evaluation", exist_ok=True)
with open(f"{base}/evaluation/evaluation.json", "w") as f:
    json.dump(metrics, f)
print(metrics)
