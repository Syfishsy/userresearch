# 交易猫监控 Skill

这个仓库主要提供一个可复用的 Codex skill：

- [skills/jiaoyimao-wzry-monitor](E:\AI\交易猫爬取\skills\jiaoyimao-wzry-monitor)

它用来维护和使用交易猫游戏账号监控流程，当前已经覆盖这些能力：

- 连接 Chrome 页面采集交易猫列表数据
- 校验是否切到 `最新发布`
- 统计近 `15` 分钟新上架数
- 估算近 `1` 小时新上架数
- 生成日报
- 推送飞书消息
- 导出固定目录下的原始数据和 Excel 友好表

## 怎么用

直接调用这个 skill：

```text
$jiaoyimao-wzry-monitor
```

常用说法：

- `$jiaoyimao-wzry-monitor 看最新结果`
- `$jiaoyimao-wzry-monitor 跑一次最新采样`
- `$jiaoyimao-wzry-monitor 重建今日日报`
- `$jiaoyimao-wzry-monitor 重发今日日报到飞书`
- `$jiaoyimao-wzry-monitor 查看固定数据目录`

第一次使用时，如果还没说明游戏名，先告诉它要跑哪个游戏；如果你已经有交易猫列表页链接，也一起提供。

简短说明见：

- [skills/jiaoyimao-wzry-monitor/references/quickstart.md](E:\AI\交易猫爬取\skills\jiaoyimao-wzry-monitor\references\quickstart.md)
