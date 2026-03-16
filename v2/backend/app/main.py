from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import dispose_engine
from app.routers import stores as stores_router
from app.utils.cache import close_redis
from app.utils.errors import register_error_handlers

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    yield
    await close_redis()
    await dispose_engine()


app = FastAPI(
    title="버터떡 파인더 API v2",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)
app.include_router(stores_router.router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["system"], response_model=dict[str, str])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
