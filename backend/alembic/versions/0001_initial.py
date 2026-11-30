"""0001 initial - health_daily / health_samples

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-30
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "health_daily",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("date", sa.Date, nullable=False, comment="数据日期"),
        sa.Column("resting_hr", sa.Integer, nullable=True, comment="静息心率 bpm"),
        sa.Column("spo2_min", sa.Integer, nullable=True, comment="当日血氧最低 %"),
        sa.Column("stress_avg", sa.Integer, nullable=True, comment="平均压力值"),
        sa.Column("steps", sa.Integer, nullable=True, comment="步数"),
        sa.Column("calories", sa.Integer, nullable=True, comment="千卡"),
        sa.Column("sleep_status_minutes", sa.Integer, nullable=True, comment="睡眠状态合计分钟"),
        sa.Column(
            "source", sa.String(16), nullable=False, server_default="watch_app", comment="来源"
        ),
        sa.Column(
            "updated_at",
            sa.DateTime,
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
            comment="最后更新(幂等心跳)",
        ),
        sa.UniqueConstraint("date", "source", name="uk_date_source"),
    )
    op.create_table(
        "health_samples",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "client_sample_id",
            sa.String(64),
            nullable=False,
            comment="手表端生成的采样稳定 ID(重传去重)",
        ),
        sa.Column("ts", sa.DateTime, nullable=False, comment="采样时间(UTC)"),
        sa.Column("hr", sa.Integer, nullable=True, comment="心率 bpm"),
        sa.Column("spo2", sa.Integer, nullable=True, comment="血氧 %"),
        sa.Column("stress", sa.Integer, nullable=True, comment="压力值"),
        sa.Column(
            "created_at", sa.DateTime, nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")
        ),
    )
    op.create_index("idx_hs_ts", "health_samples", ["ts"])
    op.create_unique_constraint("uk_hs_client_id", "health_samples", ["client_sample_id"])


def downgrade() -> None:
    op.drop_table("health_samples")
    op.drop_table("health_daily")
