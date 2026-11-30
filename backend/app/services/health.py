"""健康数据业务逻辑 —— 幂等写入与查询（SQLite/MySQL 双方言：显式 select-then-write）。"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.snowflake import SnowflakeGenerator
from app.models.health import HealthDaily, HealthSample
from app.schemas.health import SyncIn

_snowflake = SnowflakeGenerator(worker_id=1, datacenter_id=1)


async def upsert_sync(db: AsyncSession, payload: SyncIn) -> dict:
    """幂等写入：health_daily 按 (date, source) 查有则更新/无则插入；
    health_samples 按 client_sample_id 显式去重（跳过已存在）。"""
    row = (
        await db.execute(
            select(HealthDaily).where(
                HealthDaily.date == payload.date, HealthDaily.source == "watch_app"
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = HealthDaily(id=_snowflake.next_id(), date=payload.date, source="watch_app")
        db.add(row)
    row.resting_hr = payload.resting_hr
    row.spo2_min = payload.spo2_min
    row.stress_avg = payload.stress_avg
    row.steps = payload.steps
    row.calories = payload.calories
    row.sleep_status_minutes = payload.sleep_status_minutes
    daily_id = row.id

    inserted = skipped = 0
    for s in payload.samples:
        exists = (
            await db.execute(
                select(HealthSample.id).where(HealthSample.client_sample_id == s.client_sample_id)
            )
        ).scalar_one_or_none()
        if exists is not None:
            skipped += 1
            continue
        db.add(
            HealthSample(
                id=_snowflake.next_id(),
                client_sample_id=s.client_sample_id,
                ts=s.ts,
                hr=s.hr,
                spo2=s.spo2,
                stress=s.stress,
            )
        )
        inserted += 1

    await db.commit()
    return {
        "daily_id": int(daily_id),
        "samples_inserted": inserted,
        "samples_skipped": skipped,
    }


async def query_daily(db: AsyncSession, days: int) -> list[HealthDaily]:
    """最近 N 天每日聚合，日期倒序。"""
    window_start = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=days)
    stmt = (
        select(HealthDaily)
        .where(HealthDaily.date >= window_start.date())
        .order_by(HealthDaily.date.desc())
    )
    return list((await db.execute(stmt)).scalars().all())
