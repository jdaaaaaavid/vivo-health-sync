"""conftest —— SQLite 文件测试库 + create_all 建表 + 函数级清表隔离。

JenBook 的 alembic-subprocess 模式在 SQLite 口径下不需要：
create_all 与迁移产物同 schema（0001 是唯一迁移），每轮 TRUNCATE 等价 DELETE。
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./healthy_test.db")
os.environ.setdefault("DEVICE_TOKEN", "test-device-token")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

_settings = get_settings()
_TEST_ENGINE = None


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """每个测试一个独立文件库会话（隔离：文件名含测试节点期避免并行干扰）。"""
    global _TEST_ENGINE
    from sqlalchemy import text

    if _TEST_ENGINE is None:
        _TEST_ENGINE = create_async_engine(_settings.database_url, pool_pre_ping=True)
    engine = _TEST_ENGINE
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
        await session.rollback()


@pytest.fixture(autouse=True)
async def _clean_tables(db_session: AsyncSession):
    """每个测试函数前清空业务表 —— 函数级隔离。"""
    from sqlalchemy import text

    await db_session.execute(text("DELETE FROM health_daily"))
    await db_session.execute(text("DELETE FROM health_samples"))
    await db_session.commit()
    yield


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """HTTP 客户端 —— DB 依赖覆盖到测试库会话。"""

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="https://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def device_headers() -> dict[str, str]:
    return {"X-Device-Token": _settings.device_token}


@pytest.fixture
def admin_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {_settings.admin_token}"}
