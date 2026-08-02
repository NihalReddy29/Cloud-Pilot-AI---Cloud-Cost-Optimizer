"""step1_baseline

Revision ID: 9cadcd7c84bb
Revises:
Create Date: 2026-08-01 12:44:05.691701
"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "9cadcd7c84bb"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply schema changes."""
    pass


def downgrade() -> None:
    """Revert schema changes."""
    pass
