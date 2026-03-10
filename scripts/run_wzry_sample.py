from __future__ import annotations

import argparse
import json

from jiaoyimao_heat.wzry_runner import WzrySamplingConfig, run_wzry_sampling, save_sampling_summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a fixed Wangzhe Rongyao listing-page sample.")
    parser.add_argument("--html-file", help="Local saved HTML from the target WZRY listing page.")
    parser.add_argument("--output-jsonl", default="data/wzry_samples.jsonl", help="JSONL output path.")
    parser.add_argument("--output-sqlite", default="data/wzry_samples.sqlite", help="SQLite output path.")
    parser.add_argument("--output-summary-dir", default="data/summaries", help="Per-sample summary JSON directory.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_wzry_sampling(
        WzrySamplingConfig(
            html_file=args.html_file,
            output_jsonl=args.output_jsonl,
            output_sqlite=args.output_sqlite,
            output_summary_dir=args.output_summary_dir,
        )
    )
    summary_path = save_sampling_summary(result, args.output_summary_dir)
    result["summary_path"] = str(summary_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
