"""应用配置 —— 环境变量注入（容器部署口径，对齐 JenBook 模式）。"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    # MySQL
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "healthy"

    # 鉴权（0.2.0 静态令牌）
    device_token: str = ""
    admin_token: str = ""

    # 元信息
    app_version: str = "0.2.0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
