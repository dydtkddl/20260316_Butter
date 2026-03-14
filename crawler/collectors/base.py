"""
버터떡 파인더 v1.0 — 수집기 베이스 모듈

StoreItem: 수집된 매장 데이터의 공통 스키마 (Pydantic v2)
BaseCollector: 모든 수집기의 추상 베이스 클래스
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import AsyncGenerator

import httpx
import yaml
from pydantic import BaseModel, field_validator

logger = logging.getLogger(__name__)


class StoreItem(BaseModel):
    """수집된 매장 데이터의 공통 스키마.

    모든 수집기(Kakao, Naver 등)는 이 모델로 데이터를 정규화하여 yield한다.
    DB 적재 전 pipeline/cleaner.py에서 추가 정제를 거친다.
    """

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
    def clean_html_from_name(cls, v: str) -> str:
        """매장명에서 HTML 태그 및 엔티티를 제거한다.

        네이버 API는 검색 키워드를 <b>태그로 감싸서 반환하므로,
        이를 제거하지 않으면 DB에 '<b>버터떡</b> 가게'처럼 저장된다.
        """
        if not isinstance(v, str):
            return v
        # HTML 태그 제거
        cleaned: str = re.sub(r"<[^>]+>", "", v)
        # HTML 엔티티 치환
        cleaned = (
            cleaned.replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
            .replace("&quot;", '"')
            .replace("&#39;", "'")
        )
        return cleaned.strip()


# keywords.yaml 파일 경로 (이 파일 기준 상대 경로)
_CONFIG_PATH: Path = Path(__file__).resolve().parent.parent / "config" / "keywords.yaml"


class BaseCollector(ABC):
    """모든 수집기의 추상 베이스 클래스.

    제공 기능:
    - keywords.yaml 설정 로드
    - QPS 제한 준수 HTTP 요청 (지수 백오프 재시도)

    서브클래스는 collect() 메서드를 구현하여 StoreItem을 yield해야 한다.
    """

    def __init__(self, max_concurrent_requests: int = 10) -> None:
        """초기화.

        Args:
            max_concurrent_requests: 동시 HTTP 요청 최대 수 (Semaphore 크기)
        """
        self.config: dict = self._load_config()
        self.semaphore: asyncio.Semaphore = asyncio.Semaphore(max_concurrent_requests)

    @staticmethod
    def _load_config() -> dict:
        """keywords.yaml 설정 파일을 로드한다.

        Returns:
            keywords, regions, search_radius 등을 포함하는 dict

        Raises:
            FileNotFoundError: keywords.yaml이 존재하지 않을 때
        """
        if not _CONFIG_PATH.exists():
            raise FileNotFoundError(f"설정 파일을 찾을 수 없습니다: {_CONFIG_PATH}")

        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            config: dict = yaml.safe_load(f)

        # 필수 키 검증
        for required_key in ("keywords", "regions", "search_radius"):
            if required_key not in config:
                raise ValueError(f"설정 파일에 '{required_key}' 키가 없습니다.")

        return config

    async def _rate_limited_request(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        max_retries: int = 3,
        **kwargs,
    ) -> httpx.Response:
        """QPS 제한을 준수하며 HTTP 요청을 실행한다.

        - Semaphore로 동시 요청 수 제한
        - HTTP 429(Rate Limit) 시 지수 백오프 재시도
        - 네트워크 에러 시 지수 백오프 재시도

        Args:
            client: httpx 비동기 클라이언트
            method: HTTP 메서드 ("GET", "POST" 등)
            url: 요청 URL
            max_retries: 최대 재시도 횟수
            **kwargs: httpx.request()에 전달할 추가 인자

        Returns:
            httpx.Response 객체

        Raises:
            httpx.HTTPStatusError: max_retries 초과 후에도 실패 시
            httpx.RequestError: max_retries 초과 후에도 네트워크 에러 시
        """
        async with self.semaphore:
            last_exception: Exception | None = None

            for attempt in range(max_retries):
                try:
                    response: httpx.Response = await client.request(
                        method, url, **kwargs
                    )

                    # Rate Limit (429) → 백오프 후 재시도
                    if response.status_code == 429:
                        wait_seconds: float = 2 ** attempt
                        logger.warning(
                            "Rate limited (429) on %s. "
                            "Attempt %d/%d, waiting %.1fs...",
                            url, attempt + 1, max_retries, wait_seconds,
                        )
                        await asyncio.sleep(wait_seconds)
                        continue

                    response.raise_for_status()
                    return response

                except httpx.HTTPStatusError as exc:
                    last_exception = exc
                    wait_seconds = 2 ** attempt
                    logger.warning(
                        "HTTP %d on %s. Attempt %d/%d, waiting %.1fs...",
                        exc.response.status_code, url,
                        attempt + 1, max_retries, wait_seconds,
                    )
                    await asyncio.sleep(wait_seconds)

                except httpx.RequestError as exc:
                    last_exception = exc
                    wait_seconds = 2 ** attempt
                    logger.warning(
                        "Network error on %s: %s. Attempt %d/%d, waiting %.1fs...",
                        url, str(exc),
                        attempt + 1, max_retries, wait_seconds,
                    )
                    await asyncio.sleep(wait_seconds)

            # 모든 재시도 실패
            logger.error(
                "All %d attempts failed for %s. Last error: %s",
                max_retries, url, last_exception,
            )
            raise last_exception  # type: ignore[misc]

    @abstractmethod
    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        """매장 데이터를 수집하여 StoreItem을 yield한다.

        서브클래스에서 반드시 구현해야 한다.

        Yields:
            StoreItem: 정규화된 매장 데이터
        """
        ...  # pragma: no cover

