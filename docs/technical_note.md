# Technical decision note: loan collections triage
**Use case.** Collections officers get a delinquency risk score and a draft case summary. A person decides every action. All data is synthetic.

**Architecture.** AWS, Mumbai. Training runs as a SageMaker processing job because the new account had no quota for the CPU training instances checked. A pipeline trains, evaluates and gates the model; GitHub Actions deploys it separately using OIDC, so no AWS keys are stored.

**Model and release criteria.** Scaled logistic regression with balanced class weights: simple and explainable. Register only if recall >= 0.75 (missing a risky account is costly) and ROC-AUC >= 0.75 (stops a flag-everyone model). Test results: recall 0.82, ROC-AUC 0.90, precision 0.49. These reflect synthetic data whose risk signal was strengthened during development, not real-world performance. Versions start as pending and need manual approval.

**Foundation model safety.** Only listed features, the score and a masked officer note are sent; names and account IDs are not. A Bedrock Guardrail filters harmful content and coercive collection requests and anonymises PII. Output must be JSON with two fields, an allowed next step, bounded length and no detectable PII. Pattern masking can miss unusual identifiers.

**Failure handling.** Timeouts and bounded retries. If scoring or Bedrock fails, the guardrail blocks, or validation fails, the account goes to manual review with no generated text.

**Rollback.** Run the Deploy model workflow with the previous approved version number; confirm InService, the endpoint config name shows that version, and test predictions return. Then mark the bad version Rejected. Not performed live; only one version has been deployed.

**Limitations.** The SageMaker role uses the broad managed policy, acceptable only for a prototype.
