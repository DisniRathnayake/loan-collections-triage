"""SageMaker training script; also provides the inference functions for the endpoint."""
import argparse, os, tarfile
import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def split(df):
    X, y = df.drop(columns="delinquent"), df.delinquent
    return train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)

def model_fn(model_dir):
    return joblib.load(os.path.join(model_dir, "model.joblib"))

def predict_fn(data, model):
    return model.predict_proba(data)[:, 1]

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--train", default=os.environ.get("SM_CHANNEL_TRAIN"))
    p.add_argument("--model-dir", default=os.environ.get("SM_MODEL_DIR"))
    p.add_argument("--tar", action="store_true")
    args, _ = p.parse_known_args()
    Xtr, _, ytr, _ = split(pd.read_csv(os.path.join(args.train, "loans.csv")))
    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))
    model.fit(Xtr.values, ytr)
    joblib.dump(model, os.path.join(args.model_dir, "model.joblib"))
    if args.tar:
        path = os.path.join(args.model_dir, "model.joblib")
        with tarfile.open(os.path.join(args.model_dir, "model.tar.gz"), "w:gz") as archive:
            archive.add(path, arcname="model.joblib")
        os.remove(path)
