"""Create and start the pipeline: Train -> Evaluate -> Gate -> Register (or Fail)."""
import hashlib, json, sys, tarfile
import boto3
sys.path.insert(0, "src")
from gate import THRESHOLDS

REGION = "ap-south-1"
NAME = "loan-triage"
GROUP = "loan-triage-models"
IMAGE = f"720646828776.dkr.ecr.{REGION}.amazonaws.com/sagemaker-scikit-learn:1.2-1-cpu-py3"

def definition(bucket, role, code_id="local"):
    s3 = f"s3://{bucket}"
    data = f"{s3}/data/loans.csv"
    source = f"{s3}/code/{code_id}/sourcedir.tar.gz"
    model = {"Std:Join": {"On": "/", "Values": [
        {"Get": "Steps.Train.ProcessingOutputConfig.Outputs['model'].S3Output.S3Uri"}, "model.tar.gz"]}}

    def inp(name, uri, folder):
        return {"InputName": name, "S3Input": {"S3Uri": uri, "LocalPath": f"/opt/ml/processing/{folder}",
                "S3DataType": "S3Prefix", "S3InputMode": "File"}}

    out_uri = {"Std:Join": {"On": "/", "Values": [f"{s3}/models", {"Get": "Execution.PipelineExecutionId"}]}}
    train = {"Name": "Train", "Type": "Processing", "Arguments": {
        "RoleArn": role,
        "AppSpecification": {"ImageUri": IMAGE,
            "ContainerEntrypoint": ["python3", "/opt/ml/processing/code/sm_train.py"],
            "ContainerArguments": ["--train", "/opt/ml/processing/data",
                                   "--model-dir", "/opt/ml/processing/model", "--tar"]},
        "ProcessingResources": {"ClusterConfig": {"InstanceType": "ml.t3.medium",
            "InstanceCount": 1, "VolumeSizeInGB": 5}},
        "ProcessingInputs": [inp("data", data, "data"),
            inp("code", f"{s3}/code/sm_train.py", "code")],
        "ProcessingOutputConfig": {"Outputs": [{"OutputName": "model", "S3Output": {
            "S3Uri": out_uri, "LocalPath": "/opt/ml/processing/model",
            "S3UploadMode": "EndOfJob"}}]},
        "StoppingCondition": {"MaxRuntimeInSeconds": 900}}}

    evaluate = {"Name": "Evaluate", "Type": "Processing", "Arguments": {
        "RoleArn": role,
        "AppSpecification": {"ImageUri": IMAGE,
            "ContainerEntrypoint": ["python3", "/opt/ml/processing/code/evaluate.py"]},
        "ProcessingResources": {"ClusterConfig": {"InstanceType": "ml.t3.medium",
            "InstanceCount": 1, "VolumeSizeInGB": 5}},
        "ProcessingInputs": [inp("model", model, "model"), inp("data", data, "data"),
            inp("code", f"{s3}/code/evaluate.py", "code"),
            inp("lib", f"{s3}/code/sm_train.py", "lib")],
        "ProcessingOutputConfig": {"Outputs": [{"OutputName": "evaluation", "S3Output": {
            "S3Uri": f"{s3}/evaluation", "LocalPath": "/opt/ml/processing/evaluation",
            "S3UploadMode": "EndOfJob"}}]}},
        "PropertyFiles": [{"PropertyFileName": "Report", "OutputName": "evaluation",
                           "FilePath": "evaluation.json"}]}

    register = {"Name": "Register", "Type": "RegisterModel", "Arguments": {
        "ModelPackageGroupName": GROUP,
        "ModelApprovalStatus": "PendingManualApproval",
        "InferenceSpecification": {
            "Containers": [{"Image": IMAGE, "ModelDataUrl": model, "Environment": {
                "SAGEMAKER_PROGRAM": "sm_train.py", "SAGEMAKER_SUBMIT_DIRECTORY": source}}],
            "SupportedContentTypes": ["text/csv"], "SupportedResponseMIMETypes": ["text/csv"],
            "SupportedRealtimeInferenceInstanceTypes": ["ml.t2.medium", "ml.m5.large"]}}}

    fail = {"Name": "GateFailed", "Type": "Fail",
            "Arguments": {"ErrorMessage": "Model is below the release thresholds"}}

    gate = {"Name": "Gate", "Type": "Condition", "Arguments": {
        "Conditions": [{"Type": "GreaterThanOrEqualTo", "RightValue": v, "LeftValue": {"Std:JsonGet": {
            "PropertyFile": {"Get": "Steps.Evaluate.PropertyFiles.Report"}, "Path": k}}}
            for k, v in THRESHOLDS.items()],
        "IfSteps": [register], "ElseSteps": [fail]}}

    return json.dumps({"Version": "2020-12-01", "Steps": [train, evaluate, gate]})

def main():
    session = boto3.Session(region_name=REGION)
    account = session.client("sts").get_caller_identity()["Account"]
    bucket = f"loan-triage-{account}"
    role = f"arn:aws:iam::{account}:role/loan-triage-sagemaker"
    s3, sm = session.client("s3"), session.client("sagemaker")

    with tarfile.open("/tmp/sourcedir.tar.gz", "w:gz") as t:
        t.add("src/sm_train.py", arcname="sm_train.py")
    with open("src/sm_train.py", "rb") as fh:
        code_id = hashlib.sha256(fh.read()).hexdigest()[:12]
    s3.upload_file("/tmp/sourcedir.tar.gz", bucket, f"code/{code_id}/sourcedir.tar.gz")
    for f in ("evaluate.py", "sm_train.py"):
        s3.upload_file(f"src/{f}", bucket, f"code/{f}")

    try:
        sm.create_model_package_group(ModelPackageGroupName=GROUP)
    except sm.exceptions.ClientError as e:
        if "already exists" not in str(e):
            raise
    args = {"PipelineName": NAME, "PipelineDefinition": definition(bucket, role, code_id), "RoleArn": role}
    try:
        sm.create_pipeline(**args)
    except sm.exceptions.ClientError as e:
        if "already" not in str(e):
            raise
        sm.update_pipeline(**args)
    print(sm.start_pipeline_execution(PipelineName=NAME)["PipelineExecutionArn"])

if __name__ == "__main__":
    main()
