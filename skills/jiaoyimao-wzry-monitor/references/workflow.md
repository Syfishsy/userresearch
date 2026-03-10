# Workflow

Use these commands and checks for the Jiaoyimao game-monitoring setup in `E:\AI\交易猫爬取`.

## Key Assumptions

- The active workflow is browser-based, not pure HTTP.
- Sampling should happen on the Jiaoyimao list page after `最新发布` is selected.
- The sampler now auto-clicks and verifies `最新发布`, but still confirm that `sort_verified` is `true` in the output summary when debugging low counts.
- The main metric is:
  - `recent_15m_count`
  - `estimated_new_in_last_hour = recent_15m_count * 4`
- The fully wired automation is currently for 王者荣耀. For another game, first confirm the correct list URL and whether the same page structure still works before reusing the scripts unchanged.

## Game Onboarding

When the user asks for a game other than 王者荣耀:

1. Ask for the exact Jiaoyimao list URL if they already have it.
2. If no URL is provided, find the public list page first.
3. Confirm the page supports `最新发布`.
4. Run one manual verification sample before promising scheduled data.
5. Only after that, decide whether to reuse the 王者荣耀 scripts as-is or patch the target URL and output naming.

## Run a Fresh Sample

Use the CDP wrapper. It will connect to Chrome on port `9222`, or start a regular Chrome instance if the port is not available.

```powershell
powershell -ExecutionPolicy Bypass -File E:\AI\交易猫爬取\scripts\run_wzry_browser_sample_cdp.ps1
```

After the run, inspect the newest JSON in:

```text
E:\AI\交易猫爬取\data\summaries
```

Important summary fields:

- `game_name`
- `sort_verified`
- `snapshot_count`
- `recent_15m_count`
- `estimated_new_in_last_hour`
- `oldest_listing_age_minutes`
- `median_price`

## Rebuild the Daily Report

```powershell
@'
import runpy, sys
sys.argv = ['build_wzry_daily_report.py', '--date', '2026-03-10']
runpy.run_path(r'E:\AI\交易猫爬取\scripts\build_wzry_daily_report.py', run_name='__main__')
'@ | & 'C:\Program Files\LobsterAI\resources\python-win\python.exe' -
```

Change the date as needed.

## Resend the Feishu Daily Report

```powershell
@'
import runpy, sys
sys.argv = ['send_wzry_daily_feishu.py', '--date', '2026-03-10']
runpy.run_path(r'E:\AI\交易猫爬取\scripts\send_wzry_daily_feishu.py', run_name='__main__')
'@ | & 'C:\Program Files\LobsterAI\resources\python-win\python.exe' -
```

Expected success signal:

- `notify_result.StatusCode = 0`
- `msg = success`

## Scheduled Jobs

The current Windows task names are:

- `WZRY_Browser_0900`
- `WZRY_Browser_1500`
- `WZRY_Browser_2100`
- `WZRY_Daily_Feishu_0930`

The browser tasks use:

```text
E:\AI\交易猫爬取\scripts\run_wzry_browser_sample_cdp.ps1
```

The Feishu task uses:

```text
E:\AI\交易猫爬取\scripts\send_wzry_daily_feishu.ps1
```

## Troubleshooting

### Counts are too low

Check in this order:

1. The page is really on `最新发布`.
2. `sort_verified` is `true`.
3. The sampler attached to the right Chrome page, not a captcha or fallback page.
4. The latest summary came from the browser/CDP flow, not an old shallow sample.

### Captcha or blank anti-bot page appears

- Prefer connecting to an already-open Chrome session with a real user page.
- Avoid trusting raw HTTP requests when Jiaoyimao anti-bot behavior changes.

### Report numbers look stale

- Rebuild the daily report manually.
- Refresh the fixed output hubs by rerunning the sample or the report builder.

### User wants to inspect data directly

Point them to the fixed hub and exports in [paths.md](./paths.md).
