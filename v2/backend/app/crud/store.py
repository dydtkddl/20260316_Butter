from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

KOREA_LAT_MIN: float = 33.0
KOREA_LAT_MAX: float = 39.0
KOREA_LNG_MIN: float = 124.0
KOREA_LNG_MAX: float = 132.0


class BboxValidationError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def validate_bbox(sw_lat: float, sw_lng: float, ne_lat: float, ne_lng: float) -> None:
    if sw_lat >= ne_lat:
        raise BboxValidationError("Invalid bounding box: sw_lat must be less than ne_lat")
    if sw_lng >= ne_lng:
        raise BboxValidationError("Invalid bounding box: sw_lng must be less than ne_lng")

    for label, value, lower, upper in [
        ("sw_lat", sw_lat, KOREA_LAT_MIN, KOREA_LAT_MAX),
        ("ne_lat", ne_lat, KOREA_LAT_MIN, KOREA_LAT_MAX),
        ("sw_lng", sw_lng, KOREA_LNG_MIN, KOREA_LNG_MAX),
        ("ne_lng", ne_lng, KOREA_LNG_MIN, KOREA_LNG_MAX),
    ]:
        if not (lower <= value <= upper):
            raise BboxValidationError(
                f"{label} out of Korea bounds ({KOREA_LAT_MIN}-{KOREA_LAT_MAX}, {KOREA_LNG_MIN}-{KOREA_LNG_MAX})"
            )


async def get_stores_by_bbox(
    db: AsyncSession,
    *,
    sw_lat: float,
    sw_lng: float,
    ne_lat: float,
    ne_lng: float,
    limit: int = 200,
    offset: int = 0,
    keyword: str | None = None,
    category: str | None = None,
    source_platform: str | None = None,
    min_confidence: float | None = None,
) -> dict[str, Any]:
    validate_bbox(sw_lat, sw_lng, ne_lat, ne_lng)

    where_clauses = [
        "is_active = true",
        "location IS NOT NULL",
        "public.ST_Within(location, public.ST_MakeEnvelope(:sw_lng, :sw_lat, :ne_lng, :ne_lat, 4326))",
    ]
    params: dict[str, Any] = {
        "sw_lat": sw_lat,
        "sw_lng": sw_lng,
        "ne_lat": ne_lat,
        "ne_lng": ne_lng,
        "limit": max(1, min(limit, 1000)),
        "offset": max(0, offset),
    }

    if keyword and keyword.strip():
        params["keyword"] = f"%{keyword.strip()[:100]}%"
        where_clauses.append(
            "("
            "store_name ILIKE :keyword OR "
            "address ILIKE :keyword OR "
            "road_address ILIKE :keyword OR "
            "region ILIKE :keyword OR "
            "category ILIKE :keyword OR "
            "COALESCE(description, '') ILIKE :keyword OR "
            "array_to_string(alias_names, ' ') ILIKE :keyword OR "
            "array_to_string(menu_keywords, ' ') ILIKE :keyword"
            ")"
        )

    if category and category.strip():
        params["category"] = f"%{category.strip()[:100]}%"
        where_clauses.append("category ILIKE :category")

    if source_platform and source_platform.strip():
        params["source_platform"] = source_platform.strip()[:50]
        where_clauses.append("source_platform::text = :source_platform")

    if min_confidence is not None:
        params["min_confidence"] = max(0.0, min(min_confidence, 1.0))
        where_clauses.append("confidence_score >= :min_confidence")

    where_sql = " AND ".join(where_clauses)

    count_query = text(f"SELECT count(*) FROM stores WHERE {where_sql}")
    total = (await db.execute(count_query, params)).scalar_one()

    data_query = text(
        f"""
        SELECT
            id, store_name, address, road_address,
            latitude, longitude, phone, category,
            source_platform::text AS source_platform,
            region, confidence_score
        FROM stores
        WHERE {where_sql}
        ORDER BY confidence_score DESC, id
        LIMIT :limit OFFSET :offset
        """
    )
    rows = (await db.execute(data_query, params)).mappings().all()
    return {"total": total, "data": [dict(row) for row in rows]}


async def search_stores(
    db: AsyncSession,
    *,
    query: str,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    search_query = query.strip()[:100]
    like_query = f"%{search_query}%"
    params = {"query": like_query, "limit": max(1, min(limit, 100)), "offset": max(0, offset)}

    where_sql = (
        "is_active = true AND ("
        "store_name ILIKE :query OR "
        "address ILIKE :query OR "
        "road_address ILIKE :query OR "
        "region ILIKE :query OR "
        "category ILIKE :query OR "
        "COALESCE(description, '') ILIKE :query OR "
        "array_to_string(alias_names, ' ') ILIKE :query OR "
        "array_to_string(menu_keywords, ' ') ILIKE :query"
        ")"
    )

    count_query = text(f"SELECT count(*) FROM stores WHERE {where_sql}")
    total = (await db.execute(count_query, params)).scalar_one()

    data_query = text(
        f"""
        SELECT
            id, store_name, address, road_address,
            latitude, longitude, phone, category,
            source_platform::text AS source_platform,
            region, confidence_score
        FROM stores
        WHERE {where_sql}
        ORDER BY confidence_score DESC, id
        LIMIT :limit OFFSET :offset
        """
    )
    rows = (await db.execute(data_query, params)).mappings().all()
    return {"total": total, "data": [dict(row) for row in rows]}


async def get_stores_by_region(
    db: AsyncSession,
    *,
    region_name: str,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    params = {
        "region_name": region_name.strip()[:50],
        "limit": max(1, min(limit, 200)),
        "offset": max(0, offset),
    }

    count_query = text("SELECT count(*) FROM stores WHERE is_active = true AND region = :region_name")
    total = (await db.execute(count_query, params)).scalar_one()

    data_query = text(
        """
        SELECT
            id, store_name, address, road_address,
            latitude, longitude, phone, category,
            source_platform::text AS source_platform,
            region, confidence_score
        FROM stores
        WHERE is_active = true AND region = :region_name
        ORDER BY confidence_score DESC, id
        LIMIT :limit OFFSET :offset
        """
    )
    rows = (await db.execute(data_query, params)).mappings().all()
    return {"total": total, "data": [dict(row) for row in rows]}


async def get_store_by_id(db: AsyncSession, *, store_id: int) -> dict[str, Any] | None:
    query = text(
        """
        SELECT
            id, store_name, address, road_address,
            latitude, longitude, phone, category,
            description, source_url,
            source_platform::text AS source_platform,
            kakao_place_id, naver_place_id,
            is_active, is_verified, region,
            confidence_score, is_stale, alias_names,
            menu_keywords, created_at, updated_at,
            last_crawled_at, last_verified_at
        FROM stores
        WHERE id = :store_id
        """
    )
    row = (await db.execute(query, {"store_id": store_id})).mappings().first()
    return None if row is None else dict(row)


async def get_store_sources(db: AsyncSession, *, store_id: int) -> list[dict[str, Any]]:
    query = text(
        """
        SELECT
            id, source_platform, source_url, source_place_id,
            raw_name, raw_address, crawled_at, is_primary
        FROM store_sources
        WHERE store_id = :store_id
        ORDER BY is_primary DESC, crawled_at DESC, id DESC
        """
    )
    rows = (await db.execute(query, {"store_id": store_id})).mappings().all()
    return [dict(row) for row in rows]


async def get_nearby_count(
    db: AsyncSession,
    *,
    latitude: float,
    longitude: float,
    radius_m: int = 5000,
) -> int:
    query = text(
        """
        SELECT count(*)
        FROM stores
        WHERE is_active = true
          AND location IS NOT NULL
          AND public.ST_DWithin(
                location::geography,
                public.ST_SetSRID(
                    public.ST_MakePoint(:longitude, :latitude),
                    4326
                )::geography,
                :radius_m
          )
        """
    )
    return (await db.execute(query, {
        "latitude": latitude,
        "longitude": longitude,
        "radius_m": radius_m,
    })).scalar_one()


async def get_store_stats(db: AsyncSession) -> dict[str, Any]:
    totals = (
        await db.execute(
            text(
                """
                SELECT
                    count(*) AS total_stores,
                    count(*) FILTER (WHERE is_active = true) AS active_stores,
                    count(*) FILTER (WHERE is_stale = true) AS stale_count,
                    COALESCE(avg(confidence_score), 0) AS avg_confidence,
                    max(updated_at) AS last_updated
                FROM stores
                """
            )
        )
    ).mappings().one()

    region_rows = (
        await db.execute(
            text(
                """
                SELECT region, count(*) AS cnt
                FROM stores
                WHERE is_active = true AND region IS NOT NULL
                GROUP BY region
                ORDER BY cnt DESC, region
                """
            )
        )
    ).mappings().all()

    source_rows = (
        await db.execute(
            text(
                """
                SELECT source_platform::text AS source_platform, count(*) AS cnt
                FROM stores
                WHERE is_active = true
                GROUP BY source_platform
                ORDER BY cnt DESC, source_platform
                """
            )
        )
    ).mappings().all()

    return {
        "total_stores": totals["total_stores"],
        "active_stores": totals["active_stores"],
        "stale_count": totals["stale_count"],
        "avg_confidence": round(float(totals["avg_confidence"]), 3),
        "by_region": {row["region"]: row["cnt"] for row in region_rows},
        "by_source": {row["source_platform"]: row["cnt"] for row in source_rows},
        "last_updated": totals["last_updated"],
    }
