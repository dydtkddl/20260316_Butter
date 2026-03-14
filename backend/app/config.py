"""
버터떡 파인더 — 애플리케이션 설정 모듈.

pydantic-settings를 사용하여 .env 파일과 환경변수에서
설정값을 자동 로드합니다.
"""

from functools import lru_cache
from typing import ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """애플리케이션 전역 설정.

    모든 값은 환경변수 또는 프로젝트 루트의 .env 파일에서 로드됩니다.
    하드코딩된 기본값은 개발 편의용이며, 프로덕션에서는 반드시 환경변수로 오버라이드해야 합니다.
    """

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── 데이터베이스 ──
    DATABASE_URL: str = (
        "postgresql+asyncpg://butterttok:ButterTtok2026Secure@localhost:5434/butterttok"
    )

    # ── Redis ──
    REDIS_URL: str = "redis://localhost:6380/0"

    # ── 서버 ──
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    # ── CORS ──
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # ── API 라우팅 ──
    API_V1_PREFIX: str = "/api/v1"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """캐싱된 Settings 싱글턴을 반환합니다.

    Returns:
        Settings: 로드된 애플리케이션 설정 인스턴스.
    """
    return Settings()

