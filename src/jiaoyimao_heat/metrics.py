from __future__ import annotations

from statistics import median
from typing import Iterable, Optional

from .models import HeatMetrics, ListingSnapshot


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


def compute_heat_metrics(
    current_snapshots: Iterable[ListingSnapshot],
    previous_snapshots: Optional[Iterable[ListingSnapshot]] = None,
    window_hours: float = 1.0,
) -> HeatMetrics:
    current = list(current_snapshots)
    previous = list(previous_snapshots or [])

    prices = sorted(item.price for item in current)
    seller_ids = {item.seller_id or item.seller_name for item in current if item.seller_id or item.seller_name}
    active_listing_count = len(current)
    seller_diversity = (len(seller_ids) / active_listing_count) if active_listing_count else 0.0

    previous_map = {item.listing_id: item for item in previous}
    current_ids = {item.listing_id for item in current}
    previous_ids = {item.listing_id for item in previous}
    new_ids = current_ids - previous_ids
    disappeared_ids = previous_ids - current_ids

    new_listing_per_hour = None
    if window_hours > 0:
        new_listing_per_hour = len(new_ids) / window_hours

    view_velocity = None
    view_deltas: list[float] = []
    if window_hours > 0:
        for item in current:
            prev = previous_map.get(item.listing_id)
            if prev and item.view_count is not None and prev.view_count is not None:
                view_deltas.append((item.view_count - prev.view_count) / window_hours)
        if view_deltas:
            view_velocity = sum(view_deltas) / len(view_deltas)

    survival_hours: list[float] = []
    low_price_clear_speed = None
    if previous and window_hours > 0:
        cutoff = _percentile(sorted(item.price for item in previous), 0.1)
        low_price_disappeared = 0
        low_price_total = 0
        for item in previous:
            if item.published_at:
                survival_hours.append((item.collected_at - item.published_at).total_seconds() / 3600)
            if cutoff is not None and item.price <= cutoff:
                low_price_total += 1
                if item.listing_id in disappeared_ids:
                    low_price_disappeared += 1
        if low_price_total:
            low_price_clear_speed = low_price_disappeared / low_price_total / window_hours

    metrics = HeatMetrics(
        active_listing_count=active_listing_count,
        seller_diversity=seller_diversity,
        price_median=median(prices) if prices else None,
        price_p10=_percentile(prices, 0.1),
        price_p90=_percentile(prices, 0.9),
        view_velocity=view_velocity,
        listing_survival_hours_median=median(survival_hours) if survival_hours else None,
        low_price_clear_speed=low_price_clear_speed,
        new_listing_per_hour=new_listing_per_hour,
    )
    metrics.heat_score = score_heat(metrics)
    return metrics


def score_heat(metrics: HeatMetrics) -> Optional[float]:
    parts: list[float] = []

    parts.append(min(metrics.active_listing_count / 1000, 1.0))
    parts.append(min(metrics.seller_diversity, 1.0))

    if metrics.new_listing_per_hour is not None:
        parts.append(min(metrics.new_listing_per_hour / 100, 1.0))
    if metrics.low_price_clear_speed is not None:
        parts.append(min(metrics.low_price_clear_speed, 1.0))
    if metrics.listing_survival_hours_median is not None:
        parts.append(max(0.0, 1 - min(metrics.listing_survival_hours_median / 168, 1.0)))

    if not parts:
        return None
    return round(sum(parts) / len(parts) * 100, 2)
