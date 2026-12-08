import os

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_client = None


def get_redis():
    global _client
    if _client is None:
        _client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    return _client


def save_session(jti, user_id, seconds):
    get_redis().set(f"jwt:{jti}", str(user_id), ex=seconds)


def session_user_id(jti):
    if not jti:
        return None
    return get_redis().get(f"jwt:{jti}")


def drop_session(jti):
    if jti:
        get_redis().delete(f"jwt:{jti}")
