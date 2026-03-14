"""
버터떡 파인더 v1.0 — 카카오 로컬 API 수집기

카카오 로컬 키워드 검색 API (GET /v2/local/search/keyword.json)를 사용하여
버터떡 관련 매장 데이터를 수집한다.

API 제한사항:
- 페이지당 최대 15건, pageable_count 최대 45건 (3페이지)
- QPS: 초당 10회 (Semaphore로 제어)
- 일 할당량: 무료 30만 건

참고: https://developers.kakao.com/docs/latest/ko/local/dev-guide#search-by-keyword
"""

from __future__ import annotations

import logging
import os
from typing import AsyncGenerator

import httpx
from dotenv import load_dotenv

from .base import BaseCollector, StoreItem

# .env 파일 로드 (프로젝트 루트의 .env)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

# 카카오 로컬 키워드 검색 API 엔드포인트
KAKAO_KEYWORD_SEARCH_URL: str = "https://dapi.kakao.com/v2/local/search/keyword.json"

# 페이지당 결과 수 (API 최대: 15)
PAGE_SIZE: int = 15

# 최대 페이지 수 (pageable_count 최대 45건 = 3페이지)
MAX_PAGES: int = 3


class KakaoCollector(BaseCollector):
    """카카오 로컬 키워드 검색 API 기반 수집기.

    keywords.yaml의 키워드 × 지역 조합을 순회하며,
    각 조합에 대해 최대 3페이지(45건)까지 조회한다.
    """

    def __init__(self) -> None:
        """초기화. KAKAO_REST_API_KEY 환경변수를 확인한다."""
        super().__init__(max_concurrent_requests=10)
        self.api_key: str = os.getenv("KAKAO_REST_API_KEY", "")
        if not self.api_key or self.api_key.startswith("여기에"):
            raise ValueError(
                "KAKAO_REST_API_KEY가 .env에 설정되지 않았습니다. "
                "https://developers.kakao.com 에서 발급받으세요."
            )

    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        """키워드 × 지역 조합으로 카카오 로컬 API를 호출하여 매장 데이터를 yield한다.

        Yields:
            StoreItem: 카카오 API 응답에서 파싱된 매장 데이터
        """
        headers: dict[str, str] = {"Authorization": f"KakaoAK {self.api_key}"}

        async with httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(30.0),
            http2=True,
        ) as client:
            for keyword in self.config["keywords"]:
                for region in self.config["regions"]:
                    region_name: str = region["name"]
                    logger.info(
                        "Kakao 수집 시작: keyword='%s', region='%s'",
                        keyword, region_name,
                    )

                    collected_in_combo: int = 0

                    for page in range(1, MAX_PAGES + 1):
                        params: dict[str, str | int] = {
                            "query": keyword,
                            "x": str(region["lng"]),
                            "y": str(region["lat"]),
                            "radius": self.config["search_radius"],
                            "page": page,
                            "size": PAGE_SIZE,
                        }

                        try:
                            response: httpx.Response = (
                                await self._rate_limited_request(
                                    client, "GET", KAKAO_KEYWORD_SEARCH_URL,
                                    params=params,
                                )
                            )
                            data: dict = response.json()
                        except Exception:
                            logger.exception(
                                "Kakao API 호출 실패: keyword='%s', region='%s', page=%d",
                                keyword, region_name, page,
                            )
                            break

                        documents: list[dict] = data.get("documents", [])
                        if not documents:
                            break

                        for doc in documents:
                            item: StoreItem = self._parse_document(
                                doc, region_name, keyword,
                            )
                            yield item
                            collected_in_combo += 1

                        # 마지막 페이지 확인
                        meta: dict = data.get("meta", {})
                        if meta.get("is_end", True):
                            break

                    logger.info(
                        "Kakao 수집 완료: keyword='%s', region='%s' → %d건",
                        keyword, region_name, collected_in_combo,
                    )

    @staticmethod
    def _parse_document(doc: dict, region_name: str, keyword: str) -> StoreItem:
        """카카오 API 응답의 단일 document를 StoreItem으로 변환한다.

        주의: 카카오 API에서 x = 경도(longitude), y = 위도(latitude)이다.
              변수명과 직관이 반대이므로 매핑에 주의.

        Args:
            doc: 카카오 API documents 배열의 단일 요소
            region_name: 검색에 사용한 지역명

        Returns:
            StoreItem: 파싱된 매장 데이터
        """
        # 좌표 파싱: x=경도, y=위도 (카카오 API 규칙)
        latitude: float | None = None
        longitude: float | None = None
        if doc.get("y"):
            latitude = float(doc["y"])
        if doc.get("x"):
            longitude = float(doc["x"])

        return StoreItem(
            store_name=doc.get("place_name", ""),
            address=doc.get("address_name"),
            road_address=doc.get("road_address_name"),
            latitude=latitude,
            longitude=longitude,
            phone=doc.get("phone") or None,
            category=doc.get("category_group_name") or "디저트",
            description=None,
            source_url=doc.get("place_url"),
            source_platform="kakao_local",
            kakao_place_id=doc.get("id"),
            naver_place_id=None,
            data_source="api_collector",
            region=region_name,
            search_keyword=keyword,
        )

