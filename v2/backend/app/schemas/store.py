from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StoreBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_name: str
    address: str | None = None
    road_address: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    phone: str | None = None
    category: str | None = None
    source_platform: str
    region: str | None = None
    confidence_score: float = 0.5


class StoreDetail(StoreBase):
    description: str | None = None
    source_url: str | None = None
    kakao_place_id: str | None = None
    naver_place_id: str | None = None
    is_active: bool
    is_verified: bool
    is_stale: bool = False
    alias_names: list[str] = Field(default_factory=list)
    menu_keywords: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    last_crawled_at: datetime
    last_verified_at: datetime | None = None


class StoreSource(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_platform: str
    source_url: str | None = None
    source_place_id: str | None = None
    raw_name: str | None = None
    raw_address: str | None = None
    crawled_at: datetime
    is_primary: bool = False


class StoreDetailResponse(StoreDetail):
    sources: list[StoreSource] = Field(default_factory=list)
    nearby_count: int = 0


class StoresListResponse(BaseModel):
    status: str = "success"
    count: int
    total: int
    data: list[StoreBase] = Field(default_factory=list)
    cached_at: datetime | None = None


class StoreSearchResponse(BaseModel):
    status: str = "success"
    count: int
    total: int
    query: str
    data: list[StoreBase] = Field(default_factory=list)


class StatsResponse(BaseModel):
    total_stores: int
    active_stores: int
    by_region: dict[str, int] = Field(default_factory=dict)
    by_source: dict[str, int] = Field(default_factory=dict)
    avg_confidence: float = 0.0
    stale_count: int = 0
    last_updated: datetime | None = None


class ErrorResponse(BaseModel):
    status: str = "error"
    code: int
    message: str
    detail: Any | None = None

