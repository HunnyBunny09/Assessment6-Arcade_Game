import hashlib
import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

import config
from arcade import setting
from logs import log_event

_redis_url = setting("REDIS_URL")
if _redis_url.startswith("memory://"):
    # Player build: one process, counters kept in memory (see memstore.py).
    from memstore import MemoryRedis

    client = MemoryRedis()
else:
    import redis

    client = redis.Redis.from_url(_redis_url, decode_responses=True)


def too_many(wait, message="Too many requests. Please wait a moment."):
    return HTTPException(429, message, headers={"Retry-After": str(max(1, wait))})


def key_for(rule, who):
    return f"limit:{rule}:" + hashlib.sha256(str(who).encode()).hexdigest()


def take(rule, who):
    size, window = config.LIMITS[rule]
    key = key_for(rule, who)
    now = time.time()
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
        wait = int(oldest[0][1] + window - now) + 1 if oldest else window
        log_event("warning", "rate_limited", rule=rule, retry_after=wait)
        raise too_many(wait)


def forget(rule, who):
    client.delete(key_for(rule, who))


def seconds_until_midnight():
    now = datetime.now(timezone.utc)
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return int((midnight - now).total_seconds()) + 1


def take_daily_model_action(player_id):
    key = f"model:{player_id}:{datetime.now(timezone.utc):%Y-%m-%d}"
    count = client.incr(key)
    if count == 1:
        client.expire(key, 2 * 86400)
    if count > config.DAILY_MODEL_ACTIONS:
        log_event("warning", "rate_limited", rule="daily_model_actions")
        raise too_many(seconds_until_midnight(), "You have used today's game budget. Please come back tomorrow.")
