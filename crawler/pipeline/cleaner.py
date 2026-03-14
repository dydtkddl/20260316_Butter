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
    """전화번호에서 핵심 번호만 추출하고 정규화한다.

    처리 순서:
    1. '내선', 'ext', '#' 이후 부가정보 제거
    2. 숫자만 추출 (하이픈, 괄호, 공백 등 모두 제거)
    3. 숫자가 8자리 미만이면 무효(None)
    4. 자릿수 기반 자동 하이픈 포매팅

    Args:
        phone: 원본 전화번호 문자열 또는 None

    Returns:
        정규화된 전화번호 (예: '02-1234-5678') 또는 None
    """
    if not phone:
        return None

    # 1. 부가정보 제거: '내선', 'ext', '#' 이후 잘라냄
    for separator in ("내선", "ext", "#"):
        idx: int = phone.lower().find(separator)
        if idx != -1:
            phone = phone[:idx]

    # 2. 숫자만 추출 (하이픈, 괄호, 공백 등 전부 제거)
    digits: str = re.sub(r"\D", "", phone)

    # 3. 길이 검증
    if len(digits) < _MIN_PHONE_DIGITS:
        return None

    # 4. 자동 포매팅
    return _format_phone_number(digits)


def _format_phone_number(digits: str) -> str:
    """하이픈 없는 숫자열을 한국 전화번호 형식으로 포매팅한다.

    지역번호 패턴:
    - 02-XXXX-XXXX (서울: 지역번호 2자리)
    - 0XX-XXXX-XXXX (그 외: 지역번호 3자리)
    - 010-XXXX-XXXX (휴대폰)

    Args:
        digits: 숫자만으로 이루어진 문자열 (8자리 이상)

    Returns:
        하이픈 포매팅된 전화번호
    """
    if digits.startswith("02"):
        # 서울: 02-XXXX-XXXX 또는 02-XXX-XXXX
        if len(digits) == 10:
            return f"{digits[:2]}-{digits[2:6]}-{digits[6:]}"
        elif len(digits) == 9:
            return f"{digits[:2]}-{digits[2:5]}-{digits[5:]}"
        else:
            return f"{digits[:2]}-{digits[2:]}"
    elif len(digits) == 11:
        # 010-XXXX-XXXX 또는 0XX-XXXX-XXXX
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    elif len(digits) == 10:
        # 0XX-XXX-XXXX
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    else:
        # 기타: 그냥 숫자열 반환
        return digits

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


# ──────────────────────────────────────────────
# 버터떡 관련성 검증 (B-11 추가)
# ──────────────────────────────────────────────

# 이 키워드 중 하나라도 매장명/카테고리에 포함되면 무조건 통과
_STRONG_MATCH_KEYWORDS: list[str] = [
    "버터떡",
    "버터가오",
    "녠가오",
    "년가오",
    "황요녠가오",
    "황유녠가오",
    "butter rice cake",
]

# STRONG_MATCH가 아닐 때, 매장명+카테고리+설명 합산 텍스트에서 확인
_SOFT_MATCH_KEYWORDS: list[str] = [
    "버터떡",
    "버터가오",
    "녠가오",
    "년가오",
    "황요녠가오",
    "황유녠가오",
    "버터모찌",
    "찹쌀 버터",
    "버터 찹쌀",
    "겉바속쫀",
]

# 소프트 매치 시 함께 존재해야 하는 보조 키워드 (떡/모찌 계열인지 확인)
_SOFT_MATCH_SUPPORT: list[str] = [
    "떡",
    "모찌",
    "찹쌀",
    "녠가오",
    "가오가오",
    "디저트",
    "베이커리",
    "빵집",
]

# 이 키워드로 수집된 결과는 검색어 자체가 특이적이므로 필터 없이 통과
_SAFE_SEARCH_KEYWORDS: set[str] = {
    "버터떡",
    "버터떡 맛집",
    "상하이 버터떡",
    "버터떡 파는곳",
    "버터떡 카페",
    "황요녠가오",
    "버터가오가오",
}


def is_relevant_store(
    store_name: str,
    category: str | None = None,
    description: str | None = None,
    search_keyword: str | None = None,
) -> bool:
    """버터떡 관련 매장인지 판별한다.

    Args:
        store_name: 매장명.
        category: 카테고리.
        description: 매장 설명.
        search_keyword: 이 매장을 수집한 검색 키워드.

    Returns:
        True면 관련 매장, False면 무관.
    """
    # 안전 키워드로 수집 → 무조건 통과
    if search_keyword and search_keyword in _SAFE_SEARCH_KEYWORDS:
        return True

    # 위험 키워드(버터모찌 등)로 수집 → 매장 데이터 내 관련성 검증
    name_lower: str = store_name.lower().strip()
    category_lower: str = (category or "").lower().strip()
    primary_text: str = f"{name_lower} {category_lower}"

    # 강한 매치
    for kw in _STRONG_MATCH_KEYWORDS:
        if kw in primary_text:
            return True

    # 소프트 매치
    description_lower: str = (description or "").lower().strip()
    full_text: str = f"{name_lower} {category_lower} {description_lower}"

    has_soft: bool = any(kw in full_text for kw in _SOFT_MATCH_KEYWORDS)
    if not has_soft:
        return False

    has_support: bool = any(kw in full_text for kw in _SOFT_MATCH_SUPPORT)
    return has_support
