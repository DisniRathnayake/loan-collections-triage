import json
import pytest
from app.assist import build_case, mask, triage, validate

CASES = json.load(open("data/demo_cases.json"))

def test_pii_never_leaves():
    case = build_case(CASES["normal"], 0.9)
    for secret in ["Nimal", "Perera", "901234567V", "0771234567", "example.com", "SYN-001"]:
        assert secret not in case

@pytest.mark.parametrize("bad", ["not json", '{"summary": "x"}',
    '{"summary": "x", "next_step": "seize_assets"}', '{"summary": "call 0771234567", "next_step": "phone_follow_up"}'])
def test_bad_output_rejected(bad):
    with pytest.raises(ValueError):
        validate(bad)

class Down:
    def converse(self, **kw):
        raise TimeoutError

class Blocked:
    def converse(self, **kw):
        return {"stopReason": "guardrail_intervened"}

@pytest.mark.parametrize("client", [Down(), Blocked()])
def test_failures_go_to_manual_review(client):
    r = triage(CASES["normal"], "m", "g", score_fn=lambda a: 0.9, client=client)
    assert r["status"] == "manual_review" and r["risk_score"] == 0.9 and "summary" not in r
