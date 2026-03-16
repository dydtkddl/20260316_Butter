from __future__ import annotations

import hashlib
import json
import logging
import os
from typing import Final

import httpx
import redis.asyncio as aioredis
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

logger = logging.getLogger(__name__)

KAKAO_ADDRESS_SEARCH_URL: Final[str] = "https://dapi.kakao.com/v2/local/search/address.json"
GEOCODE_CACHE_TTL: Final[int] = 60 * 60 * 24 * 30


class Geocoder:
    def __init__(self) -> None:
        self._api_key = os.getenv("KAKAO_REST_API_KEY", "")
        self._redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._redis: aioredis.Redis | None = None

        if not self._api_key or self._api_key.startswith("여기에"):
            raise ValueError("KAKAO_REST_API_KEY가 .env에 설정되지 않았습니다.")

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(self._redis_url, decode_responses=True)
        return self._redis

    async def geocode(self, address: str) -> tuple[float | None, float | None]:
        if not address or not address.strip():
            return None, None

        address = address.strip()
        cache_key = self._make_cache_key(address)

        try:
            redis_client = await self._get_redis()
            cached = await redis_client.get(cache_key)
            if cached is not None:
                data = json.loads(cached)
                return data["lat"], data["lng"]
        except Exception:
            logger.warning("Redis lookup failed, falling back to API", exc_info=True)

        lat, lng = await self._call_kakao_api(address)

        if lat is not None and lng is not None:
            try:
                redis_client = await self._get_redis()
                await redis_client.set(
                    cache_key,
                    json.dumps({"lat": lat, "lng": lng}),
                    ex=GEOCODE_CACHE_TTL,
                )
            except Exception:
                logger.warning("Redis save failed", exc_info=True)

        return lat, lng

    async def _call_kakao_api(self, address: str) -> tuple[float | None, float | None]:
        headers = {"Authorization": f"KakaoAK {self._api_key}"}
        params = {"query": address}

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
                response = await client.get(
                    KAKAO_ADDRESS_SEARCH_URL,
                    headers=headers,
                    params=params,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            logger.error("Geocoding HTTP error %d for '%s'", exc.response.status_code, address)
            return None, None
        except httpx.RequestError as exc:
            logger.error("Geocoding network error %s for '%s'", exc, address)
            return None, None

        documents = data.get("documents", [])
        if not documents:
            return None, None

        first = documents[0]
        try:
            lat = round(float(first["y"]), 7)
            lng = round(float(first["x"]), 7)
        except (KeyError, ValueError):
            return None, None

        if not (33.0 < lat < 39.0 and 124.0 < lng < 132.0):
            return None, None

        return lat, lng

    @staticmethod
    def _make_cache_key(address: str) -> str:
        return f"geocode:{hashlib.md5(address.encode('utf-8')).hexdigest()}"

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.close()
            self._redis = None

