# Fixed Data Paths

Use these fixed locations when the user wants to inspect data, download tables, or do their own analysis.

The current concrete files are still centered on the 王者荣耀 workflow. For a new game, reuse the same directory pattern unless the project code has already been generalized further.

## Primary Analysis Hub

- `E:\AI\交易猫爬取\data\analysis_hub\manifest.json`
- `E:\AI\交易猫爬取\data\analysis_hub\samples_index.csv`
- `E:\AI\交易猫爬取\data\analysis_hub\daily_reports_index.csv`
- `E:\AI\交易猫爬取\data\analysis_hub\latest_sample.json`
- `E:\AI\交易猫爬取\data\analysis_hub\latest_daily_report.json`

## Excel-Friendly Exports

- `E:\AI\交易猫爬取\data\excel_exports\sample_batches.csv`
- `E:\AI\交易猫爬取\data\excel_exports\daily_reports.csv`
- `E:\AI\交易猫爬取\data\excel_exports\latest_sample_listings.csv`
- `E:\AI\交易猫爬取\data\excel_exports\daily_price_segments.csv`

## Raw and Structured Data

- `E:\AI\交易猫爬取\data\wzry_samples.jsonl`
- `E:\AI\交易猫爬取\data\wzry_samples.sqlite`
- `E:\AI\交易猫爬取\data\summaries`
- `E:\AI\交易猫爬取\data\daily_reports`

## Core Project Files

- Sampler: `E:\AI\交易猫爬取\src\jiaoyimao_heat\wzry_browser_runner.py`
- Browser CLI: `E:\AI\交易猫爬取\scripts\run_wzry_browser_sample.py`
- CDP wrapper: `E:\AI\交易猫爬取\scripts\run_wzry_browser_sample_cdp.ps1`
- Daily report builder: `E:\AI\交易猫爬取\scripts\build_wzry_daily_report.py`
- Feishu sender: `E:\AI\交易猫爬取\scripts\send_wzry_daily_feishu.py`
- Fixed hub refresh: `E:\AI\交易猫爬取\src\jiaoyimao_heat\analysis_hub.py`
- Excel export refresh: `E:\AI\交易猫爬取\src\jiaoyimao_heat\excel_exports.py`

## Suggested Pattern For Another Game

If the repo is extended to another Jiaoyimao game, keep the same output layout:

- `data/<game>_samples.jsonl`
- `data/<game>_samples.sqlite`
- `data/summaries`
- `data/daily_reports`
- `data/analysis_hub`
- `data/excel_exports`
