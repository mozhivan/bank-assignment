"""News tone values match spec §7.1: adverse, neutral or positive (was 'negative').

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("tone_valid", "news_items", type_="check")
    op.execute("UPDATE news_items SET tone = 'adverse' WHERE tone = 'negative'")
    op.create_check_constraint("tone_valid", "news_items", "tone IN ('adverse', 'neutral', 'positive')")


def downgrade() -> None:
    op.drop_constraint("tone_valid", "news_items", type_="check")
    op.execute("UPDATE news_items SET tone = 'negative' WHERE tone = 'adverse'")
    op.create_check_constraint("tone_valid", "news_items", "tone IN ('positive', 'neutral', 'negative')")
