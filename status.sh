ARN=$(aws sagemaker list-pipeline-executions --pipeline-name loan-triage --region ap-south-1 --query 'PipelineExecutionSummaries[0].PipelineExecutionArn' --output text)
aws sagemaker list-pipeline-execution-steps --pipeline-execution-arn $ARN --region ap-south-1 --query 'PipelineExecutionSteps[].[StepName,StepStatus,FailureReason]' --output table
