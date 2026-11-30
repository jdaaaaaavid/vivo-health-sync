"""health 端点测试 —— 鉴权/参数校验/幂等 (spec 001 FR-2/FR-3/FR-4)。"""

from __future__ import annotations

from datetime import datetime

import pytest
from httpx import AsyncClient

from app.core.database import get_db
from app.main import app

pytestmark = pytest.mark.asyncio


def _sync_payload(date_val: str = "2026-11-30") -> dict:
    return {
        "date": date_val,
        "resting_hr": 55,
        "spo2_min": 95,
        "stress_avg": 30,
        "steps": 8000,
        "calories": 350,
        "sleep_status_minutes": 420,
        "samples": [
            {
                "ts": "2026-11-30T08:00:00",
                "client_sample_id": f"api-{date_val}-001",
                "hr": 62,
                "spo2": 97,
                "stress": 25,
            }
        ],
    }


async def test_health_endpoint(client: AsyncClient):
    """/health 公开：版本 + DB 连通。"""
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["backend_version"] == "0.2.0"
    assert body["database"] == "connected"


async def test_sync_requires_device_token(client: AsyncClient):
    """缺设备令牌 → 401。"""
    resp = await client.post("/api/v1/health/sync", json=_sync_payload())
    assert resp.status_code == 401


async def test_sync_wrong_device_token(client: AsyncClient):
    """错误设备令牌 → 401。"""
    resp = await client.post(
        "/api/v1/health/sync", json=_sync_payload(), headers={"X-Device-Token": "wrong"}
    )
    assert resp.status_code == 401


async def test_sync_ok_with_device_token(
    client: AsyncClient, device_headers: dict[str, str]
):
    """正确设备令牌 → 200 幂等写入；重复上传 samples 去重。"""
    resp1 = await client.post("/api/v1/health/sync", json=_sync_payload(), headers=device_headers)
    assert resp1.status_code == 200
    data1 = resp1.json()["data"]
    assert data1["samples_inserted"] == 1

    resp2 = await client.post("/api/v1/health/sync", json=_sync_payload(), headers=device_headers)
    assert resp2.status_code == 200
    data2 = resp2.json()["data"]
    assert data2["daily_id"] == data1["daily_id"]
    assert data2["samples_skipped"] == 1


async def test_sync_bad_payload_422(client: AsyncClient, device_headers: dict[str, str]):
    """缺 date / hr 越界 → 422。"""
    bad = {"steps": 100}
    resp = await client.post("/api/v1/health/sync", json=bad, headers=device_headers)
    assert resp.status_code == 422

    bad_hr = _sync_payload()
    bad_hr["resting_hr"] = 500
    resp = await client.post("/api/v1/health/sync", json=bad_hr, headers=device_headers)
    assert resp.status_code == 422


async def test_daily_requires_admin(client: AsyncClient, device_headers: dict[str, str]):
    """设备令牌调管理查询 → 403（角色分离）。"""
    resp = await client.get("/api/v1/health/daily", headers=device_headers)
    assert resp.status_code == 403


async def test_daily_requires_token(client: AsyncClient):
    """匿名（无 Bearer）→ 403。"""
    resp = await client.get("/api/v1/health/daily")
    assert resp.status_code == 403


async def test_daily_ok_with_admin(
    client: AsyncClient, db_session, device_headers: dict[str, str], admin_headers: dict[str, str]
):
    """admin 查询 → 200；先 sync 一条保证窗口内有数据。"""
    await client.post("/api/v1/health/sync", json=_sync_payload(), headers=device_headers)

    resp = await client.get("/api/v1/health/daily", params={"days": 7}, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["days"] == 7
    assert len(data["items"]) >= 1
    item = data["items"][0]
    assert item["resting_hr"] == 55
    assert item["steps"] == 8000


async def test_daily_days_out_of_range(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """days=0 → 422（clamp [1,90] 由 Query 约束）。"""
    resp = await client.get("/api/v1/health/daily", params={"days": 0}, headers=admin_headers)
    assert resp.status_code == 422
