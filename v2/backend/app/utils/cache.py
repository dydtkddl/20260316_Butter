from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import redis.asyncio as aioredis

from app.config import get_settings

settings = get_settings()
_redis_pool: aioredis.Redis | None = None

STATS_KEY = "stores:stats"
BBOX_TTL = 300
STATS_TTL = 600


async def get_redis() -> aioredis.Redis:
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=20,
        )
    return _redis_pool


async def close_redis() -> None:
    global _redis_pool
    if _redis_pool is not None:
        try:
            await _redis_pool.aclose()
        except RuntimeError:
            pass
        _redis_pool = None


def make_bbox_key(sw_lat: float, sw_lng: float, ne_lat: float, ne_lng: float, limit: int) -> str:
    return f"stores:bbox:{sw_lat:.3f}:{sw_lng:.3f}:{ne_lat:.3f}:{ne_lng:.3f}:{limit}"


async def cache_get(key: str) -> dict[str, Any] | None:
    r = await get_redis()
    try:
        raw = await r.get(key)
    except Exception:
        return None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None


async def cache_set(key: str, data: dict[str, Any], ttl: int) -> None:
    r = await get_redis()
    try:
        payload = json.dumps(data, ensure_ascii=False, default=str)
        await r.set(key, payload, ex=ttl)
    except Exception:
        pass


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
