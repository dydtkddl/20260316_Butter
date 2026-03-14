"""
버터떡 파인더 — stores 테이블 CRUD 쿼리 모듈.

PostGIS 공간 쿼리와 집계 쿼리를 제공합니다.
모든 쿼리는 AsyncSession을 인자로 받아 라우터에서 DI로 주입합니다.

핵심 주의사항:
  - ST_MakeEnvelope(sw_lng, sw_lat, ne_lng, ne_lat, 4326) — 경도 먼저!
  - ST_MakePoint(longitude, latitude) — 경도 먼저!
"""

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


# ── bbox 좌표 유효성 검증 상수 ──
KOREA_LAT_MIN: float = 33.0
KOREA_LAT_MAX: float = 39.0
KOREA_LNG_MIN: float = 124.0
KOREA_LNG_MAX: float = 132.0


class BboxValidationError(Exception):
    """bbox 파라미터 유효성 검증 실패 시 발생하는 예외."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(self.message)


def validate_bbox(
    sw_lat: float,
    sw_lng: float,
    ne_lat: float,
    ne_lng: float,
) -> None:
    """bbox 좌표의 유효성을 검증합니다.

    DESIGN_REFERENCE.md 섹션 5-2 파라미터 규칙:
      - sw_lat < ne_lat, sw_lng < ne_lng
      - 한국 좌표 범위: lat 33~39, lng 124~132

    Args:
        sw_lat: 남서 위도.
        sw_lng: 남서 경도.
        ne_lat: 북동 위도.
        ne_lng: 북동 경도.

    Raises:
        BboxValidationError: 유효성 검증 실패 시.
    """
    if sw_lat >= ne_lat:
        raise BboxValidationError(
            "Invalid bounding box: sw_lat must be less than ne_lat"
        )
    if sw_lng >= ne_lng:
        raise BboxValidationError(
            "Invalid bounding box: sw_lng must be less than ne_lng"
        )

    for label, val, lo, hi in [
        ("sw_lat", sw_lat, KOREA_LAT_MIN, KOREA_LAT_MAX),
        ("ne_lat", ne_lat, KOREA_LAT_MIN, KOREA_LAT_MAX),
        ("sw_lng", sw_lng, KOREA_LNG_MIN, KOREA_LNG_MAX),
        ("ne_lng", ne_lng, KOREA_LNG_MIN, KOREA_LNG_MAX),
    ]:
        if not (lo <= val <= hi):
            raise BboxValidationError(
                f"Coordinates out of Korea bounds "
                f"(lat: {KOREA_LAT_MIN}-{KOREA_LAT_MAX}, "
                f"lng: {KOREA_LNG_MIN}-{KOREA_LNG_MAX})"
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
) -> dict[str, Any]:
    """bbox 내 활성 매장을 조회합니다.

    PostGIS ST_Within + ST_MakeEnvelope로 공간 필터링합니다.

    Args:
        db: 활성 데이터베이스 세션.
        sw_lat: 남서 위도.
        sw_lng: 남서 경도.
        ne_lat: 북동 위도.
        ne_lng: 북동 경도.
        limit: 최대 반환 건수 (1~500, 기본 200).
        offset: 페이지 오프셋.
        keyword: 매장명 검색 키워드 (ILIKE, 선택).

    Returns:
        dict: {"total": int, "data": list[dict]}
    """
    validate_bbox(sw_lat, sw_lng, ne_lat, ne_lng)

    limit = max(1, min(limit, 500))
    offset = max(0, offset)

    # 공통 WHERE 절
    where_clauses = [
        "is_active = true",
        "location IS NOT NULL",
        "ST_Within(location, ST_MakeEnvelope(:sw_lng, :sw_lat, :ne_lng, :ne_lat, 4326))",
    ]
    params: dict[str, Any] = {
        "sw_lat": sw_lat,
        "sw_lng": sw_lng,
        "ne_lat": ne_lat,
        "ne_lng": ne_lng,
        "limit": limit,
        "offset": offset,
    }

    if keyword and keyword.strip():
        where_clauses.append("store_name ILIKE :keyword")
        params["keyword"] = f"%{keyword.strip()[:100]}%"

    where_sql = " AND ".join(where_clauses)

    # 전체 건수
    count_query = text(f"SELECT count(*) FROM stores WHERE {where_sql}")
    count_result = await db.execute(count_query, params)
    total: int = count_result.scalar_one()

    # 데이터 조회
    data_query = text(f"""
        SELECT
            id, store_name, address, road_address,
            latitude, longitude, phone, category,
            source_platform::text AS source_platform, region
        FROM stores
        WHERE {where_sql}
        ORDER BY id
        LIMIT :limit OFFSET :offset
    """)
    data_result = await db.execute(data_query, params)
    rows = data_result.mappings().all()

    return {
        "total": total,
        "data": [dict(row) for row in rows],
    }


async def get_store_by_id(
    db: AsyncSession,
    *,
    store_id: int,
) -> dict[str, Any] | None:
    """단일 매장 상세 정보를 조회합니다.

    Args:
        db: 활성 데이터베이스 세션.
        store_id: 매장 ID.

    Returns:
        dict | None: 매장 데이터 또는 None (미존재).
    """
    query = text("""
        SELECT
            id, store_name, address, road_address,
            latitude, longitude, phone, category,
            description, source_url,
            source_platform::text AS source_platform,
            kakao_place_id, naver_place_id,
            is_active, is_verified, region,
            created_at, updated_at, last_crawled_at
        FROM stores
        WHERE id = :store_id
    """)
    result = await db.execute(query, {"store_id": store_id})
    row = result.mappings().first()

    if row is None:
        return None

    return dict(row)


async def get_store_stats(db: AsyncSession) -> dict[str, Any]:
    """매장 통계를 집계합니다.

    Args:
        db: 활성 데이터베이스 세션.

    Returns:
        dict: total_stores, active_stores, by_region, by_source, last_updated
    """
    # 총/활성 매장 수
    totals_query = text("""
        SELECT
            count(*) AS total_stores,
            count(*) FILTER (WHERE is_active = true) AS active_stores,
            max(updated_at) AS last_updated
        FROM stores
    """)
    totals_result = await db.execute(totals_query)
    totals = totals_result.mappings().one()

    # 지역별 집계
    region_query = text("""
        SELECT region, count(*) AS cnt
        FROM stores
        WHERE is_active = true AND region IS NOT NULL
        GROUP BY region
        ORDER BY cnt DESC
    """)
    region_result = await db.execute(region_query)
    by_region: dict[str, int] = {
        row["region"]: row["cnt"]
        for row in region_result.mappings().all()
    }

    # 소스별 집계
    source_query = text("""
        SELECT source_platform::text AS source_platform, count(*) AS cnt
        FROM stores
        WHERE is_active = true
        GROUP BY source_platform
        ORDER BY cnt DESC
    """)
    source_result = await db.execute(source_query)
    by_source: dict[str, int] = {
        row["source_platform"]: row["cnt"]
        for row in source_result.mappings().all()
    }

    return {
        "total_stores": totals["total_stores"],
        "active_stores": totals["active_stores"],
        "by_region": by_region,
        "by_source": by_source,
        "last_updated": totals["last_updated"],
    }

