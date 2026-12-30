"""Generate fully synthetic loan accounts (no real customer data)."""
from pathlib import Path
import numpy as np
import pandas as pd

def generate(n=5000, seed=42):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "loan_amount": rng.lognormal(12.5, 0.6, n).round(0),
        "monthly_income": rng.lognormal(11.5, 0.5, n).round(0),
        "tenure_months": rng.integers(6, 61, n),
        "months_on_book": rng.integers(1, 48, n),
        "missed_payments_6m": rng.poisson(0.7, n).clip(0, 6),
        "max_days_past_due": rng.gamma(1.2, 12, n).round(0),
        "utilisation": rng.beta(2, 3, n).round(3),
    })
    burden = df.loan_amount / df.tenure_months / df.monthly_income
    logit = (-7.0 + 2.0 * df.missed_payments_6m + 0.09 * df.max_days_past_due
             + 3.5 * df.utilisation + 2.5 * burden)
    df["delinquent"] = rng.binomial(1, 1 / (1 + np.exp(-logit)))
    return df

if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    df = generate()
    df.to_csv("data/loans.csv", index=False)
    print(df.shape, "delinquency rate:", round(df.delinquent.mean(), 3))
