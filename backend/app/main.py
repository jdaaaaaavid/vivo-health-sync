"""vivo-health-sync API —— 手表健康数据增量采集服务。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.config import get_settings
from app.core.database import engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("vivo-health-sync API 启动，版本 %s", get_settings().app_version)
    yield
    await engine.dispose()


app = FastAPI(
    title="vivo-health-sync API",
    version=get_settings().app_version,
    lifespan=lifespan,
)

app.include_router(health_router)


@app.get("/health")
async def health() -> dict:
    """健康检查（公开）：版本 + 数据库连通性。"""
    from sqlalchemy import text

    db = "connected"
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 —— 健康检查对任何 DB 异常降级为 disconnected
        logger.warning("数据库连通性检查失败: %s", exc)
        db = "disconnected"
    return {"status": "ok", "database": db, "backend_version": get_settings().app_version}
