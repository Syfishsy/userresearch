from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from .crawler import CrawlConfig, JiaoyimaoCrawler
from .metrics import compute_heat_metrics
from .pipeline import build_sample_batch_id, summarize_sample_hour
from .storage import init_sqlite, save_snapshots_jsonl, save_snapshots_sqlite


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Track Jiaoyimao market activity as a game heat proxy.")
    parser.add_argument("--game-name", required=True, help="Target game name.")
    parser.add_argument("--listing-url", required=True, help="Public listing URL for the game.")
    parser.add_argument("--html-file", help="Local HTML file saved from the listing page.")
    parser.add_argument(
        "--output",
        default=str(Path("data") / "snapshots.jsonl"),
        help="Snapshot output file.",
    )
    parser.add_argument(
        "--db-path",
        default=str(Path("data") / "snapshots.sqlite"),
        help="SQLite output file.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    crawler = JiaoyimaoCrawler(CrawlConfig(game_name=args.game_name, listing_url=args.listing_url))
    if args.html_file:
        collected_at = datetime.now()
        html = Path(args.html_file).read_text(encoding="utf-8")
        sample_batch_id = build_sample_batch_id(args.game_name, collected_at.strftime("%Y%m%dT%H%M%S"), 1)
        snapshots = crawler.parse_embedded_state(
            html,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
            page_no=1,
        )
    else:
        snapshots = list(crawler.fetch())

    save_snapshots_jsonl(args.output, snapshots)
    init_sqlite(args.db_path)
    save_snapshots_sqlite(args.db_path, snapshots)
    metrics = compute_heat_metrics(snapshots)
    sample_hour = summarize_sample_hour(snapshots)
    print("sample_hour:", sample_hour)
    print(metrics.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
