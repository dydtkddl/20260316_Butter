"""v2 baseline schema extension

Revision ID: 0001_v2_baseline
Revises:
Create Date: 2026-03-16
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_v2_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "stores",
        sa.Column("confidence_score", sa.Float(), server_default="0.5", nullable=False),
    )
    op.add_column(
        "stores",
        sa.Column("is_stale", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "stores",
        sa.Column(
            "alias_names",
            postgresql.ARRAY(sa.Text()),
            server_default="{}",
            nullable=False,
        ),
    )
    op.add_column(
        "stores",
        sa.Column(
            "menu_keywords",
            postgresql.ARRAY(sa.Text()),
            server_default="{}",
            nullable=False,
        ),
    )
    op.add_column(
        "stores",
        sa.Column("last_verified_at", sa.TIMESTAMP(timezone=True), nullable=True),
    )

    op.create_table(
        "store_sources",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("store_id", sa.BigInteger(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_platform", sa.String(length=50), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("source_place_id", sa.String(length=100), nullable=True),
        sa.Column("raw_name", sa.String(length=200), nullable=True),
        sa.Column("raw_address", sa.Text(), nullable=True),
        sa.Column("crawled_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("is_primary", sa.Boolean(), server_default="false", nullable=False),
    )

    op.create_index("ix_store_sources_store_id", "store_sources", ["store_id"])
    op.create_index("ix_store_sources_platform", "store_sources", ["source_platform"])
    op.create_index("ix_stores_confidence", "stores", ["confidence_score"])
    op.create_index("ix_stores_stale", "stores", ["is_stale"])


def downgrade() -> None:
    op.drop_index("ix_stores_stale", table_name="stores")
    op.drop_index("ix_stores_confidence", table_name="stores")
    op.drop_index("ix_store_sources_platform", table_name="store_sources")
    op.drop_index("ix_store_sources_store_id", table_name="store_sources")
    op.drop_table("store_sources")
    op.drop_column("stores", "last_verified_at")
    op.drop_column("stores", "menu_keywords")
    op.drop_column("stores", "alias_names")
    op.drop_column("stores", "is_stale")
    op.drop_column("stores", "confidence_score")

