from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
import json
import sqlite3
from pathlib import Path
from typing import Any, Optional

from .pipeline import summarize_daily_estimate


def load_sample_summaries(summary_dir: str | Path, *, target_date: date) -> list[dict[str, Any]]:
    root = Path(summary_dir)
    if not root.exists():
        return []

    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        captured_at = data.get("captured_at")
        if not isinstance(captured_at, str):
            continue
        try:
            captured_dt = datetime.fromisoformat(captured_at)
        except ValueError:
            continue
        if captured_dt.date() != target_date:
            continue
        rows.append(data)
    return rows


def build_daily_report_from_summaries(summary_dir: str | Path, *, target_date: date) -> dict[str, Any]:
    summaries = load_sample_summaries(summary_dir, target_date=target_date)
    sample_hour_rows = [row.get("sample_hour", {}) for row in summaries if isinstance(row.get("sample_hour"), dict)]
    daily_estimate = summarize_daily_estimate(sample_hour_rows)

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in summaries:
        for item in row.get("price_distribution", []):
            if not isinstance(item, dict):
                continue
            key = (str(item.get("collector_group")), str(item.get("skin_bucket")))
            grouped[key].append(item)

    merged_distribution: list[dict[str, Any]] = []
    for (collector_group, skin_bucket), items in sorted(grouped.items()):
        sample_size = sum(int(item.get("sample_size", 0) or 0) for item in items)
        if sample_size <= 0:
            continue
        merged_distribution.append(
            {
                "collector_group": collector_group,
                "skin_bucket": skin_bucket,
                "sample_size": sample_size,
                "median_price_avg": _weighted_average(items, "median_price"),
                "p25_price_avg": _weighted_average(items, "p25_price"),
                "p75_price_avg": _weighted_average(items, "p75_price"),
                "p90_price_avg": _weighted_average(items, "p90_price"),
                "min_price_min": _min_value(items, "min_price"),
                "max_price_max": _max_value(items, "max_price"),
            }
        )

    return {
        "date": target_date.isoformat(),
        "sample_count": len(summaries),
        "daily_estimate": daily_estimate,
        "price_distribution": merged_distribution,
    }


def save_daily_report(report: dict[str, Any], output_dir: str | Path) -> Path:
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{report['date']}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def init_daily_report_db(db_path: str | Path) -> None:
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(target) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS daily_listing_estimate (
                date TEXT PRIMARY KEY,
                sample_count INTEGER,
                hourly_mean REAL,
                hourly_min REAL,
                hourly_max REAL,
                hourly_std REAL,
                cv REAL,
                quick_estimate REAL
            );

            CREATE TABLE IF NOT EXISTS daily_price_distribution (
                date TEXT NOT NULL,
                collector_group TEXT NOT NULL,
                skin_bucket TEXT NOT NULL,
                sample_size INTEGER,
                median_price_avg REAL,
                p25_price_avg REAL,
                p75_price_avg REAL,
                p90_price_avg REAL,
                min_price_min REAL,
                max_price_max REAL,
                PRIMARY KEY (date, collector_group, skin_bucket)
            );
            """
        )


def save_daily_report_db(report: dict[str, Any], db_path: str | Path) -> None:
    init_daily_report_db(db_path)
    estimate = report.get("daily_estimate", {})
    rows = report.get("price_distribution", [])
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO daily_listing_estimate (
                date, sample_count, hourly_mean, hourly_min, hourly_max, hourly_std, cv, quick_estimate
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report["date"],
                report.get("sample_count"),
                estimate.get("hourly_mean"),
                estimate.get("hourly_min"),
                estimate.get("hourly_max"),
                estimate.get("hourly_std"),
                estimate.get("cv"),
                estimate.get("quick_estimate"),
            ),
        )
        for row in rows:
            conn.execute(
                """
                INSERT OR REPLACE INTO daily_price_distribution (
                    date, collector_group, skin_bucket, sample_size,
                    median_price_avg, p25_price_avg, p75_price_avg, p90_price_avg,
                    min_price_min, max_price_max
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report["date"],
                    row.get("collector_group"),
                    row.get("skin_bucket"),
                    row.get("sample_size"),
                    row.get("median_price_avg"),
                    row.get("p25_price_avg"),
                    row.get("p75_price_avg"),
                    row.get("p90_price_avg"),
                    row.get("min_price_min"),
                    row.get("max_price_max"),
                ),
            )


def _weighted_average(items: list[dict[str, Any]], key: str) -> Optional[float]:
    total_weight = 0
    total_value = 0.0
    for item in items:
        value = item.get(key)
        weight = int(item.get("sample_size", 0) or 0)
        if value is None or weight <= 0:
            continue
        total_weight += weight
        total_value += float(value) * weight
    if total_weight == 0:
        return None
    return round(total_value / total_weight, 2)


def _min_value(items: list[dict[str, Any]], key: str) -> Optional[float]:
    values = [float(item[key]) for item in items if item.get(key) is not None]
    return min(values) if values else None


def _max_value(items: list[dict[str, Any]], key: str) -> Optional[float]:
    values = [float(item[key]) for item in items if item.get(key) is not None]
    return max(values) if values else None
