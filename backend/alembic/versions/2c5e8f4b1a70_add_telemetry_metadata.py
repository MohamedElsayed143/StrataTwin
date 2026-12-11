"""add approved telemetry metadata columns

Revision ID: 2c5e8f4b1a70
Revises: 916ab55198e2
Create Date: 2026-12-11
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2c5e8f4b1a70"
down_revision: Union[str, None] = "916ab55198e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("vibration_batches", sa.Column("effective_sampling_rate_hz", sa.Float(), nullable=True))
    op.add_column("vibration_batches", sa.Column("boot_id", sa.String(length=128), nullable=True))
    op.add_column("vibration_batches", sa.Column("clock_model", sa.String(length=128), nullable=True))
    op.add_column("vibration_batches", sa.Column("batch_publish_interval_ms", sa.BigInteger(), nullable=True))
    op.add_column("vibration_batches", sa.Column("dropped_samples", sa.BigInteger(), nullable=True))
    op.add_column("vibration_batches", sa.Column("units", sa.String(length=64), nullable=True))
    op.add_column("vibration_batches", sa.Column("axis_orientation", sa.String(length=128), nullable=True))
    op.add_column("vibration_batches", sa.Column("sample_timestamps_us", sa.JSON(), nullable=True))


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade would remove approved telemetry metadata; use a reviewed forward migration."
    )
