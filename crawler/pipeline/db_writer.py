"""
버터떡 파인더 v1.0 — DB 적재 모듈

정제된 StoreItem을 PostgreSQL stores 테이블에 UPSERT한다.

UPSERT 전략:
- kakao_place_id가 있는 경우: ON CONFLICT (kakao_place_id) DO UPDATE
- kakao_place_id가 없고 source_url이 있는 경우: ON CONFLICT (source_url) DO UPDATE
- 둘 다 없는 경우: 적재 스킵 (유니크 키 없이는 중복 방지 불가)

COALESCE 패턴:
- 새 데이터가 NULL인 필드는 기존 값을 유지한다.
  (예: 카카오에서 전화번호를 이미 수집했는데, 블로그에서는 전화번호가 없는 경우)

캐시 무효화:
- UPSERT 완료 후 Redis의 stores:* 패턴 키를 전체 삭제한다.
"""

from __future__ import annotations

import logging
import os
from typing import Final

import asyncpg
import redis.asyncio as aioredis
from dotenv import load_dotenv

from collectors.base import StoreItem

# .env 파일 로드
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

# kakao_place_id 기준 UPSERT SQL
_UPSERT_BY_KAKAO_ID: Final[str] = """
INSERT INTO stores (
    store_name, address, road_address, latitude, longitude,
    phone, category, description, source_url, source_platform,
    kakao_place_id, data_source, region, last_crawled_at
) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,NOW())
ON CONFLICT (kakao_place_id) DO UPDATE SET
    store_name      = EXCLUDED.store_name,
    address         = COALESCE(EXCLUDED.address, stores.address),
    road_address    = COALESCE(EXCLUDED.road_address, stores.road_address),
    latitude        = EXCLUDED.latitude,
    longitude       = EXCLUDED.longitude,
    phone           = COALESCE(EXCLUDED.phone, stores.phone),
    description     = COALESCE(EXCLUDED.description, stores.description),
    source_url      = COALESCE(EXCLUDED.source_url, stores.source_url),
    last_crawled_at = NOW()
WHERE stores.updated_at < NOW() - INTERVAL '1 hour'
"""

# source_url 기준 UPSERT SQL
_UPSERT_BY_SOURCE_URL: Final[str] = """
INSERT INTO stores (
    store_name, address, road_address, latitude, longitude,
    phone, category, description, source_url, source_platform,
    data_source, region, last_crawled_at
) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,NOW())
ON CONFLICT (source_url) DO UPDATE SET
    store_name      = COALESCE(EXCLUDED.store_name, stores.store_name),
    address         = COALESCE(EXCLUDED.address, stores.address),
    road_address    = COALESCE(EXCLUDED.road_address, stores.road_address),
    latitude        = COALESCE(EXCLUDED.latitude, stores.latitude),
    longitude       = COALESCE(EXCLUDED.longitude, stores.longitude),
    phone           = COALESCE(EXCLUDED.phone, stores.phone),
    description     = COALESCE(EXCLUDED.description, stores.description),
    last_crawled_at = NOW()
WHERE stores.updated_at < NOW() - INTERVAL '1 hour'
"""


class DBWriter:
    """asyncpg 기반 PostgreSQL 적재기.

    사용 패턴:
        writer = DBWriter()
        await writer.connect()
        await writer.write(item)
        await writer.invalidate_cache()
        await writer.close()
    """

    def __init__(self) -> None:
        """초기화. 환경변수에서 DB/Redis URL을 로드한다."""
        # asyncpg는 'postgresql+asyncpg://' 스키마를 인식하지 못하므로 치환
        raw_url: str = os.getenv(
            "DATABASE_URL",
            "postgresql+asyncpg://butterttok:password@localhost:5432/butterttok",
        )
        self._database_url: str = raw_url.replace(
            "postgresql+asyncpg://", "postgresql://"
        )
        self._redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._pool: asyncpg.Pool | None = None
        self._redis: aioredis.Redis | None = None

    async def connect(self) -> None:
        """DB 커넥션 풀과 Redis 연결을 생성한다.

        Raises:
            asyncpg.PostgresError: DB 연결 실패 시
        """
        self._pool = await asyncpg.create_pool(
            self._database_url,
            min_size=2,
            max_size=10,
        )
        self._redis = aioredis.from_url(
            self._redis_url, decode_responses=True,
        )
        logger.info("DBWriter 연결 완료: DB + Redis")

    async def write(self, item: StoreItem) -> bool:
        """단일 StoreItem을 stores 테이블에 UPSERT한다.

        Args:
            item: 정제된 StoreItem

        Returns:
            True: 적재 성공, False: 스킵 또는 실패
        """
        if self._pool is None:
            await self.connect()

        # UPSERT 전략 분기
        if item.kakao_place_id:
            return await self._upsert_by_kakao_id(item)
        elif item.source_url:
            return await self._upsert_by_source_url(item)
        else:
            logger.warning(
                "유니크 키 없음 (kakao_place_id, source_url 모두 None), "
                "스킵: '%s'",
                item.store_name,
            )
            return False

    async def _upsert_by_kakao_id(self, item: StoreItem) -> bool:
        """kakao_place_id 기준 UPSERT.

        Args:
            item: kakao_place_id가 존재하는 StoreItem

        Returns:
            True: 성공, False: 실패
        """
        try:
            await self._pool.execute(  # type: ignore[union-attr]
                _UPSERT_BY_KAKAO_ID,
                item.store_name,
                item.address,
                item.road_address,
                float(item.latitude) if item.latitude is not None else None,
                float(item.longitude) if item.longitude is not None else None,
                item.phone,
                item.category,
                item.description,
                item.source_url,
                item.source_platform,
                item.kakao_place_id,
                item.data_source,
                item.region,
            )
            return True
        except Exception:
            logger.exception(
                "DB UPSERT 실패 (kakao_place_id=%s): '%s'",
                item.kakao_place_id, item.store_name,
            )
            return False

    async def _upsert_by_source_url(self, item: StoreItem) -> bool:
        """source_url 기준 UPSERT.

        Args:
            item: source_url이 존재하는 StoreItem

        Returns:
            True: 성공, False: 실패
        """
        try:
            await self._pool.execute(  # type: ignore[union-attr]
                _UPSERT_BY_SOURCE_URL,
                item.store_name,
                item.address,
                item.road_address,
                float(item.latitude) if item.latitude is not None else None,
                float(item.longitude) if item.longitude is not None else None,
                item.phone,
                item.category,
                item.description,
                item.source_url,
                item.source_platform,
                item.data_source,
                item.region,
            )
            return True
        except Exception:
            logger.exception(
                "DB UPSERT 실패 (source_url=%s): '%s'",
                item.source_url, item.store_name,
            )
            return False

    async def invalidate_cache(self) -> None:
        """Redis의 stores:* 패턴 캐시를 전체 무효화한다.

        크롤러 수집 완료 후 호출하여, API 응답 캐시가
        갱신된 DB 데이터를 반영하도록 한다.
        """
        if self._redis is None:
            return

        try:
            deleted_count: int = 0
            cursor: int = 0
            while True:
                cursor, keys = await self._redis.scan(
                    cursor=cursor, match="stores:*", count=100,
                )
                if keys:
                    await self._redis.delete(*keys)
                    deleted_count += len(keys)
                if cursor == 0:
                    break

            if deleted_count > 0:
                logger.info("Redis 캐시 무효화 완료: %d개 키 삭제", deleted_count)
        except Exception:
            logger.warning("Redis 캐시 무효화 실패", exc_info=True)

    async def close(self) -> None:
        """DB 커넥션 풀과 Redis 연결을 정리한다."""
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
        if self._redis is not None:
            await self._redis.close()
            self._redis = None
        logger.info("DBWriter 연결 종료")
