import os

os.environ["LOG_TO_FILE"] = "0"  # tests read log lines from memory, never from the real logs folder

import pytest
from arcade import setting

if setting("TEST_DATABASE_URL") == setting("DATABASE_URL"):
    raise RuntimeError("TEST_DATABASE_URL must be a different database from DATABASE_URL")
if setting("TEST_REDIS_URL") == setting("REDIS_URL"):
    raise RuntimeError("TEST_REDIS_URL must be a different Redis database from REDIS_URL")
os.environ["DATABASE_URL"] = setting("TEST_DATABASE_URL")
os.environ["REDIS_URL"] = setting("TEST_REDIS_URL")


@pytest.fixture
def fresh_redis():
    import limits

    limits.client.flushdb()
    yield limits.client
    limits.client.flushdb()
