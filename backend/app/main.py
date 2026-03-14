"""
버터떡 파인더 — FastAPI 애플리케이션 진입점.

모든 라우터, 미들웨어, 이벤트 핸들러를 등록합니다.
실행: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import dispose_engine
from app.routers import stores as stores_router
from app.utils.cache import close_redis
from app.utils.errors import register_error_handlers

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """애플리케이션 수명주기 관리.

    시작 시 리소스를 초기화하고, 종료 시 정리합니다.

    Args:
        app: FastAPI 앱 인스턴스.

    Yields:
        None
    """
    # ── startup ──
    yield
    # ── shutdown ──
    await close_redis()
    await dispose_engine()


app = FastAPI(
    title="버터떡 파인더 API",
    description=(
        "전국 버터떡 판매 매장 정보를 제공하는 REST API입니다. "
        "카카오맵 기반 bbox 공간 쿼리, 매장 상세, 통계 엔드포인트를 지원합니다."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 에러 핸들러 ──
register_error_handlers(app)

# ── 라우터 등록 ──
app.include_router(
    stores_router.router,
    prefix=settings.API_V1_PREFIX,
)


# ── 헬스체크 ──
@app.get(
    "/health",
    tags=["system"],
    summary="헬스체크",
    response_model=dict[str, str],
)
async def health_check() -> dict[str, str]:
    """서비스 상태를 확인합니다.

    Returns:
        dict: {"status": "ok"}
    """
    return {"status": "ok"}

