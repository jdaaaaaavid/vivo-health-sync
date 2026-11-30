"""健康数据业务逻辑 —— 幂等 upsert 与查询。"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.health import HealthDaily, HealthSample
from app.schemas.health import SyncIn


async def upsert_sync(db: AsyncSession, payload: SyncIn) -> dict:
    """幂等写入：health_daily 按 (date, source) ON DUPLICATE KEY UPDATE 全量覆盖；
    health_samples 按 client_sample_id 唯一键 IGNORE 去重。返回统计。"""
    values = {
        "date": payload.date,
        "resting_hr": payload.resting_hr,
        "spo2_min": payload.spo2_min,
        "stress_avg": payload.stress_avg,
        "steps": payload.steps,
        "calories": payload.calories,
        "sleep_status_minutes": payload.sleep_status_minutes,
        "source": "watch_app",
    }
    stmt = mysql_insert(HealthDaily).values(**values)
    stmt = stmt.on_duplicate_key_update(
        resting_hr=stmt.inserted.resting_hr,
        spo2_min=stmt.inserted.spo2_min,
        stress_avg=stmt.inserted.stress_avg,
        steps=stmt.inserted.steps,
        calories=stmt.inserted.calories,
        sleep_status_minutes=stmt.inserted.sleep_status_minutes,
    )
    await db.execute(stmt)
    # ON DUPLICATE KEY UPDATE 路径下 inserted_primary_key 不可靠(MySQL lastrowid 语义)，
    # 统一按业务键 (date, source) 回查主键。
    daily_id = (
        await db.execute(
            select(HealthDaily.id).where(
                HealthDaily.date == payload.date, HealthDaily.source == "watch_app"
            )
        )
    ).scalar_one()

    inserted = skipped = 0
    for s in payload.samples:
        # 显式存在性检查(不依赖 ODKU rowcount 语义——aiomysql 连接 flag 会影响 found_rows 计数)
        exists = (
            await db.execute(
                select(HealthSample.id).where(HealthSample.client_sample_id == s.client_sample_id)
            )
        ).scalar_one_or_none()
        if exists is not None:
            skipped += 1
            continue
        ins = mysql_insert(HealthSample).values(
            client_sample_id=s.client_sample_id,
            ts=s.ts,
            hr=s.hr,
            spo2=s.spo2,
            stress=s.stress,
        )
        await db.execute(ins)
        inserted += 1

    await db.commit()
    return {
        "daily_id": int(daily_id),
        "samples_inserted": inserted,
        "samples_skipped": len(payload.samples) - inserted,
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
