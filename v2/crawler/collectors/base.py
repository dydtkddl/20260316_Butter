"""
v2 crawler base module.

The v2 crawler keeps the v1 runtime contract:
- collectors yield `StoreItem` through `AsyncGenerator`
- config is loaded once in the base class
- collectors use the shared rate-limited request helper
"""

from __future__ import annotations

import asyncio
import logging
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, AsyncGenerator

import httpx
import yaml
from pydantic import BaseModel, field_validator

logger = logging.getLogger(__name__)


class StoreItem(BaseModel):
    store_name: str
    address: str | None = None
    road_address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    phone: str | None = None
    category: str = "디저트"
    description: str | None = None
    source_url: str | None = None
    source_platform: str
    kakao_place_id: str | None = None
    naver_place_id: str | None = None
    data_source: str = "api_collector"
    region: str | None = None
    search_keyword: str | None = None

    @field_validator("store_name", mode="before")
    @classmethod
    def clean_html_from_name(cls, value: str) -> str:
        if not isinstance(value, str):
            return value

        cleaned = re.sub(r"<[^>]+>", "", value)
        cleaned = (
            cleaned.replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
            .replace("&quot;", '"')
            .replace("&#39;", "'")
        )
        return cleaned.strip()


_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "keywords.yaml"


def _flatten_regions(raw_regions: dict[str, list[dict[str, Any]]] | list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(raw_regions, list):
        return raw_regions

    flattened: list[dict[str, Any]] = []
    for entries in raw_regions.values():
        flattened.extend(entries)
    return flattened


def _normalize_config(raw: dict[str, Any]) -> dict[str, Any]:
    keywords = raw.get("keywords", {})
    search_queries = raw.get("search_queries", {})
    strong_keywords = keywords.get("strong", []) if isinstance(keywords, dict) else raw.get("keywords", [])
    soft_keywords = keywords.get("soft", []) if isinstance(keywords, dict) else []
    all_keywords = list(dict.fromkeys([*strong_keywords, *soft_keywords]))

    normalized = {
        "version": raw.get("version", "2.0"),
        "updated": raw.get("updated"),
        "keywords": all_keywords,
        "strong_keywords": strong_keywords,
        "soft_keywords": soft_keywords,
        "search_queries": {
            "kakao": search_queries.get("kakao", all_keywords),
            "naver": search_queries.get("naver", all_keywords),
            "blog": search_queries.get("blog", all_keywords),
        },
        "regions": _flatten_regions(raw.get("regions", [])),
        "search_radius": raw.get("search_radius", 20000),
    }
    return normalized


def load_config() -> dict[str, Any]:
    if not _CONFIG_PATH.exists():
        raise FileNotFoundError(f"Config file not found: {_CONFIG_PATH}")

    with _CONFIG_PATH.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    return _normalize_config(raw)


class BaseCollector(ABC):
    def __init__(self, max_concurrent_requests: int = 10) -> None:
        self.config = load_config()
        self.semaphore = asyncio.Semaphore(max_concurrent_requests)

    async def _rate_limited_request(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        max_retries: int = 3,
        **kwargs: Any,
    ) -> httpx.Response:
        async with self.semaphore:
            last_exception: Exception | None = None

            for attempt in range(max_retries):
                try:
                    response = await client.request(method, url, **kwargs)

                    if response.status_code == 429:
                        wait_seconds = 2 ** attempt
                        logger.warning(
                            "Rate limited on %s. attempt=%d/%d wait=%.1fs",
                            url,
                            attempt + 1,
                            max_retries,
                            wait_seconds,
                        )
                        await asyncio.sleep(wait_seconds)
                        continue

                    response.raise_for_status()
                    return response
                except httpx.HTTPStatusError as exc:
                    last_exception = exc
                    await asyncio.sleep(2**attempt)
                except httpx.RequestError as exc:
                    last_exception = exc
                    await asyncio.sleep(2**attempt)

            raise last_exception if last_exception is not None else RuntimeError("request failed")

    @abstractmethod
    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        ...
