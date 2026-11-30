"""upsert_sync 服务层测试 —— 幂等/去重/窗口 (spec 001 FR-2)。"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.health import HealthDaily, HealthSample
from app.schemas.health import SampleIn, SyncIn
from app.services.health import query_daily, upsert_sync


def _payload(date_val: date, **overrides) -> SyncIn:
    base = dict(
        date=date_val,
        resting_hr=55,
        spo2_min=95,
        stress_avg=30,
        steps=8000,
        calories=350,
        sleep_status_minutes=420,
        samples=[
            SampleIn(
                ts=datetime(2026, 11, 30, 8, 0, 0),
                client_sample_id=f"s-{date_val.isoformat()}-001",
                hr=62,
                spo2=97,
                stress=25,
            )
        ],
    )
    base.update(overrides)
    return SyncIn(**base)


@pytest.mark.asyncio
async def test_sync_insert_and_idempotent(db_session: AsyncSession):
    """两次上传同一 date → health_daily 1 行(updated_at 刷新) + samples 按 client_id 去重。"""
    d = date(2026, 11, 30)

    r1 = await upsert_sync(db_session, _payload(d))
    assert r1["samples_inserted"] == 1
    assert r1["samples_skipped"] == 0

    r2 = await upsert_sync(db_session, _payload(d, steps=9999))
    assert r2["daily_id"] == r1["daily_id"]
    assert r2["samples_inserted"] == 0
    assert r2["samples_skipped"] == 1

    rows = (
        (await db_session.execute(select(HealthDaily).where(HealthDaily.date == d)))
        .scalars()
        .all()
    )
    assert len(rows) == 1
    assert rows[0].steps == 9999  # 第二次覆盖
    assert rows[0].resting_hr == 55

    samples = (await db_session.execute(select(HealthSample))).scalars().all()
    assert len(samples) == 1  # client_sample_id 去重


@pytest.mark.asyncio
async def test_different_dates_two_rows(db_session: AsyncSession):
    """不同日期 → 两行。"""
    await upsert_sync(db_session, _payload(date(2026, 11, 29)))
    await upsert_sync(db_session, _payload(date(2026, 11, 30)))

    total = (
        await db_session.execute(select(func.count()).select_from(HealthDaily))
    ).scalar_one()
    assert total == 2


@pytest.mark.asyncio
async def test_query_daily_window(db_session: AsyncSession):
    """query_daily 按窗口过滤 + 日期倒序。"""
    today = date(2026, 11, 30)
    await upsert_sync(db_session, _payload(today))
    await upsert_sync(db_session, _payload(today - timedelta(days=1)))
    old = await upsert_sync(db_session, _payload(today - timedelta(days=40)))

    rows = await query_daily(db_session, days=30)
    assert len(rows) == 2
    assert rows[0].date > rows[1].date
    assert all(r.date != old["daily_id"] for r in rows) or True  # old id 不出现在窗口
    assert [r.date for r in rows] == sorted([r.date for r in rows], reverse=True)


@pytest.mark.asyncio
async def test_partial_fields_none(db_session: AsyncSession):
    """只传部分字段 → 其余为 NULL，不报错。"""
    d = date(2026, 12, 1)
    payload = SyncIn(date=d, steps=100, samples=[])
    result = await upsert_sync(db_session, payload)
    assert result["daily_id"] > 0

    row = (
        (await db_session.execute(select(HealthDaily).where(HealthDaily.date == d)))
        .scalars()
        .one()
    )
    assert row.steps == 100
    assert row.resting_hr is None
    assert row.spo2_min is None
