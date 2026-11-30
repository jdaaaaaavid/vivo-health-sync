"""应用配置 —— 环境变量注入（容器部署口径，对齐 JenBook 模式）。"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    # 存储：默认 SQLite(独立容器+volume)；显式 DATABASE_URL 可覆盖为 MySQL
    # (对齐 JenBook 时使用 mysql+aiomysql://... 完整 URL)
    database_url: str = "sqlite+aiosqlite:///data/health.db"

    # 鉴权（0.2.0 静态令牌）
    device_token: str = ""
    admin_token: str = ""

    # 元信息
    app_version: str = "0.2.0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
