from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


CN_NUM_MAP = {
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
}


@dataclass(frozen=True)
class ParsedAccountTraits:
    collector_skin_count: Optional[int]
    collector_group: str
    skin_count: Optional[int]
    skin_bucket: str


def _normalize_num(token: str) -> Optional[int]:
    token = token.strip()
    if token.isdigit():
        return int(token)
    return CN_NUM_MAP.get(token)


def parse_collector_skin_count(text: str) -> Optional[int]:
    patterns = [
        r"(\d+)\s*个?\s*典藏",
        r"([一二两三四五六七八九十])\s*个?\s*典藏",
        r"典藏\s*(\d+)",
        r"典藏\s*([一二两三四五六七八九十])",
        r"荣耀典藏\s*(\d+)",
        r"荣耀典藏\s*([一二两三四五六七八九十])",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return _normalize_num(match.group(1))
    return None


def parse_skin_count(text: str) -> Optional[int]:
    patterns = [
        r"(\d+)\s*皮",
        r"(\d+)\s*皮肤",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def collector_group(count: Optional[int]) -> str:
    if count is None:
        return "unknown"
    if count == 0:
        return "0"
    if count == 1:
        return "1"
    if 2 <= count <= 3:
        return "2_3"
    if 4 <= count <= 6:
        return "4_6"
    return "7_plus"


def skin_bucket(count: Optional[int]) -> str:
    if count is None:
        return "unknown"
    if count < 100:
        return "0_99"
    if count < 150:
        return "100_149"
    if count < 200:
        return "150_199"
    if count < 250:
        return "200_249"
    if count < 300:
        return "250_299"
    return "300_plus"


def parse_account_traits(text: str) -> ParsedAccountTraits:
    collector_count = parse_collector_skin_count(text)
    total_skin_count = parse_skin_count(text)
    return ParsedAccountTraits(
        collector_skin_count=collector_count,
        collector_group=collector_group(collector_count),
        skin_count=total_skin_count,
        skin_bucket=skin_bucket(total_skin_count),
    )
