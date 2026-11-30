"""健康数据端点 —— /api/v1/health 前缀。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_admin_token, verify_device_token
from app.schemas.health import DailyItem, DailyResponse, SyncIn, SyncResult
from app.services.health import query_daily, upsert_sync

router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.post("/sync", response_model=dict)
async def sync(
    payload: SyncIn,
    _device: None = Depends(verify_device_token),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """手表上传：每日聚合 + 采样明细（幂等）。需设备令牌。"""
    result = await upsert_sync(db, payload)
    return {"code": 0, "data": SyncResult(**result).model_dump()}


@router.get("/daily", response_model=dict)
async def daily(
    days: int = Query(default=7, ge=1, le=90),
    _admin: None = Depends(verify_admin_token),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """最近 N 天每日聚合查询。需管理令牌。"""
    rows = await query_daily(db, days)
    items = [
        DailyItem(
            date=r.date,
            resting_hr=r.resting_hr,
            spo2_min=r.spo2_min,
            stress_avg=r.stress_avg,
            steps=r.steps,
            calories=r.calories,
            sleep_status_minutes=r.sleep_status_minutes,
            source=r.source,
            updated_at=r.updated_at,
        )
        for r in rows
    ]
    return {"code": 0, "data": DailyResponse(days=days, items=items).model_dump()}
