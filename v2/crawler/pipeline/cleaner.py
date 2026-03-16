from __future__ import annotations

import logging
import re

from collectors.base import StoreItem

logger = logging.getLogger(__name__)

_REGION_PREFIXES: tuple[str, ...] = (
    "서울특별시", "부산광역시", "대구광역시", "인천광역시",
    "광주광역시", "대전광역시", "울산광역시", "세종특별자치시",
    "경기도", "강원특별자치도", "충청북도", "충청남도",
    "전북특별자치도", "전라남도", "경상북도", "경상남도", "제주특별자치도",
)
_MIN_PHONE_DIGITS = 8

_STRONG_MATCH_KEYWORDS: list[str] = [
    "버터떡",
    "버터가오",
    "녠가오",
    "년가오",
    "황요녠가오",
    "황유녠가오",
    "黄油年糕",
    "butter rice cake",
    "루시허",
    "바오스푸",
    "버터녠가오",
]
_SOFT_MATCH_KEYWORDS: list[str] = [
    "버터모찌",
    "찹쌀 버터",
    "버터 찹쌀",
    "겉바속쫀",
    "상하이 디저트",
    "중국 버터떡",
    "찹쌀 버터구이",
]
_SOFT_MATCH_SUPPORT: list[str] = [
    "떡",
    "모찌",
    "찹쌀",
    "녠가오",
    "가오가오",
    "디저트",
    "베이커리",
    "카페",
    "중식",
]
_SAFE_SEARCH_KEYWORDS: set[str] = {
    "버터떡",
    "버터떡 맛집",
    "상하이 버터떡",
    "버터떡 파는곳",
    "버터떡 카페",
    "황요녠가오",
    "황유녠가오",
    "버터가오가오",
    "루시허 버터떡",
    "바오스푸 년가오",
}
_NEGATIVE_KEYWORDS: set[str] = {
    "버터플라이",
    "버터맥주",
    "버터비어",
    "버터링",
    "땅콩버터",
    "피넛버터",
    "버터스카치",
}


def clean_item(item: StoreItem) -> StoreItem:
    cleaned_data = item.model_dump()
    cleaned_data["store_name"] = _normalize_whitespace(cleaned_data["store_name"])

    if cleaned_data["address"]:
        cleaned_data["address"] = _normalize_whitespace(cleaned_data["address"])
    if cleaned_data["road_address"]:
        cleaned_data["road_address"] = _normalize_whitespace(cleaned_data["road_address"])

    cleaned_data["phone"] = _normalize_phone(cleaned_data["phone"])

    if not cleaned_data["region"]:
        cleaned_data["region"] = _extract_region(
            cleaned_data.get("road_address") or cleaned_data.get("address") or ""
        )

    return StoreItem(**cleaned_data)


def is_relevant_store(
    store_name: str,
    category: str | None = None,
    description: str | None = None,
    search_keyword: str | None = None,
) -> bool:
    if search_keyword and search_keyword in _SAFE_SEARCH_KEYWORDS:
        return True

    name_lower = store_name.lower().strip()
    category_lower = (category or "").lower().strip()
    primary_text = f"{name_lower} {category_lower}"

    if any(negative in primary_text for negative in _NEGATIVE_KEYWORDS):
        return False

    for keyword in _STRONG_MATCH_KEYWORDS:
        if keyword.lower() in primary_text:
            return True

    description_lower = (description or "").lower().strip()
    full_text = f"{name_lower} {category_lower} {description_lower}"
    soft_hits = [keyword for keyword in _SOFT_MATCH_KEYWORDS if keyword.lower() in full_text]

    if len(soft_hits) >= 2:
        return True

    if soft_hits and any(support in full_text for support in _SOFT_MATCH_SUPPORT):
        return True

    return False


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None

    for separator in ("내선", "ext", "#"):
        idx = phone.lower().find(separator)
        if idx != -1:
            phone = phone[:idx]

    digits = re.sub(r"\D", "", phone)
    if len(digits) < _MIN_PHONE_DIGITS:
        return None

    if digits.startswith("02"):
        if len(digits) == 10:
            return f"{digits[:2]}-{digits[2:6]}-{digits[6:]}"
        if len(digits) == 9:
            return f"{digits[:2]}-{digits[2:5]}-{digits[5:]}"
        return f"{digits[:2]}-{digits[2:]}"

    if len(digits) == 11:
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    return digits


def _extract_region(address: str) -> str | None:
    for prefix in _REGION_PREFIXES:
        if address.startswith(prefix):
            return prefix
    return None

