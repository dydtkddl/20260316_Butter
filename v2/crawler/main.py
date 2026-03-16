from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from collectors.base import BaseCollector, StoreItem
from collectors.blog_collector import BlogCollector
from collectors.kakao_collector import KakaoCollector
from collectors.naver_collector import NaverCollector
from pipeline.cleaner import clean_item, is_relevant_store
from pipeline.db_writer import DBWriter
from pipeline.geocoder import Geocoder
from utils.notifier import notify_crawl_result

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

LOG_DIR = Path(__file__).resolve().parent / "logs"


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


async def run_collection() -> dict[str, object]:
    geocoder = Geocoder()
    dry_run = _env_flag("CRAWLER_DRY_RUN", False)
    writer = DBWriter(dry_run=dry_run)
    await writer.connect()

    stats: dict[str, object] = {
        "total_collected": 0,
        "total_filtered": 0,
        "total_written": 0,
        "total_inserted": 0,
        "total_updated": 0,
        "total_skipped": 0,
        "total_failed": 0,
        "total_geocoded": 0,
        "by_collector": {},
    }
    by_collector: dict[str, int] = {}

    collectors: list[BaseCollector] = [
        KakaoCollector(),
        NaverCollector(),
    ]

    blog_id = os.getenv("NAVER_BLOG_CLIENT_ID") or os.getenv("NAVER_CLIENT_ID")
    blog_secret = os.getenv("NAVER_BLOG_CLIENT_SECRET") or os.getenv("NAVER_CLIENT_SECRET")
    if blog_id and blog_secret:
        collectors.append(
            BlogCollector(
                client_id=blog_id,
                client_secret=blog_secret,
                rate_limit=float(os.getenv("BLOG_CRAWL_RATE_LIMIT", "1.0")),
                max_pages_per_query=int(os.getenv("BLOG_MAX_PAGES_PER_QUERY", "5")),
                max_queries=int(os.getenv("BLOG_MAX_QUERIES", "0")) or None,
                max_posts=int(os.getenv("BLOG_MAX_POSTS", "0")) or None,
            )
        )

    started_at = asyncio.get_running_loop().time()
    max_items_per_collector = int(os.getenv("CRAWLER_MAX_ITEMS_PER_COLLECTOR", "0"))
    max_total_items = int(os.getenv("CRAWLER_MAX_TOTAL_ITEMS", "0"))

    for collector in collectors:
        collector_name = collector.__class__.__name__
        logger.info("━━━ %s 수집 시작 ━━━", collector_name)
        collector_count = 0

        try:
            async for raw_item in collector.collect():
                if max_total_items and int(stats["total_collected"]) >= max_total_items:
                    logger.info("global item limit reached: %d", max_total_items)
                    break
                if max_items_per_collector and collector_count >= max_items_per_collector:
                    logger.info(
                        "collector item limit reached: %s -> %d",
                        collector_name,
                        max_items_per_collector,
                    )
                    break

                stats["total_collected"] = int(stats["total_collected"]) + 1
                collector_count += 1

                item: StoreItem = clean_item(raw_item)

                if not is_relevant_store(
                    store_name=item.store_name,
                    category=item.category,
                    description=item.description,
                    search_keyword=item.search_keyword,
                ):
                    stats["total_filtered"] = int(stats["total_filtered"]) + 1
                    continue

                if item.latitude is None or item.longitude is None:
                    address = item.road_address or item.address
                    if address:
                        lat, lng = await geocoder.geocode(address)
                        if lat is not None and lng is not None:
                            item = item.model_copy(update={"latitude": lat, "longitude": lng})
                            stats["total_geocoded"] = int(stats["total_geocoded"]) + 1

                if item.latitude is None or item.longitude is None:
                    stats["total_failed"] = int(stats["total_failed"]) + 1
                    continue

                status = await writer.write_with_status(item)
                if status in {"inserted", "updated"}:
                    stats["total_written"] = int(stats["total_written"]) + 1
                if status == "inserted":
                    stats["total_inserted"] = int(stats["total_inserted"]) + 1
                elif status == "updated":
                    stats["total_updated"] = int(stats["total_updated"]) + 1
                elif status == "skipped":
                    stats["total_skipped"] = int(stats["total_skipped"]) + 1
                else:
                    stats["total_failed"] = int(stats["total_failed"]) + 1

                if int(stats["total_collected"]) % 50 == 0:
                    logger.info(
                        "progress collected=%d filtered=%d written=%d inserted=%d updated=%d failed=%d",
                        stats["total_collected"],
                        stats["total_filtered"],
                        stats["total_written"],
                        stats["total_inserted"],
                        stats["total_updated"],
                        stats["total_failed"],
                    )
        except Exception:
            logger.exception("%s 수집 중 에러 발생", collector_name)
        finally:
            close = getattr(collector, "close", None)
            if callable(close):
                await close()

        by_collector[collector_name] = collector_count
        logger.info("━━━ %s 수집 완료: %d건 ━━━", collector_name, collector_count)

    stats["by_collector"] = by_collector

    await writer.invalidate_cache()
    await geocoder.close()
    await writer.close()

    elapsed = asyncio.get_running_loop().time() - started_at
    stats["elapsed_seconds"] = round(elapsed, 2)

    _write_log(stats)

    webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")
    if webhook_url:
        await notify_crawl_result(
            webhook_url,
            stats,
            is_error=int(stats["total_failed"]) > int(stats["total_collected"]) * 0.5
            and int(stats["total_collected"]) > 0,
        )

    logger.info("crawler summary: %s", stats)
    return stats


def _write_log(stats: dict[str, object]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = LOG_DIR / f"crawl_{timestamp}.json"
    log_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("crawl log written: %s", log_path)


def main() -> None:
    result = asyncio.run(run_collection())
    if int(result["total_failed"]) > int(result["total_collected"]) * 0.5 and int(result["total_collected"]) > 0:
        logger.error("failure rate exceeded 50%%")
        sys.exit(1)
    if int(result["total_written"]) == 0:
        logger.error("no rows written")
        sys.exit(1)


if __name__ == "__main__":
    main()
