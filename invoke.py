"""Authenticated inference with two fabricated accounts (low risk, high risk)."""
import boto3

REGION, ENDPOINT = "ap-south-1", "loan-triage-endpoint"
# loan_amount, monthly_income, tenure_months, months_on_book, missed_payments_6m, max_dpd, utilisation
ROWS = "150000,180000,36,24,0,0,0.15\n600000,70000,24,10,4,60,0.92"

sm = boto3.client("sagemaker", region_name=REGION)
print("Live config:", sm.describe_endpoint(EndpointName=ENDPOINT)["EndpointConfigName"])
runtime = boto3.client("sagemaker-runtime", region_name=REGION)
r = runtime.invoke_endpoint(EndpointName=ENDPOINT, ContentType="text/csv", Accept="text/csv", Body=ROWS)
print("Delinquency probabilities:", r["Body"].read().decode().strip())
