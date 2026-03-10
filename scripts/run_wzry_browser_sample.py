from __future__ import annotations

import argparse
import json

from jiaoyimao_heat.analysis_hub import refresh_analysis_hub
from jiaoyimao_heat.wzry_browser_runner import (
    WzryBrowserSamplingConfig,
    run_wzry_browser_sampling,
    save_sampling_summary,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a browser-assisted Wangzhe Rongyao sample with real infinite-scroll loading."
    )
    parser.add_argument("--max-pages", type=int, default=10, help="Target number of pages to collect.")
    parser.add_argument(
        "--min-loaded-batches-before-stop",
        type=int,
        default=10,
        help="Minimum loaded page batches before the recent-window stop condition may end sampling.",
    )
    parser.add_argument(
        "--listing-url",
        default=None,
        help="Optional listing URL override for browser sampling.",
    )
    parser.add_argument(
        "--browser-executable",
        default=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        help="Browser executable path used by Playwright.",
    )
    parser.add_argument(
        "--cdp-url",
        default=None,
        help="Optional Chrome DevTools endpoint, for example http://127.0.0.1:9222 .",
    )
    parser.add_argument(
        "--user-data-dir",
        default=None,
        help="Optional Chromium user data directory to reuse local browser state.",
    )
    parser.add_argument(
        "--profile-directory",
        default=None,
        help="Optional Chromium profile directory name, for example Default or Profile 1.",
    )
    parser.add_argument("--headless", action="store_true", help="Run the browser in headless mode.")
    parser.add_argument(
        "--no-manual-confirm",
        action="store_true",
        help="Do not wait for manual confirmation before auto-scrolling.",
    )
    parser.add_argument(
        "--manual-grace-seconds",
        type=int,
        default=30,
        help="Seconds reserved for manual captcha handling before auto-scrolling starts.",
    )
    parser.add_argument("--output-jsonl", default="data/wzry_samples.jsonl", help="JSONL output path.")
    parser.add_argument("--output-sqlite", default="data/wzry_samples.sqlite", help="SQLite output path.")
    parser.add_argument("--output-summary-dir", default="data/summaries", help="Per-sample summary JSON directory.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_wzry_browser_sampling(
        WzryBrowserSamplingConfig(
            listing_url=args.listing_url or WzryBrowserSamplingConfig.listing_url,
            max_pages=args.max_pages,
            min_loaded_batches_before_stop=args.min_loaded_batches_before_stop,
            browser_executable=args.browser_executable,
            cdp_url=args.cdp_url,
            user_data_dir=args.user_data_dir,
            profile_directory=args.profile_directory,
            headless=args.headless,
            manual_confirm=not args.no_manual_confirm,
            manual_grace_seconds=args.manual_grace_seconds,
            output_jsonl=args.output_jsonl,
            output_sqlite=args.output_sqlite,
            output_summary_dir=args.output_summary_dir,
        )
    )
    summary_path = save_sampling_summary(result, args.output_summary_dir)
    result["summary_path"] = str(summary_path)
    result["analysis_hub"] = refresh_analysis_hub("data")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
