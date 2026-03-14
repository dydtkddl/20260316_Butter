"""
버터떡 파인더 — Redis 캐시 유틸리티.

bbox 쿼리 결과와 통계 데이터를 Redis에 캐싱합니다.
DESIGN_REFERENCE.md 섹션 5-3 캐싱 전략을 준수합니다.
"""

import json
from datetime import datetime, timezone
from typing import Any

import redis.asyncio as aioredis

from app.config import get_settings

settings = get_settings()

# ── Redis 커넥션 풀 (싱글턴) ──
_redis_pool: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Redis 비동기 클라이언트를 반환합니다.

    최초 호출 시 커넥션 풀을 생성하고, 이후에는 재사용합니다.

    Returns:
        aioredis.Redis: 활성 Redis 클라이언트.
    """
    global _redis_pool  # noqa: PLW0603
    if _redis_pool is None:
        _redis_pool = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=20,
        )
    return _redis_pool


async def close_redis() -> None:
    """Redis 커넥션 풀을 정리합니다.

    애플리케이션 종료(shutdown) 이벤트에서 호출합니다.
    """
    global _redis_pool  # noqa: PLW0603
    if _redis_pool is not None:
        await _redis_pool.close()
        _redis_pool = None


# ── 캐시 키 생성 ──

def make_bbox_key(
    sw_lat: float,
    sw_lng: float,
    ne_lat: float,
    ne_lng: float,
    limit: int,
) -> str:
    """bbox 쿼리용 Redis 캐시 키를 생성합니다.

    DESIGN_REFERENCE.md 섹션 5-3:
    stores:bbox:{sw_lat:.3f}:{sw_lng:.3f}:{ne_lat:.3f}:{ne_lng:.3f}:{limit}

    Args:
        sw_lat: 남서 위도.
        sw_lng: 남서 경도.
        ne_lat: 북동 위도.
        ne_lng: 북동 경도.
        limit: 최대 반환 건수.

    Returns:
        str: Redis 캐시 키.
    """
    return (
        f"stores:bbox:{sw_lat:.3f}:{sw_lng:.3f}"
        f":{ne_lat:.3f}:{ne_lng:.3f}:{limit}"
    )


STATS_KEY: str = "stores:stats"

# ── TTL 상수 (초) ──

BBOX_TTL: int = 300   # 5분
STATS_TTL: int = 600  # 10분


# ── 캐시 읽기/쓰기 ──

async def cache_get(key: str) -> dict[str, Any] | None:
    """Redis에서 JSON 캐시를 조회합니다.

    Args:
        key: Redis 캐시 키.

    Returns:
        dict | None: 캐시 데이터 또는 None (미스).
    """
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
    """Redis에 JSON 데이터를 캐싱합니다.

    Args:
        key: Redis 캐시 키.
        data: 직렬화할 데이터.
        ttl: TTL(초).
    """
    r = await get_redis()
    try:
        payload = json.dumps(data, ensure_ascii=False, default=str)
        await r.set(key, payload, ex=ttl)
    except Exception:
        pass  # 캐시 실패는 서비스 중단 사유가 아님


async def cache_invalidate_stores() -> None:
    """stores:* 패턴의 모든 캐시를 무효화합니다.

    크롤러 UPSERT 완료 후 호출합니다.
    DESIGN_REFERENCE.md 섹션 5-3: 무효화 정책.
    """
    r = await get_redis()
    try:
        cursor: int = 0
        while True:
            cursor, keys = await r.scan(cursor=cursor, match="stores:*", count=100)
            if keys:
                await r.delete(*keys)
            if cursor == 0:
                break
    except Exception:
        pass


def now_iso() -> str:
    """현재 시각을 ISO 8601 문자열로 반환합니다.

    Returns:
        str: UTC ISO 8601 타임스탬프.
    """
    return datetime.now(timezone.utc).isoformat()

