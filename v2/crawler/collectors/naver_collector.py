"""
Naver local search collector for v2.

Still follows the v1 collector contract and keeps keyword-first collection.
"""

from __future__ import annotations

import logging
import os
from typing import AsyncGenerator

import httpx
from dotenv import load_dotenv

from .base import BaseCollector, StoreItem

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

NAVER_LOCAL_SEARCH_URL = "https://openapi.naver.com/v1/search/local.json"
DISPLAY_SIZE = 5
MAX_START = 50
_NAVER_COORD_SCALE = 10_000_000.0
_REGION_PREFIXES: tuple[str, ...] = (
    "서울특별시", "부산광역시", "대구광역시", "인천광역시",
    "광주광역시", "대전광역시", "울산광역시", "세종특별자치시",
    "경기도", "강원특별자치도", "충청북도", "충청남도",
    "전북특별자치도", "전라남도", "경상북도", "경상남도", "제주특별자치도",
)


class NaverCollector(BaseCollector):
    def __init__(self) -> None:
        super().__init__(max_concurrent_requests=10)
        self.client_id = os.getenv("NAVER_CLIENT_ID", "")
        self.client_secret = os.getenv("NAVER_CLIENT_SECRET", "")
        if not self.client_id or self.client_id.startswith("여기에"):
            raise ValueError("NAVER_CLIENT_ID is missing")
        if not self.client_secret or self.client_secret.startswith("여기에"):
            raise ValueError("NAVER_CLIENT_SECRET is missing")

    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        headers = {
            "X-Naver-Client-Id": self.client_id,
            "X-Naver-Client-Secret": self.client_secret,
        }
        queries = self.config.get("search_queries", {}).get("naver", self.config["keywords"])

        async with httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(30.0),
        ) as client:
            for keyword in queries:
                collected = 0
                logger.info("Naver collect start keyword='%s'", keyword)

                for start in range(1, MAX_START + 1, DISPLAY_SIZE):
                    params: dict[str, str | int] = {
                        "query": keyword,
                        "display": DISPLAY_SIZE,
                        "start": start,
                        "sort": "comment",
                    }

                    try:
                        response = await self._rate_limited_request(
                            client,
                            "GET",
                            NAVER_LOCAL_SEARCH_URL,
                            params=params,
                        )
                        data = response.json()
                    except Exception:
                        logger.exception(
                            "Naver API failed keyword='%s' start=%d",
                            keyword,
                            start,
                        )
                        break

                    items = data.get("items", [])
                    if not items:
                        break

                    for item_data in items:
                        yield self._parse_item(item_data, keyword)
                        collected += 1

                logger.info("Naver collect done keyword='%s' count=%d", keyword, collected)

    @staticmethod
    def _parse_item(item_data: dict, keyword: str) -> StoreItem:
        latitude, longitude = NaverCollector._convert_coords(
            item_data.get("mapx"),
            item_data.get("mapy"),
        )
        address = item_data.get("address", "")
        road_address = item_data.get("roadAddress", "")
        region = NaverCollector._extract_region(road_address or address)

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
        if not mapx or not mapy:
            return None, None
        try:
            lng = round(float(mapx) / _NAVER_COORD_SCALE, 7)
            lat = round(float(mapy) / _NAVER_COORD_SCALE, 7)
            if not (33.0 < lat < 39.0 and 124.0 < lng < 132.0):
                return None, None
            return lat, lng
        except (ValueError, TypeError):
            return None, None

    @staticmethod
    def _extract_region(address: str) -> str | None:
        for prefix in _REGION_PREFIXES:
            if address.startswith(prefix):
                return prefix
        return None

