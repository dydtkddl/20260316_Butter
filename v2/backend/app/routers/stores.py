from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.store import (
    BboxValidationError,
    get_nearby_count,
    get_store_by_id,
    get_store_sources,
    get_store_stats,
    get_stores_by_bbox,
    get_stores_by_region,
    search_stores,
)
from app.database import get_db
from app.schemas.store import (
    ErrorResponse,
    StatsResponse,
    StoreDetailResponse,
    StoreSearchResponse,
    StoreSource,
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

router = APIRouter(prefix="/stores", tags=["stores"])


@router.get(
    "/stats",
    response_model=StatsResponse,
    responses={500: {"model": ErrorResponse}},
)
async def read_store_stats(db: AsyncSession = Depends(get_db)) -> StatsResponse:
    cached = await cache_get(STATS_KEY)
    if cached is not None:
        return StatsResponse(**cached)

    stats = await get_store_stats(db)
    await cache_set(STATS_KEY, stats, STATS_TTL)
    return StatsResponse(**stats)


@router.get(
    "/search",
    response_model=StoreSearchResponse,
    responses={400: {"model": ErrorResponse}},
)
async def read_store_search(
    q: str = Query(..., min_length=1, max_length=100, description="검색어"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> StoreSearchResponse:
    result = await search_stores(db, query=q, limit=limit, offset=offset)
    return StoreSearchResponse(
        count=len(result["data"]),
        total=result["total"],
        query=q,
        data=result["data"],
    )


@router.get(
    "/region/{region_name}",
    response_model=StoresListResponse,
    responses={500: {"model": ErrorResponse}},
)
async def read_region_stores(
    region_name: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> StoresListResponse:
    result = await get_stores_by_region(
        db,
        region_name=region_name,
        limit=limit,
        offset=offset,
    )
    return StoresListResponse(
        count=len(result["data"]),
        total=result["total"],
        data=result["data"],
    )


@router.get(
    "/{store_id}",
    response_model=StoreDetailResponse,
    responses={404: {"model": ErrorResponse}},
)
async def read_store_detail(
    store_id: int,
    db: AsyncSession = Depends(get_db),
) -> StoreDetailResponse:
    store = await get_store_by_id(db, store_id=store_id)
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found")

    sources = await get_store_sources(db, store_id=store_id)
    nearby_count = 0
    if store["latitude"] is not None and store["longitude"] is not None:
        nearby_count = await get_nearby_count(
            db,
            latitude=float(store["latitude"]),
            longitude=float(store["longitude"]),
        )

    return StoreDetailResponse(
        **store,
        sources=[StoreSource(**source) for source in sources],
        nearby_count=max(0, nearby_count - 1),
    )


@router.get(
    "",
    response_model=StoresListResponse,
    responses={400: {"model": ErrorResponse}},
)
async def read_stores_by_bbox(
    sw_lat: float = Query(..., ge=33.0, le=39.0),
    sw_lng: float = Query(..., ge=124.0, le=132.0),
    ne_lat: float = Query(..., ge=33.0, le=39.0),
    ne_lng: float = Query(..., ge=124.0, le=132.0),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    keyword: str | None = Query(None, max_length=100),
    category: str | None = Query(None, max_length=100),
    source_platform: str | None = Query(None, max_length=50),
    min_confidence: float | None = Query(None, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_db),
) -> StoresListResponse:
    cache_key: str | None = None
    if (
        keyword is None
        and category is None
        and source_platform is None
        and min_confidence is None
        and offset == 0
    ):
        cache_key = make_bbox_key(sw_lat, sw_lng, ne_lat, ne_lng, limit)
        cached = await cache_get(cache_key)
        if cached is not None:
            return StoresListResponse(**cached)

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
            category=category,
            source_platform=source_platform,
            min_confidence=min_confidence,
        )
    except BboxValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.message) from exc

    response = StoresListResponse(
        count=len(result["data"]),
        total=result["total"],
        data=result["data"],
    )

    if cache_key is not None:
        cache_payload = response.model_dump(mode="json")
        cache_payload["cached_at"] = now_iso()
        await cache_set(cache_key, cache_payload, BBOX_TTL)

    return response
