# 系统架构

## 1. 总体流程

```mermaid
flowchart TD
    U[用户输入] --> O[调度器]
    O --> P[画像 Agent]
    P --> C[结构化约束]
    C --> A[POI Agent]
    C --> E[环境 Agent]
    A --> K[(POI + RAG)]
    E --> M[地图/天气/开放时间 API]
    K --> R[规划服务]
    M --> R
    C --> R
    R --> V[审查 Agent]
    V -->|通过| G[讲解 Agent]
    V -->|不通过，最多一次| R
    G --> W[Web/PWA 行程与地图]
    W --> I[近期体验服务]
    I --> S[平台适配器]
    S --> T[近10天主题缓存]
    W --> F[用户反馈]
    F --> O
```

## 2. 设计原则

- Agent 按职责拆分，不按景点拆分。
- 外部事实只来自工具和数据库。
- 路线由确定性算法生成，LLM 不直接计算访问顺序。
- 每个 Agent 使用结构化输入输出，并记录 trace_id。
- 审查与重算设置次数上限，控制延迟和调用成本。
- 实时接口失败时使用带时间戳的缓存，并向用户明确提示。

## 3. 服务边界

| 服务 | 职责 |
|---|---|
| Profile Service | 画像解析、校验和偏好更新 |
| POI Service | POI 检索、增强标签和证据 |
| Environment Service | 地图、天气、开放时间和缓存 |
| Recommendation Service | 候选排序和硬约束过滤 |
| Planning Service | 分日、路线优化和时间表生成 |
| Review Service | 可行性与引用检查 |
| Guide Service | RAG 讲解与推荐解释 |
| Feedback Service | 状态更新和局部重规划 |
| Recent Insight Service | 按路线POI生成近10天评论主题，与离线RAG隔离 |

## 4. 规划状态

```text
RECEIVED
→ PROFILE_PARSED
→ CANDIDATES_READY
→ ENVIRONMENT_READY
→ PLAN_GENERATED
→ PLAN_REVIEWED
→ PRESENTED
→ REPLANNING
```

失败状态必须包含错误类型、降级结果和可重试标记。

## 5. 首期 API

```text
POST /api/v1/profiles/parse
POST /api/v1/plans
GET  /api/v1/plans/{plan_id}
POST /api/v1/plans/{plan_id}/feedback
POST /api/v1/plans/{plan_id}/replan
GET  /api/v1/pois/{poi_id}
GET  /api/v1/cities/{city_id}/metadata
POST /api/v1/recent-insights/jobs
GET  /api/v1/recent-insights/jobs/{job_id}
GET  /api/v1/pois/{poi_id}/recent-insights
```

`POST /plans` 应异步返回 `plan_id`，前端通过轮询或 SSE 获取规划进度。

## 6. 关键质量指标

- 硬约束满足率；
- 每日计划时间误差；
- 跨区折返距离；
- 推荐接受率；
- 动态重规划成功率；
- 事实引用覆盖率；
- 外部 API 缓存命中率；
- 规划总耗时和单次模型成本。
