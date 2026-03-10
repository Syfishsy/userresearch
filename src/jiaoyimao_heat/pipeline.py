from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Iterable, Optional

from .models import ListingSnapshot
from .parsing import parse_account_traits
from .reporting import estimate_daily_new_listings, price_distribution_by_segment


def count_new_within_minutes(snapshots: Iterable[ListingSnapshot], minutes: int) -> int:
    count = 0
    upper_bound = minutes * 60
    for item in snapshots:
        if item.published_at is None:
            continue
        age_seconds = (item.collected_at - item.published_at).total_seconds()
        if 0 <= age_seconds <= upper_bound:
            count += 1
    return count


def count_new_in_last_hour(snapshots: Iterable[ListingSnapshot]) -> int:
    return count_new_within_minutes(snapshots, 60)


def oldest_listing_age_minutes(snapshots: Iterable[ListingSnapshot]) -> Optional[float]:
    ages = []
    for item in snapshots:
        if item.published_at is None:
            continue
        age_seconds = (item.collected_at - item.published_at).total_seconds()
        if age_seconds >= 0:
            ages.append(age_seconds / 60.0)
    if not ages:
        return None
    return round(max(ages), 2)


def summarize_sample_hour(snapshots: Iterable[ListingSnapshot]) -> dict[str, Optional[float] | int | str]:
    items = list(snapshots)
    prices = sorted(item.price for item in items)
    recent_15m_count = count_new_within_minutes(items, 15)
    return {
        "sample_batch_id": items[0].sample_batch_id if items else None,
        "capture_time": items[0].collected_at.isoformat() if items else None,
        "listing_count": len(items),
        "recent_15m_count": recent_15m_count,
        "estimated_new_in_last_hour": recent_15m_count * 4,
        "new_in_last_hour_count": count_new_in_last_hour(items),
        "oldest_listing_age_minutes": oldest_listing_age_minutes(items),
        "median_price": _percentile(prices, 0.5),
        "p25_price": _percentile(prices, 0.25),
        "p75_price": _percentile(prices, 0.75),
        "p90_price": _percentile(prices, 0.9),
    }


def summarize_daily_estimate(sample_hour_rows: Iterable[dict[str, object]]) -> dict[str, Optional[float]]:
    hourly_counts = []
    for row in sample_hour_rows:
        estimated = row.get("estimated_new_in_last_hour")
        fallback = row.get("new_in_last_hour_count")
        value = estimated if estimated is not None else fallback
        if value is None:
            continue
        hourly_counts.append(int(value))
    return estimate_daily_new_listings(hourly_counts)


def summarize_daily_price_distribution(
    snapshots: Iterable[ListingSnapshot],
    *,
    target_date: Optional[date] = None,
) -> list[dict[str, object]]:
    items = list(snapshots)
    if target_date is not None:
        items = [item for item in items if item.collected_at.date() == target_date]

    grouped: dict[tuple[str, str], list[ListingSnapshot]] = defaultdict(list)
    for item in items:
        traits = parse_account_traits(item.raw_text or item.title)
        key = (traits.collector_group, traits.skin_bucket)
        grouped[key].append(item)

    rows: list[dict[str, object]] = []
    for key_items in grouped.values():
        rows.extend(price_distribution_by_segment(key_items))
    return rows


def build_sample_batch_id(game_name: str, captured_at_iso: str, page_no: int) -> str:
    slug = game_name.strip().replace(" ", "_")
    return f"{slug}_{captured_at_iso}_p{page_no}"


def _percentile(values: list[float], pct: float) -> Optional[float]:
    if not values:
        return None
    if len(values) == 1:
        return round(values[0], 2)
    rank = (len(values) - 1) * pct
    low = int(rank)
    high = min(low + 1, len(values) - 1)
    weight = rank - low
    value = values[low] * (1 - weight) + values[high] * weight
    return round(value, 2)
