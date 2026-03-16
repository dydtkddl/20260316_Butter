from __future__ import annotations

import logging
import os
from typing import Final, Literal

import asyncpg
import redis.asyncio as aioredis
from dotenv import load_dotenv

from collectors.base import StoreItem

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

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

WriteStatus = Literal["inserted", "updated", "skipped", "failed"]


class DBWriter:
    def __init__(self, *, dry_run: bool = False) -> None:
        raw_url = os.getenv(
            "DATABASE_URL",
            "postgresql+asyncpg://butterttok:password@localhost:5432/butterttok",
        )
        self._dry_run = dry_run
        self._database_url = raw_url.replace("postgresql+asyncpg://", "postgresql://")
        self._redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._pool: asyncpg.Pool | None = None
        self._redis: aioredis.Redis | None = None

    async def connect(self) -> None:
        if self._dry_run:
            logger.info("DBWriter dry-run mode enabled; skipping DB/Redis connect")
            return
        self._pool = await asyncpg.create_pool(self._database_url, min_size=2, max_size=10)
        self._redis = aioredis.from_url(self._redis_url, decode_responses=True)
        logger.info("DBWriter connected")

    async def write(self, item: StoreItem) -> bool:
        return (await self.write_with_status(item)) in {"inserted", "updated"}

    async def write_with_status(self, item: StoreItem) -> WriteStatus:
        if self._dry_run:
            if item.kakao_place_id or item.source_url:
                return "inserted"
            return "skipped"

        if self._pool is None:
            await self.connect()

        if item.kakao_place_id:
            exists = await self._exists("kakao_place_id", item.kakao_place_id)
            success = await self._upsert_by_kakao_id(item)
            if not success:
                return "failed"
            return "updated" if exists else "inserted"

        if item.source_url:
            exists = await self._exists("source_url", item.source_url)
            success = await self._upsert_by_source_url(item)
            if not success:
                return "failed"
            return "updated" if exists else "inserted"

        logger.warning("Skipping without unique key: '%s'", item.store_name)
        return "skipped"

    async def _exists(self, column: str, value: str) -> bool:
        query = f"SELECT 1 FROM stores WHERE {column} = $1 LIMIT 1"
        row = await self._pool.fetchrow(query, value)  # type: ignore[union-attr]
        return row is not None

    async def _upsert_by_kakao_id(self, item: StoreItem) -> bool:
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
            logger.exception("DB upsert failed by kakao_place_id for '%s'", item.store_name)
            return False

    async def _upsert_by_source_url(self, item: StoreItem) -> bool:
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
            logger.exception("DB upsert failed by source_url for '%s'", item.store_name)
            return False

    async def invalidate_cache(self) -> None:
        if self._dry_run:
            return
        if self._redis is None:
            return

        try:
            deleted_count = 0
            cursor = 0
            while True:
                cursor, keys = await self._redis.scan(cursor=cursor, match="stores:*", count=100)
                if keys:
                    await self._redis.delete(*keys)
                    deleted_count += len(keys)
                if cursor == 0:
                    break
            if deleted_count > 0:
                logger.info("Redis cache invalidated: %d keys", deleted_count)
        except Exception:
            logger.warning("Redis cache invalidation failed", exc_info=True)

    async def close(self) -> None:
        if self._dry_run:
            return
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
        if self._redis is not None:
            await self._redis.close()
            self._redis = None
