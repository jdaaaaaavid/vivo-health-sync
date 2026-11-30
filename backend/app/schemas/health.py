"""健康同步出参/入参模型。"""
from __future__ import annotations

from datetime import date as date_type
from datetime import datetime

from pydantic import BaseModel, Field


class SampleIn(BaseModel):
    """单条采样（手表端生成稳定 client_sample_id 用于重传去重）。"""

    ts: datetime
    client_sample_id: str = Field(min_length=8, max_length=64)
    hr: int | None = Field(default=None, ge=20, le=250)
    spo2: int | None = Field(default=None, ge=50, le=100)
    stress: int | None = Field(default=None, ge=0, le=100)


class SyncIn(BaseModel):
    """POST /health/sync 请求体。"""

    date: date_type
    resting_hr: int | None = Field(default=None, ge=20, le=250)
    spo2_min: int | None = Field(default=None, ge=50, le=100)
    stress_avg: int | None = Field(default=None, ge=0, le=100)
    steps: int | None = Field(default=None, ge=0)
    calories: int | None = Field(default=None, ge=0)
    sleep_status_minutes: int | None = Field(default=None, ge=0)
    samples: list[SampleIn] = []


class DailyItem(BaseModel):
    date: date_type
    resting_hr: int | None = None
    spo2_min: int | None = None
    stress_avg: int | None = None
    steps: int | None = None
    calories: int | None = None
    sleep_status_minutes: int | None = None
    source: str
    updated_at: datetime


class DailyResponse(BaseModel):
    days: int
    items: list[DailyItem] = []


class SyncResult(BaseModel):
    daily_id: int
    samples_inserted: int
    samples_skipped: int
