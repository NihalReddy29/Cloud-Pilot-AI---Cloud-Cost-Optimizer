"""AWS Cost Explorer API wrapper."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.clients import get_cost_explorer_client
from app.cloud.exceptions import AWSClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class CostExplorerService:
    """Query account cost and usage (Cost Explorer)."""

    def __init__(self) -> None:
        self._client = get_cost_explorer_client()

    def get_cost_and_usage(
        self,
        *,
        start: date,
        end: date,
        granularity: str = "DAILY",
        metrics: list[str] | None = None,
        group_by: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """
        Call ``GetCostAndUsage``.

        ``end`` is exclusive per AWS API semantics.
        """
        params: dict[str, Any] = {
            "TimePeriod": {"Start": start.isoformat(), "End": end.isoformat()},
            "Granularity": granularity,
            "Metrics": metrics or ["UnblendedCost"],
        }
        if group_by:
            params["GroupBy"] = group_by
        try:
            return self._client.get_cost_and_usage(**params)
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"Cost Explorer get_cost_and_usage failed: {exc}") from exc

    def get_daily_unblended_cost(self, day: date | None = None) -> Decimal | None:
        """
        Return unblended cost for a single UTC day.

        Defaults to yesterday (Cost Explorer data lags ~24h).
        """
        target = day or (date.today() - timedelta(days=1))
        end = target + timedelta(days=1)
        response = self.get_cost_and_usage(start=target, end=end, granularity="DAILY")
        results = response.get("ResultsByTime") or []
        if not results:
            return None
        amount = results[0].get("Total", {}).get("UnblendedCost", {}).get("Amount")
        if amount is None:
            return None
        return Decimal(str(amount))

    def get_cost_by_service(
        self,
        *,
        start: date,
        end: date,
    ) -> list[dict[str, Any]]:
        """Aggregate unblended cost grouped by AWS service."""
        response = self.get_cost_and_usage(
            start=start,
            end=end,
            granularity="MONTHLY",
            group_by=[{"Type": "DIMENSION", "Key": "SERVICE"}],
        )
        rows: list[dict[str, Any]] = []
        for period in response.get("ResultsByTime", []):
            for group in period.get("Groups", []):
                keys = group.get("Keys") or ["Unknown"]
                amount = group.get("Metrics", {}).get("UnblendedCost", {}).get("Amount", "0")
                rows.append(
                    {
                        "service": keys[0],
                        "amount": Decimal(str(amount)),
                        "unit": group.get("Metrics", {})
                        .get("UnblendedCost", {})
                        .get("Unit", "USD"),
                        "start": period.get("TimePeriod", {}).get("Start"),
                        "end": period.get("TimePeriod", {}).get("End"),
                    }
                )
        return rows
