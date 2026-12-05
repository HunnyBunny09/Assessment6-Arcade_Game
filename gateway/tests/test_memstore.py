"""Checks the Player build's in-memory counters. Needs no Redis and no database: run with
    python -m pytest gateway/tests/test_memstore.py
The same sequence of commands as limits.take() is used, so the rate limit behaves like the Redis one."""
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memstore import MemoryRedis  # noqa: E402


def take(client, key, size, window, now):
    """Same steps as gateway/limits.py take(); returns (allowed, wait_seconds)."""
    entry = f"{now}:{uuid.uuid4().hex}"
    with client.pipeline() as pipe:
        pipe.zremrangebyscore(key, 0, now - window)
        pipe.zadd(key, {entry: now})
        pipe.zcard(key)
        pipe.zrange(key, 0, 0, withscores=True)
        pipe.expire(key, window)
        _, _, count, oldest, _ = pipe.execute()
    if count > size:
        client.zrem(key, entry)
        return False, int(oldest[0][1] + window - now) + 1
    return True, 0


def test_allows_up_to_the_limit_then_refuses_with_a_wait():
    client = MemoryRedis()
    start = time.time()
    results = [take(client, "k", 3, 60, start + i) for i in range(5)]
    assert [ok for ok, _ in results] == [True, True, True, False, False]
    assert results[3][1] >= 1


def test_refused_attempts_are_not_counted():
    client = MemoryRedis()
    start = time.time()
    for i in range(6):
        take(client, "k", 3, 60, start + i)
    assert client.zcard("k") == 3


def test_old_attempts_leave_the_window():
    client = MemoryRedis()
    start = time.time()
    for i in range(3):
        take(client, "k", 3, 60, start + i)
    assert take(client, "k", 3, 60, start + 10)[0] is False
    assert take(client, "k", 3, 60, start + 70)[0] is True


def test_different_keys_do_not_share_a_count():
    client = MemoryRedis()
    start = time.time()
    for i in range(3):
        take(client, "a", 3, 60, start + i)
    assert take(client, "b", 3, 60, start)[0] is True


def test_forget_clears_a_key_and_flushdb_clears_everything():
    client = MemoryRedis()
    take(client, "a", 3, 60, time.time())
    assert client.delete("a") == 1
    assert client.zcard("a") == 0
    take(client, "b", 3, 60, time.time())
    client.incr("n")
    client.flushdb()
    assert client.zcard("b") == 0 and client.incr("n") == 1


def test_daily_counter_counts_and_expires():
    client = MemoryRedis()
    assert client.incr("model:1") == 1
    client.expire("model:1", 1)
    assert client.incr("model:1") == 2
    time.sleep(1.1)
    assert client.incr("model:1") == 1
