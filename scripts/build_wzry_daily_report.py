from __future__ import annotations

import argparse
from datetime import date, datetime
import json

from jiaoyimao_heat.analysis_hub import refresh_analysis_hub
from jiaoyimao_heat.daily_report import (
    build_daily_report_from_summaries,
    save_daily_report,
    save_daily_report_db,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build daily WZRY report from sampled summary JSON files.")
    parser.add_argument("--summary-dir", default="data/summaries", help="Directory containing per-sample summaries.")
    parser.add_argument("--output-dir", default="data/daily_reports", help="Directory for daily JSON reports.")
    parser.add_argument("--db-path", default="data/daily_reports.sqlite", help="SQLite file for daily reports.")
    parser.add_argument("--date", dest="target_date", help="Target date in YYYY-MM-DD format. Default is today.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    target_date = (
        datetime.strptime(args.target_date, "%Y-%m-%d").date()
        if args.target_date
        else date.today()
    )
    report = build_daily_report_from_summaries(args.summary_dir, target_date=target_date)
    report_path = save_daily_report(report, args.output_dir)
    save_daily_report_db(report, args.db_path)
    report["report_path"] = str(report_path)
    report["analysis_hub"] = refresh_analysis_hub("data")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
