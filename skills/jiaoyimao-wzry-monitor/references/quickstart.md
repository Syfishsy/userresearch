# Quick Start

这个 skill 用来维护和使用交易猫游戏账号监控流程。

它当前已经跑通的能力包括：

- 连接 Chrome 页面采集交易猫列表数据
- 校验是否切到 `最新发布`
- 统计近 `15` 分钟新上架数
- 估算近 `1` 小时新上架数
- 生成日报
- 推送飞书消息
- 导出固定目录下的原始数据和 Excel 友好表

第一次使用时：

1. 先说明要监控哪个游戏。
2. 如果已经有交易猫列表页链接，一起提供。
3. 如果没有给游戏或链接，先补问再继续。

常用说法：

- `$jiaoyimao-wzry-monitor 看最新结果`
- `$jiaoyimao-wzry-monitor 跑一次最新采样`
- `$jiaoyimao-wzry-monitor 重建今日日报`
- `$jiaoyimao-wzry-monitor 重发今日日报到飞书`
- `$jiaoyimao-wzry-monitor 查看固定数据目录`

固定数据入口：

- `E:\AI\交易猫爬取\data\analysis_hub`
- `E:\AI\交易猫爬取\data\excel_exports`

如果换到新游戏，先确认三件事：

1. 列表页链接是否正确。
2. 页面是否支持 `最新发布` 排序。
3. 当前脚本是否还能复用，还是需要改 URL 和输出命名。
