"""
버터떡 파인더 v1.0 — 크롤러 스케줄러 엔트리포인트.

매일 KST 03:00, 15:00에 수집을 실행하며 컨테이너 시작 시 1회 즉시 실행한다.
"""

from __future__ import annotations

import asyncio
import logging
import sys

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from main import run_collection

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def run_job() -> None:
    """단일 수집 작업을 동기 래퍼로 실행한다."""
    logger.info("크롤러 스케줄 작업 시작")
    result = asyncio.run(run_collection())
    logger.info("크롤러 스케줄 작업 완료: %s", result)


def register_jobs(scheduler: BlockingScheduler) -> None:
    """03:00, 15:00 KST 수집 작업을 등록한다."""
    for hour in (3, 15):
        scheduler.add_job(
            run_job,
            CronTrigger(hour=hour, minute=0, timezone="Asia/Seoul"),
            id=f"crawl-{hour:02d}00",
            max_instances=1,
            replace_existing=True,
        )


def start_scheduler() -> None:
    """즉시 1회 실행 후 블로킹 스케줄러를 시작한다."""
    run_job()
    scheduler = BlockingScheduler(timezone="Asia/Seoul")
    register_jobs(scheduler)
    logger.info("크롤러 스케줄러 시작: 매일 03:00 / 15:00 Asia/Seoul")
    scheduler.start()


if __name__ == "__main__":
    start_scheduler()
