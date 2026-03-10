# 王者荣耀定时采样与日报

## 推荐执行频率

第一版建议每小时执行一次采样脚本。

如果你想先保守一点，也可以每天执行 6 次：

- 09:00
- 12:00
- 15:00
- 18:00
- 21:00
- 23:00

## 执行顺序

每天持续执行：

1. `run_wzry_sample.py`
2. `build_wzry_daily_report.py`

第一步负责记快照。

第二步负责把同一天已经积累的采样摘要合并成日报。

## 推荐命令

如果你使用已经确认可用的 Python：

`C:\Program Files\LobsterAI\resources\python-win\python.exe`

采样命令可以用：

```powershell
& 'C:\Program Files\LobsterAI\resources\python-win\python.exe' -c "import sys; sys.path.append(r'E:\AI\交易猫爬取\src'); import runpy; sys.argv=['run_wzry_sample.py']; runpy.run_path(r'E:\AI\交易猫爬取\scripts\run_wzry_sample.py', run_name='__main__')"
```

日报命令可以用：

```powershell
& 'C:\Program Files\LobsterAI\resources\python-win\python.exe' -c "import sys; sys.path.append(r'E:\AI\交易猫爬取\src'); import runpy; sys.argv=['build_wzry_daily_report.py']; runpy.run_path(r'E:\AI\交易猫爬取\scripts\build_wzry_daily_report.py', run_name='__main__')"
```

## Windows 任务计划程序

可以建两个基本任务：

- 任务 A：每小时执行一次采样
- 任务 B：每天 23:59 执行一次日报汇总

如果你想看盘中变化，也可以让任务 B 每小时跟着跑一次，它会不断覆盖当天日报文件。

## 输出位置

默认输出：

- 原始快照：`data/wzry_samples.jsonl`
- 原始样本库：`data/wzry_samples.sqlite`
- 单次采样摘要：`data/summaries/*.json`
- 每日日报：`data/daily_reports/*.json`
- 日报数据库：`data/daily_reports.sqlite`

## 当前口径提醒

- `quick_estimate` 是抽样估算，不是真实平台上架流水。
- `new_in_last_hour_count` 是当前样本里的最近 1 小时发布数。
- 每日日报只有在当天已有多次采样时才更有意义。
