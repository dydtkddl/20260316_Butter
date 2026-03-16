"""
Kakao Local collector for v2.

Keeps the v1 generator contract while using expanded queries and per-region radius.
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

KAKAO_KEYWORD_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
PAGE_SIZE = 15
MAX_PAGES = 3


class KakaoCollector(BaseCollector):
    def __init__(self) -> None:
        super().__init__(max_concurrent_requests=10)
        self.api_key = os.getenv("KAKAO_REST_API_KEY", "")
        if not self.api_key or self.api_key.startswith("여기에"):
            raise ValueError("KAKAO_REST_API_KEY is missing")

    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        headers = {"Authorization": f"KakaoAK {self.api_key}"}
        queries = self.config.get("search_queries", {}).get("kakao", self.config["keywords"])

        async with httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(30.0),
            http2=True,
        ) as client:
            for keyword in queries:
                for region in self.config["regions"]:
                    region_name = region["name"]
                    radius = int(region.get("radius", self.config["search_radius"]))
                    collected = 0

                    logger.info(
                        "Kakao collect start keyword='%s' region='%s' radius=%sm",
                        keyword,
                        region_name,
                        radius,
                    )

                    for page in range(1, MAX_PAGES + 1):
                        params: dict[str, str | int] = {
                            "query": keyword,
                            "x": str(region["lng"]),
                            "y": str(region["lat"]),
                            "radius": radius,
                            "page": page,
                            "size": PAGE_SIZE,
                        }

                        try:
                            response = await self._rate_limited_request(
                                client,
                                "GET",
                                KAKAO_KEYWORD_SEARCH_URL,
                                params=params,
                            )
                            data = response.json()
                        except Exception:
                            logger.exception(
                                "Kakao API failed keyword='%s' region='%s' page=%d",
                                keyword,
                                region_name,
                                page,
                            )
                            break

                        documents = data.get("documents", [])
                        if not documents:
                            break

                        for doc in documents:
                            yield self._parse_document(doc, region_name, keyword)
                            collected += 1

                        if data.get("meta", {}).get("is_end", True):
                            break

                    logger.info(
                        "Kakao collect done keyword='%s' region='%s' count=%d",
                        keyword,
                        region_name,
                        collected,
                    )

    @staticmethod
    def _parse_document(doc: dict, region_name: str, keyword: str) -> StoreItem:
        latitude = float(doc["y"]) if doc.get("y") else None
        longitude = float(doc["x"]) if doc.get("x") else None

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

