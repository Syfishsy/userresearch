from __future__ import annotations

from datetime import datetime, timedelta
import re
from typing import Optional


MINUTES_AGO_PUBLISHED = r"(\d+)\s*\u5206\u949f\u524d\u53d1\u5e03"
HOURS_AGO_PUBLISHED = r"(\d+)\s*\u5c0f\u65f6\u524d\u53d1\u5e03"
DAYS_AGO_PUBLISHED = r"(\d+)\s*\u5929\u524d\u53d1\u5e03"
JUST_PUBLISHED = "\u521a\u521a\u53d1\u5e03"
JUST_NOW = "\u521a\u521a"


def parse_relative_publish_time(label: str, *, now: datetime) -> Optional[datetime]:
    text = (label or "").strip()
    if not text:
        return None

    minute_match = re.search(MINUTES_AGO_PUBLISHED, text)
    if minute_match:
        minutes = int(minute_match.group(1))
        return now - timedelta(minutes=minutes)

    hour_match = re.search(HOURS_AGO_PUBLISHED, text)
    if hour_match:
        hours = int(hour_match.group(1))
        return now - timedelta(hours=hours)

    day_match = re.search(DAYS_AGO_PUBLISHED, text)
    if day_match:
        days = int(day_match.group(1))
        return now - timedelta(days=days)

    if JUST_PUBLISHED in text or text == JUST_NOW:
        return now

    return None


def is_published_within_last_hour(label: str, *, now: datetime) -> bool:
    published_at = parse_relative_publish_time(label, now=now)
    if published_at is None:
        return False
    delta = now - published_at
    return 0 <= delta.total_seconds() <= 3600
