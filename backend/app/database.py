"""
버터떡 파인더 — 비동기 데이터베이스 엔진 및 세션 관리 모듈.

SQLAlchemy 2.0 async API를 사용하여 PostgreSQL+PostGIS에 연결합니다.
FastAPI의 Depends()를 통해 요청 단위 세션을 주입합니다.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

settings = get_settings()

engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)

async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI Depends용 비동기 세션 제너레이터.

    요청마다 새 AsyncSession을 생성하고, 요청 종료 시 자동으로 닫습니다.
    예외 발생 시 롤백 후 세션을 닫습니다.

    Yields:
        AsyncSession: 활성 데이터베이스 세션.
    """
    session = async_session_factory()
    try:
        yield session
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def dispose_engine() -> None:
    """엔진 커넥션 풀을 정리합니다.

    애플리케이션 종료(shutdown) 이벤트에서 호출합니다.
    """
    await engine.dispose()

