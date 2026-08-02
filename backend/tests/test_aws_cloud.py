"""AWS layer unit tests (moto-mocked; no real AWS calls)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

import boto3
import pytest
from app.cloud.clients import clear_client_cache, get_ec2_client, get_s3_client
from app.cloud.cloudwatch import CloudWatchService
from app.cloud.collectors import AWSResourceInventoryCollector
from app.cloud.credentials import clear_credential_cache
from app.cloud.ec2 import EC2Service
from app.cloud.iam import IAMService
from app.cloud.s3 import S3Service
from app.cloud.session import clear_session_cache
from app.core.config import get_settings
from app.models.organization import Organization
from moto import mock_aws


@pytest.fixture(autouse=True)
def _clear_aws_caches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SECURITY_TOKEN", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    get_settings.cache_clear()
    clear_credential_cache()
    clear_session_cache()
    clear_client_cache()
    yield
    clear_credential_cache()
    clear_session_cache()
    clear_client_cache()
    get_settings.cache_clear()


@mock_aws
def test_ec2_list_instances() -> None:
    ec2 = boto3.client("ec2", region_name="us-east-1")
    ec2.run_instances(ImageId="ami-12345678", MinCount=1, MaxCount=1)
    instances = EC2Service("us-east-1").list_instances()
    assert len(instances) >= 1
    assert instances[0]["resource_type"] == "ec2"
    assert instances[0]["resource_id"].startswith("i-")


@mock_aws
def test_s3_list_buckets() -> None:
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket="cloudpilot-test-bucket")
    buckets = S3Service("us-east-1").list_buckets()
    assert any(b["resource_id"] == "cloudpilot-test-bucket" for b in buckets)


@mock_aws
def test_iam_caller_identity() -> None:
    identity = IAMService().get_caller_identity()
    assert "account" in identity
    assert "arn" in identity


@mock_aws
def test_reusable_clients_are_cached() -> None:
    first = get_ec2_client("us-east-1")
    second = get_ec2_client("us-east-1")
    assert first is second
    s3_a = get_s3_client("us-east-1")
    s3_b = get_s3_client("us-east-1")
    assert s3_a is s3_b


@mock_aws
def test_inventory_collector_upserts_resources() -> None:
    ec2 = boto3.client("ec2", region_name="us-east-1")
    ec2.run_instances(ImageId="ami-12345678", MinCount=1, MaxCount=1)
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket="cloudpilot-inventory")

    db = MagicMock()
    db.scalar.return_value = None
    org = Organization(name="AWS Test", slug="aws-test")
    org.id = __import__("uuid").uuid4()

    collector = AWSResourceInventoryCollector(db, region="us-east-1")
    result = collector.sync_organization(org)
    assert result["discovered"] >= 2
    assert result["upserted"] >= 2
    assert db.add.call_count >= 2


def test_cloudwatch_cpu_parses_datapoint() -> None:
    mock_client = MagicMock()
    mock_client.get_metric_statistics.return_value = {
        "Datapoints": [
            {"Timestamp": datetime.now(UTC) - timedelta(hours=1), "Average": 12.5},
            {"Timestamp": datetime.now(UTC), "Average": 33.0},
        ]
    }
    with patch("app.cloud.cloudwatch.get_cloudwatch_client", return_value=mock_client):
        service = CloudWatchService("us-east-1")
        value = service.get_ec2_cpu_average(
            "i-abc",
            start_time=datetime.now(UTC) - timedelta(hours=2),
            end_time=datetime.now(UTC),
        )
    assert value == 33.0


def test_cost_explorer_daily_cost_decimal() -> None:
    from app.cloud.cost_explorer import CostExplorerService

    mock_client = MagicMock()
    mock_client.get_cost_and_usage.return_value = {
        "ResultsByTime": [{"Total": {"UnblendedCost": {"Amount": "42.5", "Unit": "USD"}}}]
    }
    with patch("app.cloud.cost_explorer.get_cost_explorer_client", return_value=mock_client):
        amount = CostExplorerService().get_daily_unblended_cost()
    assert amount == Decimal("42.5")
