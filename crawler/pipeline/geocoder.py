"""
버터떡 파인더 v1.0 — 지오코딩 모듈

좌표(latitude/longitude)가 없는 매장 데이터에 대해
카카오 REST Geocoding API를 호출하여 주소 → 좌표 변환을 수행한다.

Redis 캐싱:
- 키: geocode:{md5(address)} → 값: {"lat": float, "lng": float}
- TTL: 30일 (동일 주소는 좌표가 변하지 않으므로 장기 캐싱)
- 카카오 API 일 30만 건 할당량 절약 목적

참고: https://developers.kakao.com/docs/latest/ko/local/dev-guide#address-coord
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from typing import Final

import httpx
import redis.asyncio as aioredis
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

# 카카오 주소 검색(지오코딩) API 엔드포인트
KAKAO_ADDRESS_SEARCH_URL: Final[str] = (
    "https://dapi.kakao.com/v2/local/search/address.json"
)

# Redis 캐시 TTL: 30일 (초 단위)
GEOCODE_CACHE_TTL: Final[int] = 60 * 60 * 24 * 30


class Geocoder:
    """카카오 REST Geocoding API + Redis 캐시 기반 지오코더.

    사용 패턴:
        geocoder = Geocoder()
        lat, lng = await geocoder.geocode("서울특별시 마포구 동교로46길 28")
        await geocoder.close()
    """

    def __init__(self) -> None:
        """초기화. 환경변수에서 API 키와 Redis URL을 로드한다."""
        self._api_key: str = os.getenv("KAKAO_REST_API_KEY", "")
        self._redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._redis: aioredis.Redis | None = None

        if not self._api_key or self._api_key.startswith("여기에"):
            raise ValueError(
                "KAKAO_REST_API_KEY가 .env에 설정되지 않았습니다."
            )

    async def _get_redis(self) -> aioredis.Redis:
        """Redis 연결을 lazy하게 생성/반환한다.

        Returns:
            aioredis.Redis 클라이언트 인스턴스
        """
        if self._redis is None:
            self._redis = aioredis.from_url(
                self._redis_url, decode_responses=True,
            )
        return self._redis

    async def geocode(self, address: str) -> tuple[float | None, float | None]:
        """주소를 좌표(latitude, longitude)로 변환한다.

        1. Redis 캐시 확인 → 히트 시 즉시 반환
        2. 캐시 미스 → 카카오 API 호출 → 결과 캐싱 후 반환

        Args:
            address: 지번 또는 도로명 주소

        Returns:
            (latitude, longitude) 튜플. 변환 실패 시 (None, None).
        """
        if not address or not address.strip():
            return None, None

        address = address.strip()

        # 캐시 키 생성: geocode:{md5(address)}
        cache_key: str = self._make_cache_key(address)

        # 1. Redis 캐시 확인
        try:
            redis_client: aioredis.Redis = await self._get_redis()
            cached: str | None = await redis_client.get(cache_key)
            if cached is not None:
                data: dict = json.loads(cached)
                logger.debug("Geocode 캐시 히트: '%s'", address)
                return data["lat"], data["lng"]
        except Exception:
            logger.warning("Redis 연결/조회 실패, API 직접 호출로 전환", exc_info=True)

        # 2. 카카오 API 호출
        lat, lng = await self._call_kakao_api(address)

        # 3. 결과 캐싱 (좌표 존재 시에만)
        if lat is not None and lng is not None:
            try:
                redis_client = await self._get_redis()
                cache_value: str = json.dumps({"lat": lat, "lng": lng})
                await redis_client.set(cache_key, cache_value, ex=GEOCODE_CACHE_TTL)
                logger.debug("Geocode 캐시 저장: '%s'", address)
            except Exception:
                logger.warning("Redis 캐시 저장 실패", exc_info=True)

        return lat, lng

    async def _call_kakao_api(
        self, address: str,
    ) -> tuple[float | None, float | None]:
        """카카오 주소 검색 API를 호출한다.

        Args:
            address: 검색할 주소 문자열

        Returns:
            (latitude, longitude) 튜플. 결과 없음/에러 시 (None, None).
        """
        headers: dict[str, str] = {
            "Authorization": f"KakaoAK {self._api_key}",
        }
        params: dict[str, str] = {"query": address}

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
                response: httpx.Response = await client.get(
                    KAKAO_ADDRESS_SEARCH_URL,
                    headers=headers,
                    params=params,
                )
                response.raise_for_status()
                data: dict = response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(
                "카카오 Geocoding API HTTP 에러: %d — '%s'",
                exc.response.status_code, address,
            )
            return None, None
        except httpx.RequestError as exc:
            logger.error(
                "카카오 Geocoding API 네트워크 에러: %s — '%s'",
                exc, address,
            )
            return None, None

        documents: list[dict] = data.get("documents", [])
        if not documents:
            logger.info("Geocoding 결과 없음: '%s'", address)
            return None, None

        # 첫 번째 결과 사용 (가장 관련도 높음)
        first: dict = documents[0]

        # 카카오 API: x = 경도, y = 위도
        try:
            lat: float = round(float(first["y"]), 7)
            lng: float = round(float(first["x"]), 7)
        except (KeyError, ValueError) as exc:
            logger.error("Geocoding 응답 파싱 실패: %s — '%s'", exc, address)
            return None, None

        # 대한민국 범위 검증
        if not (33.0 < lat < 39.0 and 124.0 < lng < 132.0):
            logger.warning(
                "Geocoding 범위 초과: '%s' → lat=%.4f, lng=%.4f",
                address, lat, lng,
            )
            return None, None

        return lat, lng

    @staticmethod
    def _make_cache_key(address: str) -> str:
        """주소 문자열로부터 Redis 캐시 키를 생성한다.

        Args:
            address: 주소 문자열

        Returns:
            'geocode:{md5_hex}' 형태의 캐시 키
        """
        address_hash: str = hashlib.md5(address.encode("utf-8")).hexdigest()
        return f"geocode:{address_hash}"

    async def close(self) -> None:
        """Redis 연결을 정리한다."""
        if self._redis is not None:
            await self._redis.close()
            self._redis = None

