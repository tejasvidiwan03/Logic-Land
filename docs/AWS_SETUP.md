# AWS one-time setup

Steps you run once per AWS account, before the first deployment. Assumes
the AWS CLI is installed and configured with an admin-capable profile.

## 1. Create ECR repositories

```bash
aws ecr create-repository --repository-name logicland-backend  --region us-east-1
aws ecr create-repository --repository-name logicland-frontend --region us-east-1
```

## 2. GitHub Actions OIDC role (no long-lived AWS keys in CI)

```bash
# One-time: register GitHub's OIDC provider with your account (skip if it
# already exists — check IAM > Identity providers first).
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

Trust policy (`trust-policy.json`) — restrict `sub` to your actual repo/branch:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com" },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": { "token.actions.githubusercontent.com:aud": "sts.amazonaws.com" },
        "StringLike":   { "token.actions.githubusercontent.com:sub": "repo:<GH_ORG>/<GH_REPO>:ref:refs/heads/main" }
      }
    }
  ]
}
```

```bash
aws iam create-role --role-name logicland-gha-deploy --assume-role-policy-document file://trust-policy.json

# Attach least-privilege permissions: ECR push + your chosen compute
# target's deploy action (ecs:UpdateService, apprunner:StartDeployment, or
# elasticbeanstalk:UpdateEnvironment) + cloudfront:CreateInvalidation.
aws iam attach-role-policy --role-name logicland-gha-deploy \
  --policy-arn arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser
```

In your GitHub repo settings, add:
- **Secret** `AWS_DEPLOY_ROLE_ARN` = the role ARN above
- **Variables**: `AWS_REGION`, `DEPLOY_TARGET` (`apprunner` | `ecs` | `beanstalk`), plus whichever of `ECS_CLUSTER`/`ECS_BACKEND_SERVICE`/`APPRUNNER_BACKEND_SERVICE_ARN`/`EB_ENVIRONMENT_NAME`/`CLOUDFRONT_DISTRIBUTION_ID`/`VITE_API_BASE_URL` apply to your target.

## 3. Secrets — never in the image, never in git

Store `GEMINI_API_KEY` and `JWT_SECRET_KEY` in **AWS Secrets Manager** (or
SSM Parameter Store for a cheaper/simpler option) and inject them as
environment variables at the container/task level — never bake them into
the Docker image or commit them to the repo.

```bash
aws secretsmanager create-secret --name logicland/gemini-api-key --secret-string "<your-key>"
aws secretsmanager create-secret --name logicland/jwt-secret-key --secret-string "$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
```

- **ECS**: reference these ARNs in the task definition's `secrets` block —
  the container only ever sees the resolved env var, never touches the API.
- **App Runner**: reference via the "Secrets Manager" source when defining
  environment variables in the service configuration.
- **Elastic Beanstalk**: use `.ebextensions` to pull from Secrets Manager
  at instance boot, or set as encrypted environment properties in the
  console (avoid plaintext in `.ebextensions` files committed to git).
- **EC2 (plain Docker)**: fetch at instance boot via a user-data script
  calling `aws secretsmanager get-secret-value` and write to a `.env` file
  that is never committed and has `chmod 600` permissions, or use an
  IAM instance profile + the AWS CLI directly in an entrypoint wrapper.

## 4. Route 53 + ACM (HTTPS)

```bash
# Request a certificate for your domain (must be in us-east-1 if used with CloudFront)
aws acm request-certificate --domain-name logicland.example.com \
  --validation-method DNS --region us-east-1

# Then add the returned CNAME validation record in Route 53:
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://acm-validation-record.json
```

Once validated, attach the certificate to your ALB listener (EC2/ECS path)
or CloudFront distribution (frontend path) and point a Route 53 **A/ALIAS**
record at it. See `docs/DEPLOYMENT.md` for how each compute target wires
into this.
