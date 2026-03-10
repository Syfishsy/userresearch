from __future__ import annotations

import csv
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from .excel_exports import refresh_excel_exports


def refresh_analysis_hub(data_dir: str | Path = "data") -> dict[str, str]:
    data_root = Path(data_dir)
    hub_root = data_root / "analysis_hub"
    hub_root.mkdir(parents=True, exist_ok=True)

    summaries_dir = data_root / "summaries"
    reports_dir = data_root / "daily_reports"

    summary_rows = _load_json_rows(summaries_dir)
    report_rows = _load_json_rows(reports_dir)

    latest_summary = _latest_row(summary_rows, "captured_at")
    latest_report = _latest_row(report_rows, "date")

    samples_index_path = hub_root / "samples_index.csv"
    daily_index_path = hub_root / "daily_reports_index.csv"
    manifest_path = hub_root / "manifest.json"
    latest_summary_path = hub_root / "latest_sample.json"
    latest_report_path = hub_root / "latest_daily_report.json"

    _write_samples_index(samples_index_path, summary_rows)
    _write_daily_index(daily_index_path, report_rows)

    latest_summary_path.write_text(
        json.dumps(latest_summary or {}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    latest_report_path.write_text(
        json.dumps(latest_report or {}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    manifest = {
        "generated_at": datetime.now().isoformat(),
        "raw_samples_jsonl": str((data_root / "wzry_samples.jsonl").resolve()),
        "raw_samples_sqlite": str((data_root / "wzry_samples.sqlite").resolve()),
        "sample_summaries_dir": str(summaries_dir.resolve()),
        "daily_reports_dir": str(reports_dir.resolve()),
        "daily_reports_sqlite": str((data_root / "daily_reports.sqlite").resolve()),
        "samples_index_csv": str(samples_index_path.resolve()),
        "daily_reports_index_csv": str(daily_index_path.resolve()),
        "latest_sample_json": str(latest_summary_path.resolve()),
        "latest_daily_report_json": str(latest_report_path.resolve()),
    }
    manifest.update(refresh_excel_exports(data_root))
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {key: value for key, value in manifest.items() if key.endswith(("_json", "_csv", "_dir", "_sqlite", "_jsonl"))}


def _load_json_rows(root: Path) -> list[dict[str, Any]]:
    if not root.exists():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("*.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(row, dict):
            row["_path"] = str(path.resolve())
            rows.append(row)
    return rows


def _latest_row(rows: list[dict[str, Any]], field: str) -> dict[str, Any] | None:
    valid_rows = [row for row in rows if isinstance(row.get(field), str)]
    if not valid_rows:
        return None
    return sorted(valid_rows, key=lambda row: str(row.get(field)))[-1]


def _write_samples_index(path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = [
        "sample_batch_id",
        "captured_at",
        "listing_url",
        "html_source",
        "sort_verified",
        "snapshot_count",
        "dom_snapshot_count",
        "api_snapshot_count",
        "loaded_page_batches",
        "recent_15m_count",
        "estimated_new_in_last_hour",
        "median_price",
        "summary_path",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in sorted(rows, key=lambda item: str(item.get("captured_at", ""))):
            sample_hour = row.get("sample_hour", {}) if isinstance(row.get("sample_hour"), dict) else {}
            writer.writerow(
                {
                    "sample_batch_id": row.get("sample_batch_id"),
                    "captured_at": row.get("captured_at"),
                    "listing_url": row.get("listing_url"),
                    "html_source": row.get("html_source"),
                    "sort_verified": row.get("sort_verified"),
                    "snapshot_count": row.get("snapshot_count"),
                    "dom_snapshot_count": row.get("dom_snapshot_count"),
                    "api_snapshot_count": row.get("api_snapshot_count"),
                    "loaded_page_batches": row.get("loaded_page_batches"),
                    "recent_15m_count": sample_hour.get("recent_15m_count"),
                    "estimated_new_in_last_hour": sample_hour.get("estimated_new_in_last_hour"),
                    "median_price": sample_hour.get("median_price"),
                    "summary_path": row.get("_path"),
                }
            )


def _write_daily_index(path: Path, rows: list[dict[str, Any]]) -> None:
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
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in sorted(rows, key=lambda item: str(item.get("date", ""))):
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
