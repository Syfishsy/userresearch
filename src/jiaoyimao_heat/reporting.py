from __future__ import annotations

from collections import defaultdict
from math import sqrt
from statistics import mean, median
from typing import Iterable, Optional

from .models import ListingSnapshot
from .parsing import parse_account_traits


def _percentile(values: list[float], pct: float) -> Optional[float]:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    rank = (len(values) - 1) * pct
    low = int(rank)
    high = min(low + 1, len(values) - 1)
    weight = rank - low
    return values[low] * (1 - weight) + values[high] * weight


def estimate_daily_new_listings(hourly_counts: Iterable[int]) -> dict[str, Optional[float]]:
    values = list(hourly_counts)
    if not values:
        return {
            "sample_count": 0,
            "hourly_mean": None,
            "hourly_min": None,
            "hourly_max": None,
            "hourly_std": None,
            "cv": None,
            "quick_estimate": None,
        }

    avg = mean(values)
    variance = sum((x - avg) ** 2 for x in values) / len(values)
    std = sqrt(variance)
    cv = (std / avg) if avg else None
    return {
        "sample_count": len(values),
        "hourly_mean": round(avg, 2),
        "hourly_min": min(values),
        "hourly_max": max(values),
        "hourly_std": round(std, 2),
        "cv": round(cv, 4) if cv is not None else None,
        "quick_estimate": round(avg * 24, 2),
    }


def price_distribution_by_segment(
    snapshots: Iterable[ListingSnapshot],
) -> list[dict[str, Optional[float] | str | int]]:
    grouped: dict[tuple[str, str], list[float]] = defaultdict(list)

    for item in snapshots:
        traits = parse_account_traits(item.title)
        grouped[(traits.collector_group, traits.skin_bucket)].append(item.price)

    rows: list[dict[str, Optional[float] | str | int]] = []
    for (collector, skin), prices in sorted(grouped.items()):
        ordered = sorted(prices)
        rows.append(
            {
                "collector_group": collector,
                "skin_bucket": skin,
                "sample_size": len(ordered),
                "mean_price": round(mean(ordered), 2),
                "median_price": round(median(ordered), 2),
                "p25_price": round(_percentile(ordered, 0.25), 2) if ordered else None,
                "p75_price": round(_percentile(ordered, 0.75), 2) if ordered else None,
                "p90_price": round(_percentile(ordered, 0.9), 2) if ordered else None,
                "min_price": ordered[0],
                "max_price": ordered[-1],
            }
        )
    return rows
