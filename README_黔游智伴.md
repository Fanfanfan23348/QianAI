# 黔游智伴（QianTour AI）

> 基于旅游知识库、游客兴趣建模、地图服务与实时天气的贵州山地旅游个性化导览系统

> 说明：本文档是早期单景区方案。当前项目已调整为“单城市、多景区、多 Agent
> 协作”的城市级旅游规划系统。开发应以
> [PROJECT_OUTLINE.md](PROJECT_OUTLINE.md) 和 `docs/` 下的架构、路线图文档为准。

## 1. 项目简介

“黔游智伴”面向贵州山地旅游场景，构建一个能够理解游客需求、识别游客兴趣、感知实时环境并生成个性化游览路线的 AI 导览系统。

系统通过地图 API 获取景点位置、距离与导航信息，通过公开旅游资料和游客评论构建旅游目的地 RAG 知识库与 POI 增强属性库，通过天气 API 获取实时天气和小时级预报，再结合游客的兴趣、同行人员、可用时间、体力偏好和实时反馈，为游客生成个性化景点推荐、路线地图和差异化讲解内容。

本项目重点解决以下问题：

1. 普通旅游攻略无法准确匹配不同游客的兴趣。
2. 地图平台能够提供位置和路线，但缺少适老、亲子、摄影、体力强度等旅游体验属性。
3. 静态行程无法根据天气、游客体力和兴趣变化及时调整。
4. 通用大模型容易生成缺乏来源依据或不符合实际开放时间的旅游建议。
5. 贵州山地景区景点分散、坡度差异明显，游客在路线安排和体力分配方面存在困难。

---

## 2. 项目定位

本项目不是普通的旅游聊天机器人，也不是单纯调用大模型生成攻略，而是一个由多源数据和约束规则驱动的个性化导览系统。

系统中各模块的职责如下：

- **地图 API**：提供基础 POI、经纬度、地点搜索、距离计算和路线导航。
- **旅游 RAG 知识库**：提供景点介绍、历史文化、游览建议、注意事项和讲解依据。
- **POI 增强属性库**：存储适老性、亲子性、摄影价值、体力强度、雨天适宜度等旅游决策属性。
- **天气 API**：提供实时天气、小时级预报、降雨概率和天气预警。
- **游客画像模块**：将游客自然语言需求转换为结构化兴趣和约束条件。
- **推荐算法**：根据兴趣匹配、天气适配、时间约束、体力适配和距离成本筛选景点。
- **路线规划模块**：计算景点访问顺序，并生成可视化路线图。
- **大模型**：负责需求理解、推荐解释、个性化讲解和多轮对话。
- **动态反馈模块**：根据游客“喜欢、跳过、有点累、想拍照”等反馈更新后续推荐。

---

## 3. 对应赛题

本项目面向“2026 年贵州省人工智能创业大赛——行业应用赛道——赛题题目三：围绕山地旅游游客兴趣建模与个性化导览”。

当前版本重点实现赛题中的第一个方向：

- 游客兴趣识别；
- 游览节奏评估；
- 个性化景点推荐；
- 个性化路线生成；
- 差异化讲解；
- 小众景点挖掘；
- 基于实时反馈的动态调整。

深度强化学习路径规划、异常行为识别和安全救援辅助可作为后续扩展模块。

---

## 4. 核心功能

### 4.1 旅游目的地知识库

系统从景区官网、文旅部门公开页面、公开旅游资料和合规获取的游客评论中采集数据，经过清洗、切分、向量化后构建 RAG 知识库。

知识库内容包括：

- 景点简介；
- 历史文化；
- 民族文化；
- 非遗项目；
- 开放时间；
- 票价信息；
- 游览注意事项；
- 建议游览时长；
- 摄影提示；
- 亲子活动；
- 适老设施；
- 常见游客问题；
- 游客评论中的真实体验信息。

### 4.2 基础 POI 获取

系统通过地图 API 获取：

- POI 名称；
- 经纬度；
- 地址；
- POI 分类；
- 周边服务设施；
- 步行、驾车或公交距离；
- 预计通行时间；
- 路线坐标点；
- 部分营业时间信息。

地图 API 返回的数据会缓存在本地数据库中，便于标签扩展、测试复现和接口限流控制。

### 4.3 POI 旅游增强属性

地图平台通常不直接提供旅游体验属性，因此系统通过公开资料、游客评论和规则模型构建 POI 增强标签。

主要标签包括：

- 自然景观得分；
- 民族文化得分；
- 摄影价值；
- 美食体验；
- 亲子友好度；
- 老年友好度；
- 休闲适宜度；
- 户外探险强度；
- 步行难度；
- 台阶与坡度等级；
- 建议停留时间；
- 雨天适宜度；
- 拥挤程度；
- 小众程度；
- 休息设施便利度；
- 卫生间和服务点便利度。

### 4.4 游客兴趣画像

游客可以通过自然语言描述需求，例如：

> 我带父母去西江千户苗寨，只有四个小时，喜欢民族建筑和摄影，不想走太多台阶。

大模型将输入解析为结构化画像：

```json
{
  "group_type": "family_with_elderly",
  "available_minutes": 240,
  "interest": {
    "nature": 0.50,
    "culture": 0.90,
    "photography": 0.85,
    "food": 0.30,
    "family": 0.40,
    "leisure": 0.80,
    "adventure": 0.10
  },
  "constraints": {
    "walking_intensity": "low",
    "avoid_stairs": true,
    "budget": null,
    "preferred_content_length": "short"
  }
}
```

### 4.5 天气感知

系统调用天气 API 获取目的地当前及未来数小时的天气数据，包括：

- 天气状况；
- 温度；
- 体感温度；
- 降水概率；
- 风速；
- 能见度；
- 日出与日落时间；
- 暴雨、雷电、大风等预警。

天气数据会参与推荐计算。例如：

- 降雨概率较高时降低户外观景点权重；
- 提高博物馆、非遗体验馆和室内场所权重；
- 高温时减少连续爬坡路线；
- 日落前提高夜景和摄影点权重；
- 强对流预警时停止推荐高风险户外点位。

### 4.6 个性化景点推荐

系统根据以下因素计算每个 POI 的综合推荐得分：

```text
推荐得分 =
兴趣匹配度
+ 天气适配度
+ 时间适配度
+ 体力适配度
+ 距离适配度
+ 新颖性得分
- 拥挤惩罚
- 风险惩罚
```

示例权重：

```text
Score =
0.35 × Interest
+ 0.15 × Weather
+ 0.15 × Time
+ 0.15 × Physical
+ 0.10 × Distance
+ 0.10 × Novelty
- CrowdPenalty
- RiskPenalty
```

权重可通过用户测试、专家评分或后续机器学习进行调整。

### 4.7 路线规划与地图展示

路线规划流程：

1. 根据游客兴趣筛选候选 POI；
2. 根据开放时间、天气和体力条件进行过滤；
3. 调用地图 API 获取候选 POI 之间的距离和预计时间；
4. 根据游客可用时间和建议停留时长计算可访问景点集合；
5. 使用贪心算法、A*、Dijkstra 或带时间窗的启发式算法确定访问顺序；
6. 调用地图 API 生成路线坐标；
7. 在前端地图中展示路线、预计时间和每站说明。

首个 MVP 版本可采用“综合得分优先 + 最近邻 + 时间约束”的启发式算法。

### 4.8 个性化导览讲解

同一景点可以面向不同游客生成不同讲解风格：

- 亲子故事版；
- 历史文化深度版；
- 摄影提示版；
- 老年简明版；
- 休闲短文本版；
- 非遗知识版；
- 语音讲解版。

所有讲解内容优先从 RAG 检索结果中生成，并保留知识来源，降低模型幻觉风险。

### 4.9 动态反馈与路线重规划

游客在游览过程中可以提交反馈：

- 喜欢这里；
- 不感兴趣；
- 跳过该景点；
- 有点累；
- 想多拍照；
- 想找美食；
- 天气变差；
- 剩余时间发生变化。

系统根据反馈更新游客兴趣和约束条件，并重新生成后续路线。

示例：

```text
摄影兴趣：0.70 → 0.88
文化兴趣：0.65 → 0.55
剩余体力：0.80 → 0.45
可接受步行强度：中 → 低
```

---

## 5. 系统架构

```mermaid
flowchart TD
    A[景区官网/文旅公开资料/游客评论] --> B[爬虫与数据清洗]
    B --> C[旅游 RAG 知识库]
    B --> D[POI 增强属性提取]

    E[地图 API] --> F[基础 POI 与路线数据]
    G[天气 API] --> H[实时天气与预警]

    I[游客自然语言需求] --> J[大模型需求解析]
    J --> K[游客兴趣画像]

    C --> L[候选景点检索]
    D --> L
    F --> L
    H --> L
    K --> L

    L --> M[个性化推荐算法]
    M --> N[路线规划模块]
    N --> O[地图路线展示]

    C --> P[个性化讲解生成]
    K --> P
    O --> Q[游客端应用]
    P --> Q

    Q --> R[游客反馈]
    R --> K
    R --> N
```

---

## 6. 技术架构建议

### 6.1 前端

可选技术：

- Vue 3；
- React；
- UniApp；
- 微信小程序；
- 高德地图 JS API；
- 百度地图 JS API；
- Mapbox；
- Leaflet。

首个版本建议采用：

```text
Vue 3 + 高德地图 JS API
```

### 6.2 后端

可选技术：

- Python 3.10+；
- FastAPI；
- Flask；
- Django。

首个版本建议采用：

```text
FastAPI + SQLAlchemy
```

### 6.3 数据库

建议组合：

- PostgreSQL：结构化 POI、游客画像、行为日志；
- PostGIS：空间数据扩展；
- Chroma、Milvus、FAISS 或 pgvector：向量知识库；
- Redis：接口缓存与会话状态。

首个版本可简化为：

```text
PostgreSQL + pgvector + Redis
```

### 6.4 大模型与嵌入模型

可接入：

- 通义千问；
- DeepSeek；
- OpenAI 兼容接口；
- 本地开源模型；
- 其他支持 Function Calling 的模型。

模型主要用于：

- 游客需求解析；
- 评论属性抽取；
- RAG 问答；
- 个性化讲解；
- 推荐解释；
- 多轮对话。

### 6.5 爬虫与文本处理

建议工具：

- Requests；
- BeautifulSoup；
- Scrapy；
- Playwright；
- Pandas；
- Jieba；
- Sentence Transformers；
- 大模型结构化抽取。

爬虫需遵守目标网站服务条款、robots 规则、访问频率限制及个人信息保护要求。

---

## 7. 项目目录

```text
qian-tour-ai/
├── README.md
├── LICENSE
├── requirements.txt
├── .env.example
├── docker-compose.yml
├── docs/
│   ├── architecture.md
│   ├── data_source_statement.md
│   ├── api_documentation.md
│   ├── test_report.md
│   └── competition_submission.md
├── data/
│   ├── raw/
│   │   ├── official_pages/
│   │   ├── reviews/
│   │   └── map_poi/
│   ├── processed/
│   │   ├── poi_base.csv
│   │   ├── poi_enriched.csv
│   │   ├── knowledge_chunks.jsonl
│   │   └── review_features.csv
│   └── sample/
│       ├── sample_users.json
│       ├── sample_pois.json
│       └── sample_weather.json
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── profile.py
│   │   ├── recommend.py
│   │   ├── route.py
│   │   ├── guide.py
│   │   └── feedback.py
│   ├── services/
│   │   ├── llm_service.py
│   │   ├── rag_service.py
│   │   ├── map_service.py
│   │   ├── weather_service.py
│   │   ├── profile_service.py
│   │   ├── recommendation_service.py
│   │   └── route_service.py
│   ├── models/
│   │   ├── poi.py
│   │   ├── user.py
│   │   ├── behavior.py
│   │   └── route.py
│   ├── algorithms/
│   │   ├── scoring.py
│   │   ├── interest_model.py
│   │   └── route_planner.py
│   └── prompts/
│       ├── user_profile.txt
│       ├── poi_extraction.txt
│       ├── guide_generation.txt
│       └── recommendation_explanation.txt
├── crawler/
│   ├── spiders/
│   ├── pipelines/
│   ├── cleaners/
│   └── run.py
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
├── scripts/
│   ├── init_database.py
│   ├── import_poi.py
│   ├── build_knowledge_base.py
│   ├── generate_sample_data.py
│   └── evaluate.py
└── tests/
    ├── test_profile.py
    ├── test_recommendation.py
    ├── test_route.py
    ├── test_rag.py
    └── test_api.py
```

---

## 8. 数据表设计

### 8.1 基础 POI 表 `poi_base`

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 本地 POI 编号 |
| map_poi_id | string | 地图平台 POI 编号 |
| name | string | POI 名称 |
| category | string | POI 类别 |
| longitude | float | 经度 |
| latitude | float | 纬度 |
| address | string | 地址 |
| opening_hours | string | 开放时间 |
| phone | string | 联系电话 |
| source | string | 数据来源 |
| updated_at | datetime | 更新时间 |

### 8.2 POI 增强属性表 `poi_enriched`

| 字段 | 类型 | 说明 |
|---|---|---|
| poi_id | string | 关联基础 POI |
| nature_score | float | 自然景观得分 |
| culture_score | float | 文化得分 |
| photography_score | float | 摄影价值 |
| food_score | float | 美食体验 |
| family_score | float | 亲子友好度 |
| elderly_score | float | 老年友好度 |
| leisure_score | float | 休闲适宜度 |
| adventure_score | float | 探险属性 |
| difficulty_level | int | 游览难度 1—5 |
| stairs_level | string | 台阶等级 |
| recommended_minutes | int | 建议停留时间 |
| rain_suitability | float | 雨天适宜度 |
| crowd_score | float | 拥挤程度 |
| niche_score | float | 小众程度 |
| rest_facility_score | float | 休息设施得分 |
| evidence_count | int | 支撑评论或资料数量 |
| confidence | float | 标签置信度 |
| updated_at | datetime | 更新时间 |

### 8.3 游客画像表 `user_profile`

| 字段 | 类型 | 说明 |
|---|---|---|
| user_id | string | 匿名游客编号 |
| group_type | string | 独自、情侣、亲子、老年同行等 |
| available_minutes | int | 可用时间 |
| budget | float | 预算 |
| walking_intensity | string | 低、中、高 |
| interest_vector | json | 兴趣向量 |
| content_preference | string | 简短、标准、深度 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

### 8.4 行为日志表 `behavior_log`

| 字段 | 类型 | 说明 |
|---|---|---|
| event_id | string | 行为编号 |
| user_id | string | 游客编号 |
| session_id | string | 本次游览会话 |
| poi_id | string | 相关 POI |
| event_type | string | 点击、收藏、跳过、到达、离开等 |
| timestamp | datetime | 行为时间 |
| dwell_seconds | int | 停留时长 |
| feedback_value | string | 喜欢、有点累等反馈 |
| longitude | float | 经度 |
| latitude | float | 纬度 |

---

## 9. POI 增强标签生成

### 9.1 数据来源

- 景区官方网站；
- 文旅部门公开资料；
- 地图平台公开信息；
- 公开游客评论；
- 公开旅游攻略；
- 景区服务设施说明；
- 人工核验记录。

### 9.2 标签提取流程

```text
公开网页与评论
→ 数据采集
→ 去重与清洗
→ 文本切分
→ 关键词和规则识别
→ 大模型结构化抽取
→ 多来源证据融合
→ 置信度计算
→ 人工抽样核验
→ 写入增强属性库
```

### 9.3 老年友好度示例

老年友好度可由以下指标构成：

```text
老年友好度 =
30% × 步行与坡度适配
+ 20% × 台阶负担
+ 20% × 接驳与交通便利
+ 15% × 休息设施
+ 10% × 卫生间与医疗设施
+ 5% × 游客评价倾向
```

结果应表述为“基于公开信息和游客评论推断的适老化评分”，不得作为医疗或绝对安全判断。

---

## 10. API 设计

### 10.1 解析游客需求

```http
POST /api/profile/parse
```

请求：

```json
{
  "query": "我带父母去西江千户苗寨，只有四个小时，喜欢建筑和摄影，不想爬太多台阶。"
}
```

响应：

```json
{
  "group_type": "family_with_elderly",
  "available_minutes": 240,
  "interest": {
    "culture": 0.90,
    "photography": 0.85,
    "leisure": 0.75
  },
  "constraints": {
    "walking_intensity": "low",
    "avoid_stairs": true
  }
}
```

### 10.2 获取推荐景点

```http
POST /api/recommend
```

请求：

```json
{
  "user_id": "U001",
  "destination": "西江千户苗寨",
  "current_location": {
    "longitude": 108.17,
    "latitude": 26.49
  }
}
```

### 10.3 生成路线

```http
POST /api/route/plan
```

请求：

```json
{
  "user_id": "U001",
  "poi_ids": ["P001", "P003", "P008"],
  "start_time": "2026-07-01T13:00:00",
  "available_minutes": 240
}
```

### 10.4 获取个性化讲解

```http
POST /api/guide/generate
```

请求：

```json
{
  "user_id": "U001",
  "poi_id": "P003",
  "style": "photography_short"
}
```

### 10.5 提交游客反馈

```http
POST /api/feedback
```

请求：

```json
{
  "user_id": "U001",
  "poi_id": "P003",
  "feedback": "tired"
}
```

系统接收反馈后更新用户画像，并重新计算剩余路线。

---

## 11. 环境变量

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

示例配置：

```env
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000

DATABASE_URL=postgresql://postgres:password@localhost:5432/qian_tour
REDIS_URL=redis://localhost:6379/0

LLM_API_KEY=your_llm_api_key
LLM_BASE_URL=https://your-llm-endpoint
LLM_MODEL=your-model-name

EMBEDDING_MODEL=your-embedding-model

MAP_API_KEY=your_map_api_key
MAP_API_BASE_URL=https://your-map-api-endpoint

WEATHER_API_KEY=your_weather_api_key
WEATHER_API_BASE_URL=https://your-weather-api-endpoint

VECTOR_STORE=pgvector
LOG_LEVEL=INFO
```

不得将真实密钥提交到 GitHub。

---

## 12. 本地运行

### 12.1 克隆项目

```bash
git clone https://github.com/your-team/qian-tour-ai.git
cd qian-tour-ai
```

### 12.2 创建虚拟环境

```bash
python -m venv .venv
```

Windows：

```bash
.venv\Scripts\activate
```

macOS/Linux：

```bash
source .venv/bin/activate
```

### 12.3 安装依赖

```bash
pip install -r requirements.txt
```

### 12.4 启动数据库

```bash
docker compose up -d postgres redis
```

### 12.5 初始化数据库

```bash
python scripts/init_database.py
```

### 12.6 导入 POI 数据

```bash
python scripts/import_poi.py
```

### 12.7 构建 RAG 知识库

```bash
python scripts/build_knowledge_base.py
```

### 12.8 启动后端

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

访问接口文档：

```text
http://localhost:8000/docs
```

### 12.9 启动前端

```bash
cd frontend
npm install
npm run dev
```

---

## 13. MVP 建设范围

首个版本建议只选择一个景区进行验证，例如：

- 西江千户苗寨；
- 黄果树景区；
- 荔波小七孔；
- 万峰林；
- 梵净山周边区域。

建议 MVP 数据规模：

| 数据项 | 建议规模 |
|---|---:|
| 试点景区 | 1 个 |
| 基础 POI | 30—50 个 |
| 景点增强标签 | 每个 POI 10—15 个 |
| 知识库文本 | 每个 POI 300—1000 字 |
| 游客评论 | 3000—10000 条 |
| 测试用户 | 30—100 人 |
| 模拟游客 | 500—2000 人 |
| 行为日志 | 10000—50000 条 |
| 测试情境 | 5—10 种 |

---

## 14. 演示场景

### 场景一：老年同行

游客输入：

> 我带父母去西江千户苗寨，游览四小时，喜欢民族建筑和摄影，不想走太多台阶。

系统输出：

- 低强度路线；
- 适老景点；
- 休息点；
- 较短步行距离；
- 简短讲解；
- 摄影点推荐；
- 每一站的推荐依据。

### 场景二：天气变化

初始天气晴朗，系统推荐观景台。随后天气 API 返回未来一小时降雨概率升高。

系统执行：

- 降低户外观景点权重；
- 推荐博物馆或非遗体验点；
- 更新路线；
- 提示路面湿滑；
- 显示新的预计游览时间。

### 场景三：兴趣动态更新

游客连续收藏摄影点，并跳过两个表演项目。

系统执行：

- 提高摄影兴趣权重；
- 降低表演类 POI 权重；
- 推荐小众拍摄点；
- 生成摄影版导览内容；
- 更新后续路线。

---

## 15. 测试与评价指标

### 15.1 功能指标

- 游客需求解析成功率；
- POI 检索成功率；
- 天气接口调用成功率；
- 地图路线生成成功率；
- RAG 回答可溯源率；
- 动态重规划成功率；
- 系统平均响应时间。

### 15.2 推荐效果指标

- Precision@K；
- Recall@K；
- NDCG@K；
- 推荐接受率；
- 实际访问率；
- 兴趣匹配满意度；
- 路线强度匹配度；
- 小众景点发现率；
- 平均路线绕行率；
- 计划完成率。

### 15.3 RAG 质量指标

- 回答准确性；
- 回答完整性；
- 来源一致性；
- 幻觉率；
- 检索召回率；
- 引用覆盖率。

### 15.4 用户测试

建议设置对照组：

- A 组：普通热门景点推荐；
- B 组：基于兴趣的静态推荐；
- C 组：兴趣 + 天气 + 体力 + 动态反馈推荐。

比较三组在以下方面的差异：

- 推荐满意度；
- 路线接受率；
- 游览完成率；
- 体力适配度；
- 再次使用意愿。

---

## 16. 数据合规说明

项目仅采集和处理公开、授权或模拟数据。

数据处理原则：

1. 不采集与项目无关的个人身份信息。
2. 游客 ID 采用匿名编号。
3. 不保存真实姓名、手机号和精确家庭地址。
4. 爬虫遵守网站服务条款和访问频率限制。
5. 对游客评论进行去标识化处理。
6. 明确区分公开真实数据、人工标注数据和模拟数据。
7. 记录每条数据的来源、采集时间和处理方式。
8. 适老评分、体力评分和天气建议仅用于旅游辅助，不构成医疗或绝对安全保证。
9. 外部 API 返回结果应设置缓存、超时和异常降级机制。

---

## 17. 异常处理与降级策略

### 地图 API 不可用

- 使用本地缓存 POI；
- 使用预计算距离矩阵；
- 返回已有路线；
- 提示用户导航服务暂时不可用。

### 天气 API 不可用

- 使用最近一次缓存天气；
- 将天气权重设为中性；
- 明确提示天气数据更新时间。

### 大模型不可用

- 使用规则模板解析基础需求；
- 返回结构化推荐结果；
- 使用预生成景点介绍。

### RAG 检索失败

- 返回官方基础简介；
- 不生成无依据的扩展内容；
- 记录失败日志供后续修复。

---

## 18. 比赛交付物

根据比赛要求，项目应准备以下材料：

### 18.1 技术方案文档

包括：

- 问题分析；
- 项目目标；
- 技术选型；
- 算法设计；
- 系统架构；
- 数据流程；
- 创新点；
- 应用价值；
- 商业模式；
- 风险与合规。

### 18.2 可运行代码与完整数据

包括：

- 前后端源代码；
- 数据库建表脚本；
- 示例数据；
- 依赖环境；
- 部署文档；
- API 文档；
- 模型和 Prompt 说明。

### 18.3 系统演示视频

视频时长不超过 5 分钟，建议内容：

1. 项目痛点；
2. 用户输入需求；
3. 游客画像生成；
4. 天气和地图数据调用；
5. 个性化推荐；
6. 路线地图展示；
7. 个性化讲解；
8. 用户反馈；
9. 路线动态更新；
10. 技术与应用价值总结。

### 18.4 测试验证报告

包括：

- 测试环境；
- 测试数据；
- 测试方法；
- 功能测试；
- 推荐效果测试；
- RAG 质量测试；
- 系统性能测试；
- 用户测试；
- 结果分析。

### 18.5 数据来源说明

包括：

- 数据名称；
- 数据来源；
- 获取方式；
- 采集时间；
- 数据规模；
- 清洗方法；
- 标签生成方法；
- 是否为真实、公开、人工或模拟数据；
- 数据合规说明；
- 复现方法。

---

## 19. 项目创新点

1. **地图基础数据与旅游体验属性融合**  
   地图 API 解决“在哪里、怎么走”，旅游增强属性解决“适合谁、为什么推荐”。

2. **基于多源公开数据的 POI 旅游标签构建**  
   从官方资料和游客评论中提取适老、亲子、摄影、体力和天气适配等属性。

3. **兴趣、体力、时间与天气联合推荐**  
   推荐不再只依赖景点热度，而是综合游客偏好和实时环境。

4. **RAG 驱动的可溯源个性化讲解**  
   讲解内容基于目的地知识库生成，降低通用大模型的幻觉风险。

5. **基于游客反馈的动态路线更新**  
   游客在游览过程中改变兴趣或体力状态后，系统能够重新规划后续行程。

6. **面向贵州山地旅游的场景适配**  
   将坡度、台阶、步行强度、观景时段和雨天适配纳入推荐逻辑。

---

## 20. 后续规划

### 第一阶段：可运行 MVP

- 完成一个景区的 POI 数据；
- 接入地图、天气和大模型 API；
- 建立 RAG 知识库；
- 实现游客画像；
- 实现静态推荐和路线地图；
- 实现基础反馈更新。

### 第二阶段：动态兴趣建模

- 引入行为日志；
- 记录点击、停留、收藏和跳过；
- 建立序列化兴趣模型；
- 实现实时画像更新；
- 优化推荐权重。

### 第三阶段：强化学习路线规划

- 构建仿真游览环境；
- 定义状态、动作和奖励函数；
- 引入实时客流、体力和天气变化；
- 训练动态路径规划模型；
- 与启发式算法进行对比。

### 第四阶段：安全守护

- 偏离路线识别；
- 长时间静止识别；
- 高风险区域预警；
- 救援点和医疗点推荐；
- 弱网条件下的离线安全信息。

---

## 21. 团队分工建议

| 角色 | 主要任务 |
|---|---|
| 产品与旅游研究 | 用户需求、旅游场景、POI 标签体系、测试设计 |
| 数据工程 | 爬虫、数据清洗、数据库、数据来源说明 |
| 算法工程 | 游客画像、推荐算法、路线规划、评价指标 |
| 大模型工程 | RAG、Prompt、结构化抽取、讲解生成 |
| 后端开发 | API、数据库、第三方接口、缓存与日志 |
| 前端开发 | 地图展示、游客交互、路线可视化 |
| 测试与运营 | 测试报告、演示视频、商业模式、景区合作 |

---

## 22. 开源与许可

本项目暂定采用 MIT License。第三方地图、天气、大模型和数据源的使用应分别遵守其服务协议与授权要求。

---

## 23. 项目状态

当前状态：`MVP 设计阶段`

计划完成：

- [ ] 确定试点景区
- [ ] 接入地图 API
- [ ] 接入天气 API
- [ ] 接入大模型 API
- [ ] 完成基础 POI 缓存
- [ ] 完成 POI 增强标签
- [ ] 构建 RAG 知识库
- [ ] 完成游客画像解析
- [ ] 完成景点推荐算法
- [ ] 完成路线规划
- [ ] 完成地图可视化
- [ ] 完成动态反馈
- [ ] 完成测试报告
- [ ] 完成演示视频

---

## 24. 联系方式

项目负责人：待填写  
团队名称：待填写  
联系邮箱：待填写  
GitHub：待填写
