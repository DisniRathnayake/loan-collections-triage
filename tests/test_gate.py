from src.gate import passes_gate

def test_good_model_passes():
    assert passes_gate({"recall": 0.80, "roc_auc": 0.82})

def test_low_recall_fails():
    assert not passes_gate({"recall": 0.50, "roc_auc": 0.82})

def test_flag_everyone_fails():
    assert not passes_gate({"recall": 1.0, "roc_auc": 0.50})

def test_missing_metric_fails():
    assert not passes_gate({"recall": 0.90})
