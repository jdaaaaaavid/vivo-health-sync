"""数据库引擎与会话（async, 对齐 JenBook 模式）。"""
from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    """声明式基类（对齐 JenBook）。"""

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} {self.__dict__.get('id', '')}>"

DATABASE_URL = (
    f"mysql+aiomysql://{settings.db_user}:{settings.db_password}"
    f"@{settings.db_host}:{settings.db_port}/{settings.db_name}?charset=utf8mb4"
)

engine = create_async_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600, future=True)

async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：每请求一个会话。"""
    async with async_session_factory() as session:
        yield session
