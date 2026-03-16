from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_stats(client: AsyncClient) -> None:
    response = await client.get("/api/v1/stores/stats")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_stores"] == 79
    assert payload["active_stores"] == 79
    assert payload["by_region"]["서울특별시"] >= 1


async def test_bbox(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/stores",
        params={
            "sw_lat": 37.4,
            "sw_lng": 126.8,
            "ne_lat": 37.7,
            "ne_lng": 127.2,
            "limit": 5,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["count"] >= 1


async def test_bbox_invalid(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/stores",
        params={"sw_lat": 38.0, "sw_lng": 126.0, "ne_lat": 37.0, "ne_lng": 127.0},
    )
    assert response.status_code == 400


async def test_search_region_keyword(client: AsyncClient) -> None:
    response = await client.get("/api/v1/stores/search", params={"q": "서울"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["total"] >= 1


async def test_region(client: AsyncClient) -> None:
    response = await client.get("/api/v1/stores/region/서울특별시", params={"limit": 3})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] >= 1
    assert len(payload["data"]) == 3


async def test_detail(client: AsyncClient) -> None:
    response = await client.get("/api/v1/stores/1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == 1
    assert payload["sources"]
    assert "nearby_count" in payload


async def test_detail_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/v1/stores/999999")
    assert response.status_code == 404
