from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .crawler import CrawlConfig, JiaoyimaoCrawler
from .pipeline import build_sample_batch_id, summarize_daily_price_distribution, summarize_sample_hour
from .storage import init_sqlite, save_snapshots_jsonl, save_snapshots_sqlite


DEFAULT_WZRY_FILTERED_URL = (
    "https://www.jiaoyimao.com/jg1002416/f1724247-c1724248/o110/"
    "?rId=107"
    "&priceCondition=%7B%22price%22%3A%7B%22conditionList%22%3A%5B%22542%2C1120%22%5D%2C%22statConditionList%22%3A%5B%22542-1120%22%5D%7D%7D"
    "&searchCondition=%7B%22filter_low_quality%22%3A%7B%22conditionList%22%3A%5B%221%22%5D%7D%7D"
    "&enforcePlat=2"
    "&newPage=true"
)

DEFAULT_WZRY_FULL_LATEST_URL = (
    "https://www.jiaoyimao.com/jg1002416/f1724247-c1724248/o110/"
    "?rId=107"
    "&enforcePlat=2"
    "&newPage=true"
)


@dataclass
class WzrySamplingConfig:
    html_file: Optional[str] = None
    listing_url: str = DEFAULT_WZRY_FULL_LATEST_URL
    game_name: str = "\u738b\u8005\u8363\u8000"
    max_pages: int = 10
    output_jsonl: str = str(Path("data") / "wzry_samples.jsonl")
    output_sqlite: str = str(Path("data") / "wzry_samples.sqlite")
    output_summary_dir: str = str(Path("data") / "summaries")


def run_wzry_sampling(config: WzrySamplingConfig) -> dict[str, object]:
    collected_at = datetime.now()
    sample_batch_id = build_sample_batch_id(config.game_name, collected_at.strftime("%Y%m%dT%H%M%S"), 0)

    all_snapshots = []
    if config.html_file:
        crawler = JiaoyimaoCrawler(CrawlConfig(game_name=config.game_name, listing_url=config.listing_url))
        html = Path(config.html_file).read_text(encoding="utf-8")
        all_snapshots = crawler.parse_embedded_state(
            html,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
            page_no=1,
        )
        html_source = "local_file"
    else:
        html_source = "live_url"
        for page_no in range(1, config.max_pages + 1):
            page_url = build_page_url(config.listing_url, page_no)
            crawler = JiaoyimaoCrawler(CrawlConfig(game_name=config.game_name, listing_url=page_url))
            html = crawler.fetch_html()
            page_snapshots = crawler.parse_embedded_state(
                html,
                collected_at=collected_at,
                sample_batch_id=sample_batch_id,
                page_no=page_no,
            )
            if not page_snapshots:
                break
            all_snapshots.extend(page_snapshots)
            if len(page_snapshots) < 16:
                break

    snapshots = dedupe_snapshots(all_snapshots)

    save_snapshots_jsonl(config.output_jsonl, snapshots)
    init_sqlite(config.output_sqlite)
    save_snapshots_sqlite(config.output_sqlite, snapshots)

    return {
        "sample_batch_id": sample_batch_id,
        "listing_url": config.listing_url,
        "captured_at": collected_at.isoformat(),
        "html_source": html_source,
        "snapshot_count": len(snapshots),
        "max_pages": config.max_pages,
        "sample_hour": summarize_sample_hour(snapshots),
        "price_distribution": summarize_daily_price_distribution(snapshots),
    }


def save_sampling_summary(summary: dict[str, object], output_dir: str) -> Path:
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{summary['sample_batch_id']}.json"
    target.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def build_page_url(base_url: str, page_no: int) -> str:
    if page_no <= 1:
        return base_url
    parts = urlsplit(base_url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["page"] = str(page_no)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def dedupe_snapshots(snapshots):
    unique = {}
    for snapshot in snapshots:
        unique[snapshot.listing_id] = snapshot
    return list(unique.values())
