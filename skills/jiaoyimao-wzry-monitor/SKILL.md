---
name: jiaoyimao-wzry-monitor
description: Maintain and extend the Jiaoyimao game-account monitoring workflow in E:\AI\交易猫爬取. Use when Codex needs to run or debug browser/CDP sampling for a Jiaoyimao game list page, verify the 最新发布 sort, estimate recent new listings, rebuild daily reports, resend Feishu push messages, inspect captured summaries, or explain where raw data and Excel-friendly exports are stored. If the game is not specified, first ask which game to run and ask for the exact Jiaoyimao list URL if the user already has it.
---

# Jiaoyimao Game Monitor

Use the existing repo scripts instead of rebuilding the workflow. Assume the workspace root is `E:\AI\交易猫爬取`.

## First Step

If the user does not specify a game, ask one short question before doing anything else:

- `要跑哪个游戏？如果你已经有交易猫列表页链接，也一起发我。`

If the user names a game but does not provide a URL:

1. Start from the existing 王者荣耀 workflow.
2. Find or confirm that game's Jiaoyimao list page.
3. Verify whether `最新发布` exists as the sort option.
4. Reuse the current workflow if the page structure matches.
5. If the page differs, adapt the URL, output naming, and parser expectations before claiming it works.

## Core Workflow

1. Run sampling from the existing browser/CDP entrypoint.
2. Confirm the page is actually sorted by `最新发布` before trusting counts.
3. Read the newest summary from `data/summaries`.
4. Rebuild the daily report if the user asks for refreshed numbers.
5. Resend the Feishu report if delivery or formatting needs to be checked.

## Commands

- For the standard sampling flow, use the commands in [references/workflow.md](./references/workflow.md).
- For fixed data locations and export files, use [references/paths.md](./references/paths.md).

## Default Actions

Offer these as the default quick actions when the user asks what this skill can do:

- `看最新结果`
- `跑一次最新采样`
- `重建今日日报`
- `重发今日日报到飞书`
- `查看固定数据目录`

## Guardrails

- Treat `recent_15m_count` as the primary raw signal.
- Treat `estimated_new_in_last_hour = recent_15m_count * 4` as an estimate, not an exact count.
- Do not trust low counts unless `sort_verified = true` or the page is visibly selected on `最新发布`.
- Prefer the CDP/browser flow over raw HTTP scraping when the site shows captcha or anti-bot behavior.
- When the user asks about reports or exports, answer from the fixed files in `data/analysis_hub` and `data/excel_exports` first.

## Typical Tasks

- Run a fresh game sample and summarize the result.
- Check why counts are too low or too high.
- Rebuild and resend the current daily report.
- Point the user to raw data, indexes, SQLite, or Excel-friendly CSV exports.
- Update the fixed Jiaoyimao URL, game name, or sampling depth after the page structure changes.
