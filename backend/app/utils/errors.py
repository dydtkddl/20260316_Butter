"""
버터떡 파인더 — 글로벌 에러 핸들러.

FastAPI 앱에 등록하여 일관된 에러 응답 형식을 보장합니다.
DESIGN_REFERENCE.md 섹션 18-1 에러 코드 체계를 준수합니다.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


def register_error_handlers(app: FastAPI) -> None:
    """FastAPI 앱에 글로벌 에러 핸들러를 등록합니다.

    Args:
        app: FastAPI 애플리케이션 인스턴스.
    """

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        """HTTP 예외를 표준 에러 응답으로 변환합니다.

        Args:
            request: 현재 요청.
            exc: 발생한 HTTP 예외.

        Returns:
            JSONResponse: 표준 에러 형식의 응답.
        """
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": "error",
                "code": exc.status_code,
                "message": str(exc.detail),
                "detail": None,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Pydantic 유효성 검사 실패를 400 에러로 변환합니다.

        Args:
            request: 현재 요청.
            exc: 유효성 검사 예외.

        Returns:
            JSONResponse: 필드별 에러 상세를 포함하는 400 응답.
        """
        errors = []
        for err in exc.errors():
            loc = " → ".join(str(location_part) for location_part in err.get("loc", []))
            errors.append({
                "field": loc,
                "message": err.get("msg", ""),
                "type": err.get("type", ""),
            })

        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "code": 400,
                "message": "요청 파라미터 유효성 검사 실패",
                "detail": errors,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """처리되지 않은 예외를 500 에러로 변환합니다.

        Args:
            request: 현재 요청.
            exc: 발생한 예외.

        Returns:
            JSONResponse: 500 에러 응답.
        """
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "code": 500,
                "message": "Internal server error. Please try again later.",
                "detail": None,
            },
        )
