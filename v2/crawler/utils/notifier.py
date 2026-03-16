from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger("crawler.notifier")


async def send_discord_webhook(webhook_url: str, payload: dict[str, Any]) -> bool:
    if not webhook_url:
        return False

    embed = {
        "title": payload.get("title", "크롤러 알림"),
        "color": payload.get("color", 0xFF6600),
        "fields": [],
    }
    for key, value in payload.get("fields", {}).items():
        embed["fields"].append({"name": str(key), "value": str(value), "inline": True})
    if payload.get("description"):
        embed["description"] = payload["description"]

    body = {"embeds": [embed]}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(webhook_url, json=body)
            if resp.status_code in (200, 204):
                return True
            logger.warning("Discord webhook response: %d", resp.status_code)
            return False
    except (httpx.ConnectError, httpx.ReadTimeout):
        logger.exception("Discord webhook send failed")
        return False


async def notify_crawl_result(
    webhook_url: str,
    stats: dict[str, Any],
    *,
    is_error: bool = False,
) -> None:
    await send_discord_webhook(
        webhook_url,
        {
            "title": "크롤러 실패 알림" if is_error else "크롤러 실행 완료",
            "color": 0xFF0000 if is_error else 0x00CC66,
            "fields": {
                "수집": stats.get("total_collected", 0),
                "필터": stats.get("total_filtered", 0),
                "신규": stats.get("total_inserted", 0),
                "중복": stats.get("total_updated", 0),
                "실패": stats.get("total_failed", 0),
                "지오코딩": stats.get("total_geocoded", 0),
            },
        },
    )

