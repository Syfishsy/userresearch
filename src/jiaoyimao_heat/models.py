from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import json
from typing import Optional


@dataclass
class ListingSnapshot:
    listing_id: str
    game_name: str
    title: str
    seller_id: Optional[str] = None
    seller_name: Optional[str] = None
    price: float = 0.0
    view_count: Optional[int] = None
    favorite_count: Optional[int] = None
    published_at: Optional[datetime] = None
    collected_at: Optional[datetime] = None
    url: Optional[str] = None
    status: str = "active"
    sample_batch_id: Optional[str] = None
    publish_label: Optional[str] = None
    publish_time_raw: Optional[str] = None
    system_type: Optional[str] = None
    login_type: Optional[str] = None
    hero_count: Optional[int] = None
    raw_text: Optional[str] = None
    page_no: Optional[int] = None
    position_in_page: Optional[int] = None

    def model_dump(self, mode: str = "python") -> dict:
        data = asdict(self)
        if mode == "json":
            for key in ("published_at", "collected_at"):
                value = data.get(key)
                if isinstance(value, datetime):
                    data[key] = value.isoformat()
        return data


@dataclass
class HeatMetrics:
    active_listing_count: int
    seller_diversity: float
    price_median: Optional[float] = None
    price_p10: Optional[float] = None
    price_p90: Optional[float] = None
    view_velocity: Optional[float] = None
    listing_survival_hours_median: Optional[float] = None
    low_price_clear_speed: Optional[float] = None
    new_listing_per_hour: Optional[float] = None
    heat_score: Optional[float] = None

    def model_dump(self, mode: str = "python") -> dict:
        return asdict(self)

    def model_dump_json(self, indent: Optional[int] = None) -> str:
        return json.dumps(self.model_dump(mode="json"), ensure_ascii=False, indent=indent)
