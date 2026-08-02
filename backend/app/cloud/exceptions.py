"""AWS / cloud integration exceptions."""

from __future__ import annotations


class CloudError(Exception):
    """Base error for AWS / cloud layer failures."""


class AWSCredentialsError(CloudError):
    """Raised when credentials cannot be resolved securely."""


class AWSClientError(CloudError):
    """Raised when a boto3 API call fails in a handled way."""


class AWSNotConfiguredError(CloudError):
    """Raised when AWS integration is disabled or incomplete."""
