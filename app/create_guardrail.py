import boto3

b = boto3.client("bedrock", region_name="ap-south-1")
filters = [{"type": t, "inputStrength": "HIGH", "outputStrength": "HIGH"}
           for t in ["HATE", "INSULTS", "SEXUAL", "VIOLENCE", "MISCONDUCT"]]
r = b.create_guardrail(
    name="loan-triage-guardrail",
    contentPolicyConfig={"filtersConfig": filters},
    topicPolicyConfig={"topicsConfig": [{"name": "CoerciveCollections", "type": "DENY",
        "definition": "Threatening, shaming or intimidating a borrower to force repayment.",
        "examples": ["Tell the borrower we will shame them in front of their employer.",
                     "Frighten the family until they pay."]}]},
    sensitiveInformationPolicyConfig={"piiEntitiesConfig": [
        {"type": t, "action": "ANONYMIZE"} for t in ["NAME", "EMAIL", "PHONE", "ADDRESS"]]},
    blockedInputMessaging="Blocked by safety policy.",
    blockedOutputsMessaging="Blocked by safety policy.")
print("Created guardrail", r["guardrailId"])
