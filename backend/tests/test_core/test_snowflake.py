"""Snowflake ID 生成器测试 —— 唯一性/单调性/参数校验。"""

from __future__ import annotations

import threading

import pytest

from app.core.snowflake import SnowflakeGenerator


def test_uniqueness_under_concurrency():
    """多线程并发 500 次 → 全部唯一。"""
    gen = SnowflakeGenerator(worker_id=1, datacenter_id=1)
    ids: list[int] = []
    lock = threading.Lock()

    def worker():
        local = [gen.next_id() for _ in range(100)]
        with lock:
            ids.extend(local)

    threads = [threading.Thread(target=worker) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(ids) == 500
    assert len(set(ids)) == 500


def test_ids_are_positive_and_monotonic_single_thread():
    """单线程 id 递增（容忍时钟回拨后仍不小于前值）。"""
    gen = SnowflakeGenerator(worker_id=2, datacenter_id=3)
    ids = [gen.next_id() for _ in range(50)]
    assert all(i > 0 for i in ids)
    assert ids == sorted(ids)


def test_invalid_worker_id_raises():
    with pytest.raises(ValueError):
        SnowflakeGenerator(worker_id=32, datacenter_id=1)  # worker 5bit 上限 31


def test_invalid_datacenter_id_raises():
    with pytest.raises(ValueError):
        SnowflakeGenerator(worker_id=1, datacenter_id=-1)
