"""数据库引擎与会话（async）。

默认 SQLite(aiosqlite)+volume 持久化（独立容器自包含）；
env DATABASE_URL 可覆盖为 MySQL(aiomysql)——schema 双方言兼容。
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    """声明式基类（对齐 JenBook）。"""

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} {self.__dict__.get('id', '')}>"


_URL = settings.database_url
if _URL.startswith("sqlite"):
    # 确保 sqlite 文件目录存在
    _db_path = _URL.split("///")[-1]
    Path(_db_path).parent.mkdir(parents=True, exist_ok=True)

DATABASE_URL = _URL

engine = create_async_engine(DATABASE_URL, pool_pre_ping=True, future=True)

async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：每请求一个会话。"""
    async with async_session_factory() as session:
        yield session
