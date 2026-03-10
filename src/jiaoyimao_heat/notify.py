from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen


def load_notify_config(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_feishu_daily_text(report: dict[str, Any]) -> str:
    report_date = report.get("date", date.today().isoformat())
    estimate = report.get("daily_estimate", {}) or {}
    distribution = report.get("price_distribution", []) or []

    lines = [
        f"王者荣耀 日报 {report_date}",
        f"采样次数: {report.get('sample_count', 0)}",
        f"小时新增均值: {estimate.get('hourly_mean')}",
        f"日新增快速估算: {estimate.get('quick_estimate')}",
        "",
        "重点价格分组:"
    ]

    top_rows = sorted(
        [row for row in distribution if isinstance(row, dict)],
        key=lambda row: int(row.get("sample_size", 0) or 0),
        reverse=True,
    )[:5]

    if not top_rows:
        lines.append("暂无样本")
    else:
        for row in top_rows:
            lines.append(
                " - {segment}: 样本 {sample}，中位价 {median}，P25 {p25}，P75 {p75}".format(
                    segment=format_segment_label(
                        str(row.get("collector_group")),
                        str(row.get("skin_bucket")),
                    ),
                    sample=row.get("sample_size"),
                    median=row.get("median_price_avg"),
                    p25=row.get("p25_price_avg"),
                    p75=row.get("p75_price_avg"),
                )
            )

    return "\n".join(lines)


def format_segment_label(collector_group: str, skin_bucket: str) -> str:
    collector_text = {
        "0": "0典藏",
        "1": "1典藏",
        "2_3": "2-3典藏",
        "4_6": "4-6典藏",
        "7_plus": "7+典藏",
        "unknown": "典藏数未知",
    }.get(collector_group, collector_group)

    skin_text = {
        "0_99": "0-99皮肤",
        "100_149": "100-149皮肤",
        "150_199": "150-199皮肤",
        "200_249": "200-249皮肤",
        "250_299": "250-299皮肤",
        "300_plus": "300+皮肤",
        "unknown": "皮肤数未知",
    }.get(skin_bucket, skin_bucket)

    return f"{collector_text}，{skin_text}"


def send_feishu_text(webhook_url: str, text: str) -> dict[str, Any]:
    payload = {
        "msg_type": "text",
        "content": {
            "text": text,
        },
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(
        webhook_url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        raw = response.read().decode("utf-8", errors="replace")
    return json.loads(raw)
