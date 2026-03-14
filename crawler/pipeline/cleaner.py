"""
버터떡 파인더 v1.0 — 데이터 정제 파이프라인

수집기(KakaoCollector, NaverCollector)가 yield한 StoreItem을
DB 적재 전에 정규화하는 모듈.

정제 항목:
1. 매장명: 다중 공백 제거, 앞뒤 공백 trim
2. 주소: 다중 공백 제거, 앞뒤 공백 trim
3. 전화번호: 숫자+하이픈만 유지, 8자리 미만 무효 처리
4. region: 미설정 시 주소에서 시/도 자동 추출
"""

from __future__ import annotations

import logging
import re

from collectors.base import StoreItem

logger = logging.getLogger(__name__)

# 시/도 이름 목록 (주소에서 region 추출용)
_REGION_PREFIXES: tuple[str, ...] = (
    "서울특별시", "부산광역시", "대구광역시", "인천광역시",
    "광주광역시", "대전광역시", "울산광역시", "세종특별자치시",
    "경기도", "강원특별자치도", "충청북도", "충청남도",
    "전북특별자치도", "전라남도", "경상북도", "경상남도", "제주특별자치도",
)

# 전화번호에서 허용할 문자 패턴 (숫자, 하이픈)
_PHONE_PATTERN: re.Pattern = re.compile(r"[^\d\-]")

# 유효한 전화번호 최소 길이 (하이픈 제외 숫자 기준)
_MIN_PHONE_DIGITS: int = 8


def clean_item(item: StoreItem) -> StoreItem:
    """StoreItem의 각 필드를 정규화한다.

    원본 StoreItem을 변경하지 않고 새 인스턴스를 반환한다.

    Args:
        item: 수집기에서 yield된 원본 StoreItem

    Returns:
        정제된 새 StoreItem 인스턴스
    """
    cleaned_data: dict = item.model_dump()

    # 1. 매장명 정제: 다중 공백 → 단일 공백
    cleaned_data["store_name"] = _normalize_whitespace(
        cleaned_data["store_name"]
    )

    # 2. 주소 정제
    if cleaned_data["address"]:
        cleaned_data["address"] = _normalize_whitespace(
            cleaned_data["address"]
        )
    if cleaned_data["road_address"]:
        cleaned_data["road_address"] = _normalize_whitespace(
            cleaned_data["road_address"]
        )

    # 3. 전화번호 정규화
    cleaned_data["phone"] = _normalize_phone(cleaned_data["phone"])

    # 4. region 자동 설정 (미설정 시)
    if not cleaned_data["region"]:
        cleaned_data["region"] = _extract_region(
            cleaned_data.get("road_address")
            or cleaned_data.get("address")
            or ""
        )

    return StoreItem(**cleaned_data)


def _normalize_whitespace(text: str) -> str:
    """다중 공백을 단일 공백으로 치환하고 앞뒤를 trim한다.

    Args:
        text: 입력 문자열

    Returns:
        정규화된 문자열
    """
    return re.sub(r"\s+", " ", text).strip()


def _normalize_phone(phone: str | None) -> str | None:
    """전화번호에서 숫자와 하이픈만 남기고, 유효하지 않으면 None을 반환한다.

    유효성 기준: 하이픈 제외 숫자가 8자리 이상이어야 함.
    (예: 02-1234-5678 → 10자리 OK, 1234 → 4자리 FAIL)

    Args:
        phone: 원본 전화번호 문자열 또는 None

    Returns:
        정규화된 전화번호 또는 None
    """
    if not phone:
        return None

    cleaned: str = _PHONE_PATTERN.sub("", phone)
    digits_only: str = cleaned.replace("-", "")

    if len(digits_only) < _MIN_PHONE_DIGITS:
        return None

    return cleaned


def _extract_region(address: str) -> str | None:
    """주소 문자열에서 시/도 단위 지역명을 추출한다.

    Args:
        address: 지번 또는 도로명 주소

    Returns:
        시/도 이름 (예: '서울특별시') 또는 None
    """
    for prefix in _REGION_PREFIXES:
        if address.startswith(prefix):
            return prefix
    return None


