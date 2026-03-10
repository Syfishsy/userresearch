from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

from .parsing import parse_account_traits


def refresh_excel_exports(data_dir: str | Path = "data") -> dict[str, str]:
    data_root = Path(data_dir)
    export_root = data_root / "excel_exports"
    export_root.mkdir(parents=True, exist_ok=True)

    summaries = _load_json_rows(data_root / "summaries")
    daily_reports = _load_json_rows(data_root / "daily_reports")
    latest_summary = _latest_row(summaries, "captured_at")

    sample_batches_path = export_root / "sample_batches.csv"
    daily_reports_path = export_root / "daily_reports.csv"
    latest_listings_path = export_root / "latest_sample_listings.csv"
    daily_segments_path = export_root / "daily_price_segments.csv"

    _write_sample_batches(sample_batches_path, summaries)
    _write_daily_reports(daily_reports_path, daily_reports)
    _write_latest_sample_listings(latest_listings_path, data_root / "wzry_samples.sqlite", latest_summary)
    _write_daily_segments(daily_segments_path, daily_reports)

    return {
        "excel_exports_dir": str(export_root.resolve()),
        "sample_batches_csv": str(sample_batches_path.resolve()),
        "daily_reports_csv": str(daily_reports_path.resolve()),
        "latest_sample_listings_csv": str(latest_listings_path.resolve()),
        "daily_price_segments_csv": str(daily_segments_path.resolve()),
    }


def _load_json_rows(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            data["_path"] = str(path.resolve())
            rows.append(data)
    return rows


def _latest_row(rows: list[dict[str, Any]], field: str) -> dict[str, Any] | None:
    valid_rows = [row for row in rows if isinstance(row.get(field), str)]
    if not valid_rows:
        return None
    return sorted(valid_rows, key=lambda row: str(row.get(field)))[-1]


def _write_sample_batches(path: Path, summaries: list[dict[str, Any]]) -> None:
    fieldnames = [
        "sample_batch_id",
        "captured_at",
        "sort_verified",
        "listing_url",
        "snapshot_count",
        "dom_snapshot_count",
        "api_snapshot_count",
        "loaded_page_batches",
        "recent_15m_count",
        "estimated_new_in_last_hour",
        "oldest_listing_age_minutes",
        "median_price",
        "p25_price",
        "p75_price",
        "p90_price",
        "summary_path",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in sorted(summaries, key=lambda item: str(item.get("captured_at", ""))):
            sample_hour = row.get("sample_hour", {}) if isinstance(row.get("sample_hour"), dict) else {}
            writer.writerow(
                {
                    "sample_batch_id": row.get("sample_batch_id"),
                    "captured_at": row.get("captured_at"),
                    "sort_verified": row.get("sort_verified"),
                    "listing_url": row.get("listing_url"),
                    "snapshot_count": row.get("snapshot_count"),
                    "dom_snapshot_count": row.get("dom_snapshot_count"),
                    "api_snapshot_count": row.get("api_snapshot_count"),
                    "loaded_page_batches": row.get("loaded_page_batches"),
                    "recent_15m_count": sample_hour.get("recent_15m_count"),
                    "estimated_new_in_last_hour": sample_hour.get("estimated_new_in_last_hour"),
                    "oldest_listing_age_minutes": sample_hour.get("oldest_listing_age_minutes"),
                    "median_price": sample_hour.get("median_price"),
                    "p25_price": sample_hour.get("p25_price"),
                    "p75_price": sample_hour.get("p75_price"),
                    "p90_price": sample_hour.get("p90_price"),
                    "summary_path": row.get("_path"),
                }
            )


def _write_daily_reports(path: Path, daily_reports: list[dict[str, Any]]) -> None:
    fieldnames = [
        "date",
        "sample_count",
        "hourly_mean",
        "hourly_min",
        "hourly_max",
        "hourly_std",
        "cv",
        "quick_estimate",
        "report_path",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in sorted(daily_reports, key=lambda item: str(item.get("date", ""))):
            estimate = row.get("daily_estimate", {}) if isinstance(row.get("daily_estimate"), dict) else {}
            writer.writerow(
                {
                    "date": row.get("date"),
                    "sample_count": row.get("sample_count"),
                    "hourly_mean": estimate.get("hourly_mean"),
                    "hourly_min": estimate.get("hourly_min"),
                    "hourly_max": estimate.get("hourly_max"),
                    "hourly_std": estimate.get("hourly_std"),
                    "cv": estimate.get("cv"),
                    "quick_estimate": estimate.get("quick_estimate"),
                    "report_path": row.get("_path"),
                }
            )


def _write_latest_sample_listings(path: Path, db_path: Path, latest_summary: dict[str, Any] | None) -> None:
    fieldnames = [
        "sample_batch_id",
        "listing_id",
        "title",
        "price",
        "publish_label",
        "published_at",
        "collected_at",
        "collector_skin_count",
        "collector_group",
        "skin_count",
        "skin_bucket",
        "system_type",
        "login_type",
        "seller_id",
        "seller_name",
        "page_no",
        "position_in_page",
        "url",
        "raw_text",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        if not latest_summary or not db_path.exists():
            return
        sample_batch_id = latest_summary.get("sample_batch_id")
        if not isinstance(sample_batch_id, str):
            return
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT sample_batch_id, listing_id, title, price, publish_label, published_at, collected_at,
                       system_type, login_type, seller_id, seller_name, page_no, position_in_page, url, raw_text
                FROM raw_listing_samples
                WHERE sample_batch_id = ?
                ORDER BY page_no, position_in_page, id
                """,
                (sample_batch_id,),
            ).fetchall()
        seen: set[str] = set()
        for row in rows:
            listing_id = str(row["listing_id"])
            if listing_id in seen:
                continue
            seen.add(listing_id)
            raw_text = row["raw_text"] or row["title"] or ""
            traits = parse_account_traits(raw_text)
            writer.writerow(
                {
                    "sample_batch_id": row["sample_batch_id"],
                    "listing_id": listing_id,
                    "title": row["title"],
                    "price": row["price"],
                    "publish_label": row["publish_label"],
                    "published_at": row["published_at"],
                    "collected_at": row["collected_at"],
                    "collector_skin_count": traits.collector_skin_count,
                    "collector_group": traits.collector_group,
                    "skin_count": traits.skin_count,
                    "skin_bucket": traits.skin_bucket,
                    "system_type": row["system_type"],
                    "login_type": row["login_type"],
                    "seller_id": row["seller_id"],
                    "seller_name": row["seller_name"],
                    "page_no": row["page_no"],
                    "position_in_page": row["position_in_page"],
                    "url": row["url"],
                    "raw_text": raw_text,
                }
            )


def _write_daily_segments(path: Path, daily_reports: list[dict[str, Any]]) -> None:
    fieldnames = [
        "date",
        "collector_group",
        "skin_bucket",
        "sample_size",
        "median_price_avg",
        "p25_price_avg",
        "p75_price_avg",
        "p90_price_avg",
        "min_price_min",
        "max_price_max",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for report in sorted(daily_reports, key=lambda item: str(item.get("date", ""))):
            for row in report.get("price_distribution", []):
                if not isinstance(row, dict):
                    continue
                writer.writerow(
                    {
                        "date": report.get("date"),
                        "collector_group": row.get("collector_group"),
                        "skin_bucket": row.get("skin_bucket"),
                        "sample_size": row.get("sample_size"),
                        "median_price_avg": row.get("median_price_avg"),
                        "p25_price_avg": row.get("p25_price_avg"),
                        "p75_price_avg": row.get("p75_price_avg"),
                        "p90_price_avg": row.get("p90_price_avg"),
                        "min_price_min": row.get("min_price_min"),
                        "max_price_max": row.get("max_price_max"),
                    }
                )
