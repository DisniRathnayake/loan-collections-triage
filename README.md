# Loan collections triage assistant
A prototype that scores loan delinquency risk with a custom model (Amazon SageMaker) and drafts a guarded case summary for a collections officer (Amazon Bedrock). Synthetic data only.

See [architecture](docs/architecture.md), [technical note](docs/technical_note.md), [rollback](docs/rollback.md).

## Run (AWS CloudShell, ap-south-1)
    pip install -r requirements.txt
    python3 src/generate_data.py && python3 -m pytest
    python3 tests/demo_failed_model.py      # gate refuses a bad model
    python3 pipeline.py && bash status.sh   # needs bucket and role below
    # approve the version in Model Registry, then run the "Deploy model" workflow
    python3 app/create_guardrail.py
    python3 app/find_models.py
    MODEL_ID=google.gemma-3-12b-it python3 app/assist.py normal
    MODEL_ID=google.gemma-3-12b-it python3 app/assist.py unsafe
    MODEL_ID=invalid.model python3 app/assist.py normal   # dependency failure

## One-time setup
    BUCKET=loan-triage-$(aws sts get-caller-identity --query Account --output text)
    aws s3 mb s3://$BUCKET --region ap-south-1
    python3 src/generate_data.py
    aws s3 cp data/loans.csv s3://$BUCKET/data/loans.csv

    cat > trust.json <<'EOF'
    {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"sagemaker.amazonaws.com"},"Action":"sts:AssumeRole"}]}
    EOF
    aws iam create-role --role-name loan-triage-sagemaker --assume-role-policy-document file://trust.json
    aws iam attach-role-policy --role-name loan-triage-sagemaker --policy-arn arn:aws:iam::aws:policy/AmazonSageMakerFullAccess
    aws iam put-role-policy --role-name loan-triage-sagemaker --policy-name bucket-access --policy-document "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\",\"s3:PutObject\",\"s3:ListBucket\"],\"Resource\":[\"arn:aws:s3:::$BUCKET\",\"arn:aws:s3:::$BUCKET/*\"]}]}"

Prerequisites: S3 bucket `loan-triage-ACCOUNT_ID` containing `data/loans.csv`; IAM role `loan-triage-sagemaker` with SageMaker and bucket access; `bash setup_github_role.sh` and repository variable `AWS_ROLE_ARN`.

Clean up: run the "Deploy model" workflow with action=delete.

## Reused code and own contribution
The design follows the pattern from the Applied AI workshop (SageMaker pipeline, approval, CI/CD deployment, Bedrock with guardrails). No workshop code was copied into this repository.

The code and documentation were drafted with AI assistance (Claude). I set up the AWS and GitHub environment, ran the pipeline, approved and deployed the model, and carried out the tests shown in the evidence.

## Evidence
- [Pipeline succeeded](docs/evidence/pipeline-succeeded.png)
- [Failed model refused by the gate](docs/evidence/gate-failed.png)
- [Model approved](docs/evidence/model-approved.png)
- [Deployment and authenticated inference](docs/evidence/deploy-and-invoke.png)
- [Unauthenticated call rejected](docs/evidence/unauthenticated-403.png)
- [Bedrock normal, blocked and failure cases](docs/evidence/bedrock-three-cases.png)
- [Output guardrail](docs/evidence/guardrail-output.png)
- [Endpoint deleted](docs/evidence/endpoint-deleted.jpeg)
