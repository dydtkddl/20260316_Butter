"""
버터떡 파인더 — /api/v1/stores 라우터.

DESIGN_REFERENCE.md 섹션 5-1 엔드포인트 정의를 준수합니다.
핵심 주의: /stats 라우트를 /{store_id} 위에 등록해야 합니다.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.store import (
    BboxValidationError,
    get_store_by_id,
    get_store_stats,
    get_stores_by_bbox,
)
from app.database import get_db
from app.schemas.store import (
    ErrorResponse,
    StatsResponse,
    StoreDetail,
    StoresListResponse,
)
from app.utils.cache import (
    BBOX_TTL,
    STATS_KEY,
    STATS_TTL,
    cache_get,
    cache_set,
    make_bbox_key,
    now_iso,
)

router = APIRouter(
    prefix="/stores",
    tags=["stores"],
)


# ────────────────────────────────────────────
# GET /api/v1/stores/stats  ← /{store_id} 위에 등록!
# ────────────────────────────────────────────

@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="매장 통계 조회",
    description="전체/활성 매장 수, 지역별·소스별 분포를 반환합니다.",
    responses={500: {"model": ErrorResponse}},
)
async def read_store_stats(
    db: AsyncSession = Depends(get_db),
) -> StatsResponse:
    """매장 통계를 조회합니다.

    Redis 캐시(TTL 600초)를 우선 확인하고, 미스 시 DB에서 집계합니다.

    Args:
        db: DI로 주입된 데이터베이스 세션.

    Returns:
        StatsResponse: 매장 통계 데이터.
    """
    # 캐시 확인
    cached = await cache_get(STATS_KEY)
    if cached is not None:
        return StatsResponse(**cached)

    # DB 집계
    stats = await get_store_stats(db)
    response = StatsResponse(**stats)

    # 캐시 저장
    await cache_set(STATS_KEY, response.model_dump(mode="json"), STATS_TTL)

    return response


# ────────────────────────────────────────────
# GET /api/v1/stores/{store_id}
# ────────────────────────────────────────────

@router.get(
    "/{store_id}",
    response_model=StoreDetail,
    summary="매장 상세 조회",
    description="매장 ID로 단일 매장의 상세 정보를 조회합니다.",
    responses={
        404: {"model": ErrorResponse, "description": "매장 미존재"},
    },
)
async def read_store_detail(
    store_id: int,
    db: AsyncSession = Depends(get_db),
) -> StoreDetail:
    """단일 매장 상세 정보를 조회합니다.

    Args:
        store_id: 매장 ID (path parameter).
        db: DI로 주입된 데이터베이스 세션.

    Returns:
        StoreDetail: 매장 상세 데이터.

    Raises:
        HTTPException: 404 — 매장 미존재 시.
    """
    store = await get_store_by_id(db, store_id=store_id)
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found")
    return StoreDetail(**store)


# ────────────────────────────────────────────
# GET /api/v1/stores  (bbox 쿼리)
# ────────────────────────────────────────────

@router.get(
    "",
    response_model=StoresListResponse,
    summary="bbox 범위 매장 목록 조회",
    description=(
        "지도 뷰포트(bounding box) 내 활성 매장을 반환합니다. "
        "4개의 좌표 파라미터는 모두 필수입니다."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "bbox 유효성 오류"},
    },
)
async def read_stores_by_bbox(
    sw_lat: float = Query(..., ge=33.0, le=39.0, description="남서 위도"),
    sw_lng: float = Query(..., ge=124.0, le=132.0, description="남서 경도"),
    ne_lat: float = Query(..., ge=33.0, le=39.0, description="북동 위도"),
    ne_lng: float = Query(..., ge=124.0, le=132.0, description="북동 경도"),
    limit: int = Query(200, ge=1, le=500, description="최대 반환 건수"),
    offset: int = Query(0, ge=0, description="페이지 오프셋"),
    keyword: str | None = Query(None, max_length=100, description="매장명 검색"),
    db: AsyncSession = Depends(get_db),
) -> StoresListResponse:
    """bbox 내 활성 매장을 조회합니다.

    Redis 캐시(TTL 300초)를 우선 확인하고, 미스 시 PostGIS 공간 쿼리를 실행합니다.

    Args:
        sw_lat: 남서 위도.
        sw_lng: 남서 경도.
        ne_lat: 북동 위도.
        ne_lng: 북동 경도.
        limit: 최대 반환 건수.
        offset: 페이지 오프셋.
        keyword: 매장명 검색 (선택).
        db: DI로 주입된 데이터베이스 세션.

    Returns:
        StoresListResponse: 매장 목록 응답.

    Raises:
        HTTPException: 400 — bbox 유효성 실패 시.
    """
    # 캐시 확인 (keyword가 없을 때만 캐싱)
    cache_key: str | None = None
    if keyword is None and offset == 0:
        cache_key = make_bbox_key(sw_lat, sw_lng, ne_lat, ne_lng, limit)
        cached = await cache_get(cache_key)
        if cached is not None:
            return StoresListResponse(**cached)

    # DB 쿼리
    try:
        result = await get_stores_by_bbox(
            db,
            sw_lat=sw_lat,
            sw_lng=sw_lng,
            ne_lat=ne_lat,
            ne_lng=ne_lng,
            limit=limit,
            offset=offset,
            keyword=keyword,
        )
    except BboxValidationError as e:
        raise HTTPException(status_code=400, detail=e.message) from e

    response = StoresListResponse(
        status="success",
        count=len(result["data"]),
        total=result["total"],
        data=result["data"],
    )

    # 캐시 저장
    if cache_key is not None:
        cache_data = response.model_dump(mode="json")
        cache_data["cached_at"] = now_iso()
        await cache_set(cache_key, cache_data, BBOX_TTL)

    return response

