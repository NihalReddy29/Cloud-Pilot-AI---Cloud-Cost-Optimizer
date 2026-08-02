"""performance_indexes

Revision ID: a1b2c3d4e5f6
Revises: 9cc2093260e7
Create Date: 2026-08-01 19:30:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "9cc2093260e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_cloud_resources_org_type_status",
        "cloud_resources",
        ["organization_id", "resource_type", "status"],
        unique=False,
    )
    op.create_index(
        "ix_cloud_resources_org_cost",
        "cloud_resources",
        ["organization_id", "monthly_cost_estimate"],
        unique=False,
    )
    op.create_index(
        "ix_cloud_resources_org_region",
        "cloud_resources",
        ["organization_id", "region"],
        unique=False,
    )
    op.create_index(
        "ix_recommendations_org_status",
        "recommendations",
        ["organization_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_recommendations_org_resource",
        "recommendations",
        ["organization_id", "cloud_resource_id"],
        unique=False,
    )
    op.create_index(
        "ix_recommendations_org_savings",
        "recommendations",
        ["organization_id", "estimated_monthly_savings"],
        unique=False,
    )
    op.create_index(
        "ix_alerts_org_status_type",
        "alerts",
        ["organization_id", "status", "alert_type"],
        unique=False,
    )
    op.create_index(
        "ix_alerts_org_severity_status",
        "alerts",
        ["organization_id", "severity", "status"],
        unique=False,
    )
    op.create_index(
        "ix_forecasts_org_created",
        "forecasts",
        ["organization_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_forecasts_org_date",
        "forecasts",
        ["organization_id", "forecast_date"],
        unique=False,
    )
    op.create_index(
        "ix_reports_org_status_created",
        "reports",
        ["organization_id", "status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_reports_org_type_created",
        "reports",
        ["organization_id", "report_type", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_reports_org_type_created", table_name="reports")
    op.drop_index("ix_reports_org_status_created", table_name="reports")
    op.drop_index("ix_forecasts_org_date", table_name="forecasts")
    op.drop_index("ix_forecasts_org_created", table_name="forecasts")
    op.drop_index("ix_alerts_org_severity_status", table_name="alerts")
    op.drop_index("ix_alerts_org_status_type", table_name="alerts")
    op.drop_index("ix_recommendations_org_savings", table_name="recommendations")
    op.drop_index("ix_recommendations_org_resource", table_name="recommendations")
    op.drop_index("ix_recommendations_org_status", table_name="recommendations")
    op.drop_index("ix_cloud_resources_org_region", table_name="cloud_resources")
    op.drop_index("ix_cloud_resources_org_cost", table_name="cloud_resources")
    op.drop_index("ix_cloud_resources_org_type_status", table_name="cloud_resources")
