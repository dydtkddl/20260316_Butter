"""
버터떡 파인더 v1.0 — 네이버 지역 검색 API 수집기

네이버 검색 API의 지역 검색 (GET /v1/search/local.json)을 사용하여
버터떡 관련 매장 데이터를 수집한다.

API 제한사항:
- display 최대 5건/요청, start 최대 1~100
- QPS: 초당 10회
- 일 할당량: 25,000건

좌표계:
- 네이버 API의 mapx/mapy는 경위도 × 10^7 정수 문자열
  (예: mapx=1269798605 → 경도 126.9798605)
- 문서상 KATECH로 안내되어 있으나 실측 결과 경위도×10^7임을 확인 (2026-03-14)

참고: https://developers.naver.com/docs/serviceapi/search/local/local.md
"""

from __future__ import annotations

import logging
import os
from typing import AsyncGenerator

import httpx
from dotenv import load_dotenv

from .base import BaseCollector, StoreItem

# .env 파일 로드
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

# 네이버 지역 검색 API 엔드포인트
NAVER_LOCAL_SEARCH_URL: str = "https://openapi.naver.com/v1/search/local.json"

# 페이지당 결과 수 (API 최대: 5)
DISPLAY_SIZE: int = 5

# 최대 조회 시작점 (start 1~100, display 5 → 최대 100건)
MAX_START: int = 50

# 네이버 좌표 스케일 팩터
# mapx/mapy는 경위도 × 10^7 정수 문자열
_NAVER_COORD_SCALE: float = 10_000_000.0

# 시/도 이름 목록 (주소에서 region 추출용)
_REGION_PREFIXES: tuple[str, ...] = (
    "서울특별시", "부산광역시", "대구광역시", "인천광역시",
    "광주광역시", "대전광역시", "울산광역시", "세종특별자치시",
    "경기도", "강원특별자치도", "충청북도", "충청남도",
    "전북특별자치도", "전라남도", "경상북도", "경상남도", "제주특별자치도",
)


class NaverCollector(BaseCollector):
    """네이버 지역 검색 API 기반 수집기.

    keywords.yaml의 키워드를 순회하며, 각 키워드에 대해
    최대 50건(start 1~46, display 5)까지 조회한다.
    네이버 지역 검색은 좌표 기반이 아닌 텍스트 기반이므로 region 루프 불필요.
    """

    def __init__(self) -> None:
        """초기화. NAVER_CLIENT_ID/SECRET 환경변수를 확인한다."""
        super().__init__(max_concurrent_requests=10)
        self.client_id: str = os.getenv("NAVER_CLIENT_ID", "")
        self.client_secret: str = os.getenv("NAVER_CLIENT_SECRET", "")
        if not self.client_id or self.client_id.startswith("여기에"):
            raise ValueError(
                "NAVER_CLIENT_ID가 .env에 설정되지 않았습니다. "
                "https://developers.naver.com 에서 발급받으세요."
            )
        if not self.client_secret or self.client_secret.startswith("여기에"):
            raise ValueError(
                "NAVER_CLIENT_SECRET이 .env에 설정되지 않았습니다."
            )

    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        """키워드별로 네이버 지역 검색 API를 호출하여 매장 데이터를 yield한다.

        Yields:
            StoreItem: 네이버 API 응답에서 파싱 + 좌표 변환된 매장 데이터
        """
        headers: dict[str, str] = {
            "X-Naver-Client-Id": self.client_id,
            "X-Naver-Client-Secret": self.client_secret,
        }

        async with httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(30.0),
        ) as client:
            for keyword in self.config["keywords"]:
                logger.info("Naver 수집 시작: keyword='%s'", keyword)
                collected_for_keyword: int = 0

                for start in range(1, MAX_START + 1, DISPLAY_SIZE):
                    params: dict[str, str | int] = {
                        "query": keyword,
                        "display": DISPLAY_SIZE,
                        "start": start,
                        "sort": "comment",  # 리뷰 많은 순
                    }

                    try:
                        response: httpx.Response = (
                            await self._rate_limited_request(
                                client, "GET", NAVER_LOCAL_SEARCH_URL,
                                params=params,
                            )
                        )
                        data: dict = response.json()
                    except Exception:
                        logger.exception(
                            "Naver API 호출 실패: keyword='%s', start=%d",
                            keyword, start,
                        )
                        break

                    items: list[dict] = data.get("items", [])
                    if not items:
                        break

                    for item_data in items:
                        parsed: StoreItem = self._parse_item(item_data, keyword)
                        yield parsed
                        collected_for_keyword += 1

                logger.info(
                    "Naver 수집 완료: keyword='%s' → %d건",
                    keyword, collected_for_keyword,
                )

    @staticmethod
    def _parse_item(item_data: dict, keyword: str) -> StoreItem:
        """네이버 API 응답의 단일 item을 StoreItem으로 변환한다.

        mapx/mapy(경위도×10^7)를 실제 경위도로 변환하고,
        주소에서 시/도 지역명을 추출한다.

        Args:
            item_data: 네이버 API items 배열의 단일 요소

        Returns:
            StoreItem: 파싱 + 좌표 변환된 매장 데이터
        """
        # 좌표 변환: 경위도×10^7 → 실제 경위도
        latitude, longitude = NaverCollector._convert_coords(
            item_data.get("mapx"),
            item_data.get("mapy"),
        )

        # 주소에서 region 추출
        address: str = item_data.get("address", "")
        road_address: str = item_data.get("roadAddress", "")
        region: str | None = NaverCollector._extract_region(
            road_address or address
        )

        return StoreItem(
            store_name=item_data.get("title", ""),
            address=address or None,
            road_address=road_address or None,
            latitude=latitude,
            longitude=longitude,
            phone=item_data.get("telephone") or None,
            category="디저트",
            description=item_data.get("description") or None,
            source_url=item_data.get("link") or None,
            source_platform="naver_local",
            kakao_place_id=None,
            naver_place_id=None,
            data_source="api_collector",
            region=region,
            search_keyword=keyword,
        )

    @staticmethod
    def _convert_coords(
        mapx: str | None,
        mapy: str | None,
    ) -> tuple[float | None, float | None]:
        """네이버 좌표(경위도×10^7 정수 문자열)를 실제 경위도로 변환한다.

        네이버 지역 검색 API는 mapx/mapy를 경위도에 10^7을 곱한 정수 문자열로 반환.
        예: mapx='1269798605' → 경도 126.9798605
            mapy='375708344'  → 위도  37.5708344

        Args:
            mapx: 경도 × 10^7 문자열
            mapy: 위도 × 10^7 문자열

        Returns:
            (latitude, longitude) 튜플. 변환 실패 또는 범위 초과 시 (None, None).
        """
        if not mapx or not mapy:
            return None, None
        try:
            lng: float = round(float(mapx) / _NAVER_COORD_SCALE, 7)
            lat: float = round(float(mapy) / _NAVER_COORD_SCALE, 7)

            # 대한민국 범위 검증
            if not (33.0 < lat < 39.0 and 124.0 < lng < 132.0):
                logger.warning(
                    "좌표 범위 초과: mapx=%s, mapy=%s → lat=%.4f, lng=%.4f",
                    mapx, mapy, lat, lng,
                )
                return None, None

            return lat, lng
        except (ValueError, TypeError) as exc:
            logger.warning(
                "좌표 변환 실패: mapx=%s, mapy=%s — %s",
                mapx, mapy, exc,
            )
            return None, None

    @staticmethod
    def _extract_region(address: str) -> str | None:
        """주소 문자열에서 시/도 단위 지역명을 추출한다.

        Args:
            address: 지번 또는 도로명 주소

        Returns:
            시/도 이름 (예: '서울특별시') 또는 None
        """
        for prefix in _REGION_PREFIXES:
            if address.startswith(prefix):
                return prefix
        return None
