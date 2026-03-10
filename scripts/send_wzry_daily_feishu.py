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
from jiaoyimao_heat.notify import build_feishu_daily_text, load_notify_config, send_feishu_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build WZRY daily report and send it to Feishu.")
    parser.add_argument("--summary-dir", default="data/summaries", help="Directory containing per-sample summaries.")
    parser.add_argument("--output-dir", default="data/daily_reports", help="Directory for daily JSON reports.")
    parser.add_argument("--db-path", default="data/daily_reports.sqlite", help="SQLite file for daily reports.")
    parser.add_argument("--config", default="config/notify.json", help="Notification config JSON path.")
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

    config = load_notify_config(args.config)
    text = build_feishu_daily_text(report)
    notify_result = send_feishu_text(config["feishu_webhook"], text)
    analysis_hub = refresh_analysis_hub("data")

    result = {
        "report_path": str(report_path),
        "notify_result": notify_result,
        "report_date": report["date"],
        "sample_count": report["sample_count"],
        "analysis_hub": analysis_hub,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
