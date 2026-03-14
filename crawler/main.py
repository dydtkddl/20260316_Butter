"""
버터떡 파인더 v1.0 — 크롤러 메인 실행 모듈

실행 흐름:
1. KakaoCollector로 수집
2. NaverCollector로 수집
3. 각 아이템에 대해: 정제 → 관련성 검증 → (좌표 없으면) 지오코딩 → DB UPSERT
4. 수집 완료 후 Redis 캐시 무효화

실행 방법:
    cd crawler
    python main.py
"""

from __future__ import annotations

import asyncio
import logging
import sys

from collectors.kakao_collector import KakaoCollector
from collectors.naver_collector import NaverCollector
from collectors.base import BaseCollector, StoreItem
from pipeline.cleaner import clean_item, is_relevant_store
from pipeline.geocoder import Geocoder
from pipeline.db_writer import DBWriter

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


async def run_collection() -> dict[str, int]:
    """전체 수집 파이프라인을 실행한다.

    Returns:
        수집 통계 dict: {
            "total_collected": 전체 수집 건수,
            "total_filtered": 관련성 미달 필터링 건수,
            "total_written": DB 적재 성공 건수,
            "total_geocoded": 지오코딩 수행 건수,
            "by_collector": {수집기명: 건수, ...},
        }
    """
    geocoder = Geocoder()
    writer = DBWriter()
    await writer.connect()

    stats: dict[str, int] = {
        "total_collected": 0,
        "total_filtered": 0,
        "total_written": 0,
        "total_geocoded": 0,
    }
    by_collector: dict[str, int] = {}

    # 수집기 목록 (순차 실행)
    collectors: list[BaseCollector] = [
        KakaoCollector(),
        NaverCollector(),
    ]

    for collector in collectors:
        collector_name: str = collector.__class__.__name__
        logger.info("━━━ %s 수집 시작 ━━━", collector_name)
        collector_count: int = 0

        try:
            async for raw_item in collector.collect():
                stats["total_collected"] += 1
                collector_count += 1

                # 1. 정제
                item: StoreItem = clean_item(raw_item)

                # 2. 관련성 필터
                if not is_relevant_store(
                    store_name=item.store_name,
                    category=item.category,
                    description=item.description,
                    search_keyword=getattr(raw_item, 'search_keyword', None),
                ):
                    stats["total_filtered"] += 1
                    logger.debug(
                        "관련성 미달 스킵: %s (keyword: %s)",
                        item.store_name,
                        getattr(raw_item, 'search_keyword', None),
                    )
                    continue    
                # 3. 좌표 없으면 지오코딩 시도
                if item.latitude is None or item.longitude is None:
                    address: str | None = item.road_address or item.address
                    if address:
                        lat, lng = await geocoder.geocode(address)
                        if lat is not None and lng is not None:
                            item = item.model_copy(
                                update={"latitude": lat, "longitude": lng}
                            )
                            stats["total_geocoded"] += 1

                # 4. DB 적재
                success: bool = await writer.write(item)
                if success:
                    stats["total_written"] += 1

                # 진행 상황 로그 (50건마다)
                if stats["total_collected"] % 50 == 0:
                    logger.info(
                        "진행: collected=%d, filtered=%d, written=%d, geocoded=%d",
                        stats["total_collected"],
                        stats["total_filtered"],
                        stats["total_written"],
                        stats["total_geocoded"],
                    )

        except Exception:
            logger.exception("%s 수집 중 에러 발생, 다음 수집기로 계속", collector_name)

        by_collector[collector_name] = collector_count
        logger.info(
            "━━━ %s 수집 완료: %d건 ━━━",
            collector_name, collector_count,
        )

    # 5. Redis 캐시 무효화
    await writer.invalidate_cache()

    # 정리
    await geocoder.close()
    await writer.close()

    stats["by_collector"] = by_collector  # type: ignore[assignment]

    logger.info(
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "  수집 완료 요약\n"
        "  총 수집: %d건\n"
        "  관련성 필터링: %d건\n"
        "  DB 적재: %d건\n"
        "  지오코딩: %d건\n"
        "  수집기별: %s\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        stats["total_collected"],
        stats["total_filtered"],
        stats["total_written"],
        stats["total_geocoded"],
        by_collector,
    )

    return stats


if __name__ == "__main__":
    result = asyncio.run(run_collection())
    # 적재 건수가 0이면 비정상 종료
    if result["total_written"] == 0:
        logger.error("적재된 데이터가 0건입니다. API 키/DB 연결을 확인하세요.")
        sys.exit(1)
