"""
Cloud integrations package — AWS / Boto3.

All provider SDKs stay inside this module. Business orchestration lives in
``app.services``.
"""

from app.cloud.clients import (
    clear_client_cache,
    get_aws_client,
    get_cloudwatch_client,
    get_cost_explorer_client,
    get_ec2_client,
    get_iam_client,
    get_rds_client,
    get_s3_client,
    get_sts_client,
)
from app.cloud.cloudwatch import CloudWatchService
from app.cloud.collectors import AWSMetricsCollector, AWSResourceInventoryCollector
from app.cloud.cost_explorer import CostExplorerService
from app.cloud.credentials import clear_credential_cache, resolve_aws_credentials
from app.cloud.ec2 import EC2Service
from app.cloud.exceptions import (
    AWSClientError,
    AWSCredentialsError,
    AWSNotConfiguredError,
    CloudError,
)
from app.cloud.iam import IAMService
from app.cloud.rds import RDSService
from app.cloud.s3 import S3Service
from app.cloud.session import clear_session_cache, get_boto3_session

__all__ = [
    "CloudError",
    "AWSCredentialsError",
    "AWSClientError",
    "AWSNotConfiguredError",
    "resolve_aws_credentials",
    "clear_credential_cache",
    "get_boto3_session",
    "clear_session_cache",
    "get_aws_client",
    "get_cloudwatch_client",
    "get_cost_explorer_client",
    "get_ec2_client",
    "get_rds_client",
    "get_s3_client",
    "get_iam_client",
    "get_sts_client",
    "clear_client_cache",
    "CloudWatchService",
    "CostExplorerService",
    "EC2Service",
    "RDSService",
    "S3Service",
    "IAMService",
    "AWSMetricsCollector",
    "AWSResourceInventoryCollector",
]
