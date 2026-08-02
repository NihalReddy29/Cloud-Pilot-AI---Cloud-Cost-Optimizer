# AWS Layer — CloudPilot AI

## Responsibilities

| Module | AWS API | Purpose |
|--------|---------|---------|
| `cloud/ec2.py` | EC2 | Instance inventory |
| `cloud/rds.py` | RDS | DB instance inventory |
| `cloud/s3.py` | S3 | Bucket inventory |
| `cloud/cloudwatch.py` | CloudWatch | CPU / utilization metrics |
| `cloud/cost_explorer.py` | Cost Explorer | Daily / service costs |
| `cloud/iam.py` | IAM + STS | Caller identity, roles/users |
| `cloud/collectors.py` | — | Inventory sync + metrics persistence |

## Credential security

Resolution order:

1. Secrets Manager (`AWS_SECRETS_MANAGER_SECRET_ID`) — preferred for servers
2. Env vars (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_SESSION_TOKEN`)
3. Named profile (`AWS_PROFILE`)
4. Default provider chain (IAM instance/task role, shared config, SSO)

Never commit keys. `.env` is gitignored. Prefer IAM roles in production.

## Metrics collection flow

```text
Celery collect_cloud_metrics
  → MetricsCollectionService
      ├── AWS_ENABLED=false → stub metrics (local/dev)
      └── AWS_ENABLED=true
            → AWSMetricsCollector
                 1. sync EC2/RDS/S3 → cloud_resources
                 2. Cost Explorer daily_cost → cloud_metrics
                 3. CloudWatch CPU for EC2/RDS → cloud_metrics
```

## Config

```env
AWS_ENABLED=false
AWS_REGION=us-east-1
# AWS_ACCESS_KEY_ID=
# AWS_SECRET_ACCESS_KEY=
# AWS_SESSION_TOKEN=
# AWS_PROFILE=
# AWS_SECRETS_MANAGER_SECRET_ID=
# AWS_ENDPOINT_URL=   # LocalStack optional
AWS_SYNC_INVENTORY_ON_COLLECT=true
AWS_CLOUDWATCH_LOOKBACK_HOURS=6
```

## Health

`GET /api/v1/health/aws` — STS caller identity when enabled.
