# 近期游客印象数据库

## 定位

近期游客印象不是在用户生成路线时现场爬取，而是后台统一采集、统一聚合、每日更新。
所有用户共享同一份 SQLite 数据库，路线规划只按高德 POI ID 查询结果。

这与项目的离线 RAG 知识库相互独立：

| 数据层 | 更新频率 | 用途 |
|---|---:|---|
| 离线目的地知识库 | 构建期或低频更新 | 景点介绍、属性、适合人群、基础游玩方法 |
| 近期游客印象库 | 每日更新 | 最近 10 天的人流、交通、天气影响、拍照、体力和开放状态 |

## 数据流

```mermaid
flowchart LR
    A["L2 目的地名单"] --> B["生成小红书检索任务"]
    B --> C["后台采集公开内容"]
    C --> D["10 日过滤、去重、POI 校验"]
    D --> E["主题统计与游玩建议"]
    E --> F[("recent_insights.sqlite3")]
    F --> G["路线规划 API"]
    G --> H["手机端地图和景点卡片"]
```

用户请求只执行 `F -> G -> H`，不会触发小红书访问。

## 数据库

默认路径：

```text
data/runtime/recent_insights.sqlite3
```

主要表：

- `recent_insights`：每个 POI 当前有效的近 10 日印象。
- `recent_insight_runs`：每日更新任务的开始时间、状态、更新数量和错误。

数据以 `map_poi_id` 为主键，与 L2 目的地和路线结果直接对应。一次更新结果默认有效
36 小时，避免定时任务短暂失败后立即让全部数据消失；超过有效期后前端不展示旧印象。

## 首次运行

首次需要可见浏览器完成登录或安全验证：

```powershell
python scripts\update_recent_insights_daily.py --destination-limit 10 --headed
```

确认能正常采集后，测试数据库状态：

```powershell
python app.py
```

访问：

```text
http://127.0.0.1:8000/api/health
```

返回中的 `recent_insights.fresh` 表示当前可直接提供给用户的景点数量。

## 每日更新

更新所有 L2 目的地：

```powershell
python scripts\update_recent_insights_daily.py
```

脚本会依次执行：

1. 为全部 L2 目的地生成每日关键词任务。
2. 采集公开笔记并覆盖本次原始 JSONL。
3. 过滤最近 10 日数据、去重并验证 POI。
4. 更新 SQLite 中达到最低样本数的景点。
5. 记录本次任务状态。

调试时只更新前 20 个目的地：

```powershell
python scripts\update_recent_insights_daily.py --destination-limit 20 --headed
```

## Windows 定时任务

确认无界面采集可用后，以项目 Python 的绝对路径创建每日任务。例如每天 03:00 执行：

```powershell
schtasks /Create /SC DAILY /TN "QianTour Recent Insights" /ST 03:00 /TR "\"C:\Path\To\python.exe\" \"C:\Users\zhang\PycharmProjects\Qian_AI\scripts\update_recent_insights_daily.py\"" /F
```

生产部署时建议将采集任务和用户 API 分成两个进程，并对数据库文件做每日备份。

## 合规边界

- 仅处理无需绕过验证即可访问的公开内容。
- 不在仓库中提交 Cookie、账号信息或原始用户身份数据。
- 遇到登录失效或安全验证时停止采集并保留上一版未过期数据。
- 前端只展示聚合主题、样本量和建议，不展示用户昵称等个人信息。
