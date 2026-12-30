set -e
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
PROVIDER=arn:aws:iam::$ACCOUNT:oidc-provider/token.actions.githubusercontent.com
aws iam get-open-id-connect-provider --open-id-connect-provider-arn $PROVIDER >/dev/null 2>&1 || \
  aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com \
    --client-id-list sts.amazonaws.com >/dev/null

cat > /tmp/trust.json <<JSON
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Federated":"$PROVIDER"},
"Action":"sts:AssumeRoleWithWebIdentity","Condition":{
"StringEquals":{"token.actions.githubusercontent.com:aud":"sts.amazonaws.com"},
"StringLike":{"token.actions.githubusercontent.com:sub":[
"repo:DisniRathnayake@*/loan-collections-triage@*:ref:refs/heads/main",
"repo:DisniRathnayake/loan-collections-triage:ref:refs/heads/main"]}}}]}
JSON

SM=arn:aws:sagemaker:ap-south-1:$ACCOUNT
cat > /tmp/perms.json <<JSON
{"Version":"2012-10-17","Statement":[
{"Effect":"Allow","Action":["sagemaker:ListModelPackages","sagemaker:DescribeModelPackage","sagemaker:ListEndpoints"],"Resource":"*"},
{"Effect":"Allow","Action":["sagemaker:CreateModel","sagemaker:CreateEndpointConfig","sagemaker:CreateEndpoint",
"sagemaker:UpdateEndpoint","sagemaker:DescribeEndpoint","sagemaker:DeleteEndpoint","sagemaker:InvokeEndpoint","sagemaker:AddTags"],
"Resource":["$SM:model/loan-triage*","$SM:endpoint-config/loan-triage*","$SM:endpoint/loan-triage*","$SM:model-package/loan-triage-models/*"]},
{"Effect":"Allow","Action":"iam:PassRole","Resource":"arn:aws:iam::$ACCOUNT:role/loan-triage-sagemaker",
"Condition":{"StringEquals":{"iam:PassedToService":"sagemaker.amazonaws.com"}}}]}
JSON

aws iam create-role --role-name loan-triage-github --assume-role-policy-document file:///tmp/trust.json >/dev/null 2>&1 || \
  aws iam update-assume-role-policy --role-name loan-triage-github --policy-document file:///tmp/trust.json
aws iam put-role-policy --role-name loan-triage-github --policy-name deploy --policy-document file:///tmp/perms.json
echo "AWS_ROLE_ARN = arn:aws:iam::$ACCOUNT:role/loan-triage-github"
