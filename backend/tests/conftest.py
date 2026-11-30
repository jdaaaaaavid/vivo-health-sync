"""conftest —— 测试库(healthy_test)自建 + app 依赖覆盖 + client(默认设备令牌)。"""

from __future__ import annotations

import os
import subprocess
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ.setdefault("DB_HOST", "host.orb.internal")
os.environ.setdefault("DB_PORT", "3307")
os.environ.setdefault("DB_USER", "root")
os.environ.setdefault("DB_PASSWORD", "")
os.environ.setdefault("DB_NAME", "healthy")
os.environ.setdefault("DB_NAME_TEST", "healthy_test")
os.environ.setdefault("DEVICE_TOKEN", "test-device-token")
os.environ.setdefault("ADMIN_TOKEN", "test-admin-token")

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

_settings = get_settings()
_TEST_DB = os.environ["DB_NAME_TEST"]
_ROOT_SYNC_URL = (
    f"mysql+pymysql://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}"
    f"@{os.environ['DB_HOST']}:{os.environ['DB_PORT']}/mysql"
)
_TEST_ASYNC_URL = (
    f"mysql+aiomysql://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}"
    f"@{os.environ['DB_HOST']}:{os.environ['DB_PORT']}/{_TEST_DB}?charset=utf8mb4"
)


@pytest.fixture(scope="session", autouse=True)
def _setup_test_db():
    """建测试库 + alembic 升到 head（参考 JenBook conftest 模式）。"""
    import pymysql

    conn = pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {_TEST_DB} CHARACTER SET utf8mb4")
        # app 运行库同步建出(依赖覆盖后的 app engine 指向 DB_NAME,/health 会探它)
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS {os.environ['DB_NAME']} CHARACTER SET utf8mb4"
        )
        # 每轮清空业务表 —— 测试断言多为「总量==N」,跨运行残留必炸(2026-11-30 踩过)
        cur.execute(f"TRUNCATE TABLE {_TEST_DB}.health_daily")
        cur.execute(f"TRUNCATE TABLE {_TEST_DB}.health_samples")
    conn.commit()
    conn.close()

    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, DB_NAME=_TEST_DB)
    subprocess.run(
        ["alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        check=True,
        capture_output=True,
    )
    yield
    # 保留测试库便于事后取证；需要干净重跑时手动 DROP


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(_TEST_ASYNC_URL, pool_pre_ping=True)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
        await session.rollback()
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _clean_tables(db_session: AsyncSession):
    """每个测试函数前清空业务表 —— 函数级隔离（session 级 TRUNCATE 不够,测试间固定 ID 会撞车）。"""
    from sqlalchemy import text

    await db_session.execute(text("TRUNCATE TABLE health_daily"))
    await db_session.execute(text("TRUNCATE TABLE health_samples"))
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
