"""健康数据模型 —— health_daily(每日聚合) / health_samples(采样明细)。

规范对齐 JenBook：Snowflake 主键必须显式赋值（服务端生成），MySQL 侧无自增。
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class HealthDaily(Base):
    """每日健康聚合 —— 手表 App / Health Kit / 官网导出 三来源共用，(date, source) 幂等。"""

    __tablename__ = "health_daily"
    __table_args__ = (UniqueConstraint("date", "source", name="uk_date_source"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, comment="数据日期")
    resting_hr: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="静息心率 bpm")
    spo2_min: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="当日血氧最低 %")
    stress_avg: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="平均压力值")
    steps: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="步数")
    calories: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="千卡")
    sleep_status_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="睡眠状态合计分钟(手表 SLEEP_STATUS 口径,分期走 Health Kit)"
    )
    source: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="watch_app", comment="来源: watch_app/healthkit/export"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="最后更新(幂等心跳)",
    )


class HealthSample(Base):
    """采样明细 —— 手表实时上报，client_sample_id 唯一键保证重传幂等。"""

    __tablename__ = "health_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_sample_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, comment="手表端生成的采样稳定 ID(重传去重)"
    )
    ts: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="采样时间(UTC)")
    hr: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="心率 bpm")
    spo2: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="血氧 %")
    stress: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="压力值")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
