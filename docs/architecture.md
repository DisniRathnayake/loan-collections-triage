# Architecture
```mermaid
flowchart LR
  D[Synthetic data in S3] --> T[Train: processing job] --> E[Evaluate] --> G{Gate}
  G -- fail --> F[Stop]
  G -- pass --> R[Model Registry] --> A[Manual approval]
  A --> C[GitHub Actions via OIDC] --> EP[SageMaker endpoint]
  O[Officer app] -- IAM signed --> EP
  O --> M[PII allow-list and masking] --> GR[Bedrock Guardrail] --> FM[Bedrock model]
  FM --> V{Output validation}
  V -- ok --> H[Officer review]
  V -- blocked, invalid or unavailable --> MR[Manual review]
```
