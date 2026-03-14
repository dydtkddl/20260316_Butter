"""
버터떡 파인더 — Pydantic v2 요청/응답 스키마.

DESIGN_REFERENCE.md 섹션 5-4 응답 형식을 정확히 준수합니다.
모든 API 엔드포인트는 이 모듈의 모델을 사용하여 직렬화합니다.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# ────────────────────────────────────────────
# 매장 기본 스키마
# ────────────────────────────────────────────

class StoreBase(BaseModel):
    """매장 목록 조회 시 반환되는 기본 필드 세트.

    bbox 쿼리 결과의 각 아이템에 해당합니다.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="매장 고유 ID (BIGSERIAL)")
    store_name: str = Field(..., description="매장명")
    address: str | None = Field(None, description="지번 주소")
    road_address: str | None = Field(None, description="도로명 주소")
    latitude: Decimal | None = Field(None, description="위도 (WGS84)")
    longitude: Decimal | None = Field(None, description="경도 (WGS84)")
    phone: str | None = Field(None, description="전화번호")
    category: str | None = Field(None, description="카테고리")
    source_platform: str = Field(..., description="수집 소스 (kakao_local, naver_local 등)")
    region: str | None = Field(None, description="시/도 단위 지역")


class StoreDetail(StoreBase):
    """단일 매장 상세 조회 시 반환되는 확장 필드 세트.

    StoreBase의 모든 필드에 추가 메타데이터를 포함합니다.
    """

    description: str | None = Field(None, description="매장 설명")
    source_url: str | None = Field(None, description="원본 출처 URL")
    kakao_place_id: str | None = Field(None, description="카카오맵 장소 ID")
    naver_place_id: str | None = Field(None, description="네이버 플레이스 ID")
    is_active: bool = Field(..., description="활성 상태")
    is_verified: bool = Field(..., description="검증 여부")
    created_at: datetime = Field(..., description="최초 수집 시각")
    updated_at: datetime = Field(..., description="최종 갱신 시각")
    last_crawled_at: datetime = Field(..., description="마지막 크롤링 시각")


# ────────────────────────────────────────────
# 목록 응답
# ────────────────────────────────────────────

class StoresListResponse(BaseModel):
    """매장 목록 API 응답 래퍼.

    DESIGN_REFERENCE.md 섹션 5-4의 성공 응답 형식을 준수합니다.
    """

    status: str = Field(default="success", description="응답 상태")
    count: int = Field(..., description="현재 페이지 데이터 건수")
    total: int = Field(..., description="조건에 맞는 전체 건수")
    data: list[StoreBase] = Field(default_factory=list, description="매장 목록")
    cached_at: datetime | None = Field(None, description="캐시 생성 시각 (캐시 히트 시)")


# ────────────────────────────────────────────
# 통계 응답
# ────────────────────────────────────────────

class StatsResponse(BaseModel):
    """매장 통계 API 응답.

    /api/v1/stores/stats 엔드포인트에서 사용합니다.
    """

    total_stores: int = Field(..., description="전체 매장 수")
    active_stores: int = Field(..., description="활성 매장 수")
    by_region: dict[str, int] = Field(
        default_factory=dict, description="지역별 매장 수"
    )
    by_source: dict[str, int] = Field(
        default_factory=dict, description="수집 소스별 매장 수"
    )
    last_updated: datetime | None = Field(None, description="가장 최근 갱신 시각")


# ────────────────────────────────────────────
# 에러 응답
# ────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """API 에러 응답.

    DESIGN_REFERENCE.md 섹션 5-4의 에러 응답 형식을 준수합니다.
    """

    status: str = Field(default="error", description="응답 상태 (항상 'error')")
    code: int = Field(..., description="HTTP 상태 코드")
    message: str = Field(..., description="에러 메시지")
    detail: Any | None = Field(None, description="추가 에러 상세 (선택)")

