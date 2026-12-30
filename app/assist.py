"""Collections triage: risk score (SageMaker) + guarded case summary (Bedrock)."""
import argparse, json, os, re
import boto3
from botocore.config import Config

REGION, ENDPOINT, GUARDRAIL = "ap-south-1", "loan-triage-endpoint", "loan-triage-guardrail"
CFG = Config(connect_timeout=5, read_timeout=20, retries={"max_attempts": 3, "mode": "standard"})
FEATURES = ["loan_amount", "monthly_income", "tenure_months", "months_on_book",
            "missed_payments_6m", "max_days_past_due", "utilisation"]
NEXT_STEPS = {"reminder_message", "phone_follow_up", "repayment_plan_review", "supervisor_review"}
PII = [(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[EMAIL]"), (r"\b(\d{9}[VvXx]|\d{12})\b", "[NIC]"),
       (r"(\+94|\b0)\s?\d{2}[\s-]?\d{3}[\s-]?\d{4}\b", "[PHONE]"), (r"\b\d{8,16}\b", "[ACCOUNT]")]
INSTRUCTIONS = ("You help a loan collections officer. Using only the case data, reply with JSON only: "
    '{"summary": "<max 60 words>", "next_step": "<one of ' + ", ".join(sorted(NEXT_STEPS)) + '>"}. '
    "Be respectful and factual.")

def mask(text, name=""):
    if name:
        for part in [name] + name.split():
            text = re.sub(re.escape(part), "[NAME]", text, flags=re.I)
    for pattern, tag in PII:
        text = re.sub(pattern, tag, text)
    return text

def build_case(account, score):
    """Allow-list: only the features, the score and a masked note leave the application."""
    case = {k: account[k] for k in FEATURES}
    case["risk_score"] = round(score, 3)
    case["officer_note"] = mask(account.get("officer_note", ""), account.get("name", ""))
    return json.dumps(case)

def validate(text):
    text = re.sub(r"^```(json)?|```$", "", text.strip()).strip()
    data = json.loads(text)
    if not isinstance(data, dict) or set(data) != {"summary", "next_step"}:
        raise ValueError("unexpected fields")
    summary = data["summary"]
    if not isinstance(summary, str) or not 0 < len(summary.split()) <= 80:
        raise ValueError("bad summary length")
    if data["next_step"] not in NEXT_STEPS:
        raise ValueError("next_step not allowed")
    if mask(summary) != summary:
        raise ValueError("PII in output")
    return data

def get_score(account):
    rt = boto3.client("sagemaker-runtime", region_name=REGION, config=CFG)
    row = ",".join(str(account[k]) for k in FEATURES)
    r = rt.invoke_endpoint(EndpointName=ENDPOINT, ContentType="text/csv", Accept="text/csv",
                           Body=row + "\n" + row)
    return float(re.split(r"[,\s\[\]]+", r["Body"].read().decode().strip(" []\n"))[0])

def summarise(case, model_id, guardrail_id, client=None):
    client = client or boto3.client("bedrock-runtime", region_name=REGION, config=CFG)
    r = client.converse(modelId=model_id,
        messages=[{"role": "user", "content": [{"text": INSTRUCTIONS},
                   {"guardContent": {"text": {"text": case}}}]}],
        inferenceConfig={"maxTokens": 300, "temperature": 0},
        guardrailConfig={"guardrailIdentifier": guardrail_id, "guardrailVersion": "DRAFT"})
    if r["stopReason"] == "guardrail_intervened":
        raise PermissionError("blocked by guardrail")
    text = "".join(b.get("text", "") for b in r["output"]["message"]["content"])
    return validate(text)

def triage(account, model_id, guardrail_id, score_fn=get_score, client=None):
    result = {"account_id": account["account_id"], "status": "manual_review"}
    try:
        score = score_fn(account)
        result["risk_score"] = round(score, 3)
    except Exception as e:
        result["reason"] = f"scoring unavailable ({type(e).__name__})"
        return result
    try:
        case = build_case(account, score)
        print("Sent to foundation model:", case)
        result.update(summarise(case, model_id, guardrail_id, client))
        result["status"] = "ready_for_officer_review"
    except PermissionError:
        result["reason"] = "blocked by guardrail"
    except ValueError:
        result["reason"] = "model output failed validation"
    except Exception as e:
        result["reason"] = f"foundation model unavailable ({type(e).__name__})"
    return result

def guardrail_id():
    bedrock = boto3.client("bedrock", region_name=REGION)
    for g in bedrock.list_guardrails()["guardrails"]:
        if g["name"] == GUARDRAIL:
            return g["id"]
    raise SystemExit("Run: python3 app/create_guardrail.py")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("case", choices=["normal", "unsafe"])
    p.add_argument("--model-id", default=os.environ.get("MODEL_ID"))
    a = p.parse_args()
    if not a.model_id:
        raise SystemExit("Set MODEL_ID (see app/find_models.py)")
    with open("data/demo_cases.json") as fh:
        account = json.load(fh)[a.case]
    print(json.dumps(triage(account, a.model_id, guardrail_id()), indent=2))
