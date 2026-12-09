# Mission Planner 双语社区版 / Bilingual Community Edition

基于 ArduPilot Mission Planner（GPL-3.0），由 xyfyf 维护的社区本地化分支。上游作者和 ArduPilot 的版权、商标及鸣谢保留。本项目不是 ArduPilot 官方发行版。

## 下载与启动

在 [Releases](https://github.com/xyfyf/MissionPlanner/releases) 下载 Windows 便携 ZIP，完整解压后运行对应的 `Launch-*.cmd`。不要只取出 EXE。需要 Windows 上的 .NET Framework 4.7.2 或更新版本；Windows 10/11 通常已有兼容运行环境。

- `zh-Hans-en`：简体中文在前、英文在后。
- `ru-RU-en`：俄语在前、英文在后。
- `uk-en`：乌克兰语在前、英文在后。

三份包使用相同程序和完整词库，通过启动器选择语言。也可在「配置 / CONFIG → Planner」选择语言，修改后重新启动。启动器明确指定语言，会覆盖上一次保存的语言选择；直接启动 EXE 则沿用设置。

地图默认使用 Bing 卫星地图（必应卫星地图）。首次升级到预览版 3 时，旧版保存的谷歌卫星默认配置会切换为 Bing；之后手动选择的地图会继续保存。

## 本次处理

- 窗体文本、按钮、页签、菜单、工具提示、表头和通用消息资源采用本地语言 / English 顺序。
- PLAN 右侧分组和底部任务设置重新布局；航点指令在显示时本地化，底层命令名、参数编号、数值及 MAVLink 数据保持原样。
- 状态页改用双语名称并按实际文字行高绘制，保留横向滚动；仪表标题和 HUD 状态增加双语显示。
- 右键菜单包含运行期间追加的插件项目；高度和航点输入弹窗保留输入数据、单位和高度参考系。
- 初始设置菜单宽度、行高随双语文本调整。完整参数列表中的长说明自动换行；词库按公开参数元数据的英文原文匹配。
- 离线词库覆盖随源码记录的参数快照。新增或固件专用、未收录的描述仍显示英文；载具发来的原始 STATUSTEXT 消息不改写。

## 语言调研

上游已经有中文、俄语和乌克兰语支持，并非「没有俄语或乌克兰语版」。本分支开始时，仓库包含 69 个 `zh-Hans`、6 个 `ru-RU`、72 个 `ru-KZ`、83 个 `uk` RESX 文件；语言菜单也包含 `ru-RU`、`ru-KZ` 和 `uk`。这些是文件数量，不是翻译完整度。本次将俄语双语资源统一提供为 `ru-RU`，并补充乌克兰语资源。

## 验证与限制

这是预发布版本。短界面术语沿用既有翻译并作人工修订；大量参数长说明和新增俄语、乌克兰语由机器生成，未逐条完成母语技术校对。覆盖率报告只表示指定源码/元数据快照中的文本是否收录，不表示所有运行场景已经验收。不能将本版称为已完成全部人工验证的「100% 汉化」。

构建前运行 `python Tools/Localization/validate_catalogs.py`，检查词库覆盖、.NET 格式占位符、技术标记及英文后缀。C# 回归测试检查语言切换和技术数据不被改写。界面验收和已知限制记录在发行说明中。未完成实机连接或飞行验证。

离线词库内嵌在 `MissionPlanner.Utilities.dll`，程序运行时不会调用翻译服务。词库生成脚本使用 Google Translate 处理公开上游文字，并记录来源。`Tools/Localization/metadata-sources.json` 提供参数快照来源和 SHA-256。

便携包停止使用上游自动覆盖更新；更新请从本仓库 Releases 下载，避免本地化被上游程序覆盖。

## 从源码编译

```powershell
git clone --recurse-submodules https://github.com/xyfyf/MissionPlanner.git
cd MissionPlanner
python Tools/Localization/validate_catalogs.py
dotnet build MissionPlanner.csproj -c Release
dotnet test MissionPlannerTests/MissionPlannerTests.csproj -c Release --filter FullyQualifiedName~BilingualCatalogTests
python Tools/Localization/package_release.py --bin bin/Release/net461 --output dist
```

使用 Windows 和 .NET 8 SDK，或按上游 README 安装 Visual Studio。发布包附 GPL 许可证和精确源码提交信息。请在 Issues 提供页面、语言、显示缩放比例和截图，便于继续完善。
