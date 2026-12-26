import os
import pickle

import redis

from risk import prepare_snapshot

CACHE_SECONDS = 60 * 60 * 24
client = redis.Redis(host=os.environ.get("REDIS_HOST", "localhost"), port=6379)

def get_snapshot():
    key = "market_snapshot"
    try:
        cached = client.get(key)
        if cached:
            return pickle.loads(cached), True
    except redis.ConnectionError:
        return prepare_snapshot(), False

    snapshot = prepare_snapshot()
    client.set(key, pickle.dumps(snapshot), ex=CACHE_SECONDS)
    return snapshot, False


def clear_snapshot():
    client.delete("market_snapshot")