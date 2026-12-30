"""Release criteria: a model is registered only if every threshold is met."""
THRESHOLDS = {"recall": 0.75, "roc_auc": 0.75}

def passes_gate(metrics):
    return all(metrics.get(k, 0.0) >= v for k, v in THRESHOLDS.items())
