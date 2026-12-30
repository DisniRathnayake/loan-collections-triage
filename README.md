# Loan collections triage assistant
Synthetic data only. See [architecture](docs/architecture.md), [technical note](docs/technical_note.md), [rollback](docs/rollback.md).

## Run (AWS CloudShell, ap-south-1)
    pip install -r requirements.txt
    python3 src/generate_data.py && python3 -m pytest
    python3 tests/demo_failed_model.py      # gate refuses a bad model
    python3 pipeline.py && bash status.sh   # needs bucket and role below
    # approve the version in Model Registry, then run the "Deploy model" workflow
    python3 app/create_guardrail.py
    python3 app/find_models.py
    MODEL_ID=<id> python3 app/assist.py normal
    MODEL_ID=<id> python3 app/assist.py unsafe
    MODEL_ID=invalid.model python3 app/assist.py normal   # dependency failure

Prerequisites: bucket loan-triage-<account-id> with data/loans.csv; role loan-triage-sagemaker;
`bash setup_github_role.sh` and repository variable AWS_ROLE_ARN.
Clean up: run the workflow with action=delete.

## Reused code and own contribution
TO COMPLETE: list what came from the workshop repositories, what you changed, and any AI assistance used.

## Evidence
TO COMPLETE: add screenshots in docs/evidence/ and link them here.
