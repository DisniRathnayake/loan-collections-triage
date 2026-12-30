"""Print the text models that actually answer on-demand in this Region."""
import boto3

b = boto3.client("bedrock", region_name="ap-south-1")
rt = boto3.client("bedrock-runtime", region_name="ap-south-1")
for m in b.list_foundation_models(byOutputModality="TEXT", byInferenceType="ON_DEMAND")["modelSummaries"]:
    try:
        rt.converse(modelId=m["modelId"], messages=[{"role": "user", "content": [{"text": "Say OK"}]}],
                    inferenceConfig={"maxTokens": 5})
        print("WORKS:", m["modelId"])
    except Exception:
        pass
