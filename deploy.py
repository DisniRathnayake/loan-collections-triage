"""Deploy an APPROVED model version to the endpoint, or delete the endpoint."""
import argparse, time
import boto3

REGION, GROUP, ENDPOINT = "ap-south-1", "loan-triage-models", "loan-triage-endpoint"
sm = boto3.client("sagemaker", region_name=REGION)

def account_id():
    return boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]

def find_package(version):
    if version:
        arn = f"arn:aws:sagemaker:{REGION}:{account_id()}:model-package/{GROUP}/{version}"
    else:
        found = sm.list_model_packages(ModelPackageGroupName=GROUP, ModelApprovalStatus="Approved",
                                       SortBy="CreationTime", SortOrder="Descending")
        if not found["ModelPackageSummaryList"]:
            raise SystemExit("No approved model version")
        arn = found["ModelPackageSummaryList"][0]["ModelPackageArn"]
    info = sm.describe_model_package(ModelPackageName=arn)
    if info["ModelApprovalStatus"] != "Approved":
        raise SystemExit(f"Refusing to deploy: status is {info['ModelApprovalStatus']}")
    return arn, info["ModelPackageVersion"]

def deploy(version):
    arn, ver = find_package(version)
    name = f"loan-triage-v{ver}-{int(time.time())}"
    sm.create_model(ModelName=name, Containers=[{"ModelPackageName": arn}],
                    ExecutionRoleArn=f"arn:aws:iam::{account_id()}:role/loan-triage-sagemaker")
    sm.create_endpoint_config(EndpointConfigName=name, ProductionVariants=[{
        "VariantName": "main", "ModelName": name,
        "InstanceType": "ml.m5.large", "InitialInstanceCount": 1}])
    exists = sm.list_endpoints(NameContains=ENDPOINT)["Endpoints"]
    action = sm.update_endpoint if exists else sm.create_endpoint
    action(EndpointName=ENDPOINT, EndpointConfigName=name)
    print(f"Deploying version {ver} ...")
    sm.get_waiter("endpoint_in_service").wait(EndpointName=ENDPOINT)
    live = sm.describe_endpoint(EndpointName=ENDPOINT)["EndpointConfigName"]
    if live != name:
        raise SystemExit(f"Deployment did not take effect; endpoint still uses {live}")
    print(f"InService with {live}")

def delete():
    sm.delete_endpoint(EndpointName=ENDPOINT)
    print("Endpoint deleted")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["deploy", "delete"])
    p.add_argument("--version", default="")
    a = p.parse_args()
    deploy(a.version) if a.action == "deploy" else delete()
