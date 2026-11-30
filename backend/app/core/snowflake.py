"""Snowflake ID 生成器（63bit, 双段 worker/datacenter, 对齐 JenBook 口径）。"""
from __future__ import annotations

import threading
import time


class SnowflakeGenerator:
    EPOCH = 1704034800000  # 2024-01-01 00:00 UTC+8
    WORKER_BITS, DC_BITS, SEQ_BITS = 5, 5, 12
    MAX_SEQ = (1 << SEQ_BITS) - 1

    def __init__(self, worker_id: int = 1, datacenter_id: int = 1) -> None:
        max_worker, max_dc = (1 << self.WORKER_BITS) - 1, (1 << self.DC_BITS) - 1
        if not (0 <= worker_id <= max_worker and 0 <= datacenter_id <= max_dc):
            raise ValueError(f"worker_id/datacenter_id 超界: {worker_id}/{datacenter_id}")
        self._worker, self._dc = worker_id, datacenter_id
        self._seq = 0
        self._last_ts = -1
        self._lock = threading.Lock()

    def _now(self) -> int:
        return int(time.time() * 1000)

    def next_id(self) -> int:
        with self._lock:
            ts = self._now()
            ts = max(ts, self._last_ts)  # 时钟回拨容忍
            if ts == self._last_ts:
                self._seq = (self._seq + 1) & self.MAX_SEQ
                if self._seq == 0:
                    while ts <= self._last_ts:
                        ts = self._now()
            else:
                self._seq = 0
            self._last_ts = ts
            return (
                ((ts - self.EPOCH) << (self.WORKER_BITS + self.DC_BITS + self.SEQ_BITS))
                | (self._dc << (self.WORKER_BITS + self.SEQ_BITS))
                | (self._worker << self.SEQ_BITS)
                | self._seq
            )
