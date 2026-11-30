"""静态令牌鉴权（0.2.0）—— 常量时间比较，防时序侧信道。"""
from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def verify_device_token(x_device_token: str = Header(default="")) -> None:
    """手表上传令牌校验（X-Device-Token）。"""
    expected = get_settings().device_token
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="device token not configured")
    if not secrets.compare_digest(x_device_token, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid device token")


def verify_admin_token(authorization: str = Header(default="")) -> None:
    """管理查询令牌校验（Authorization: Bearer <ADMIN_TOKEN>）。"""
    expected = get_settings().admin_token
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="admin token not configured")
    supplied = authorization.removeprefix("Bearer ").strip()
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin only")
