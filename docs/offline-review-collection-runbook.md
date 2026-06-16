# 离线评论采集执行手册

## 1. 本轮目标

先验证两个POI：

- 甲秀楼；
- 青岩古镇。

每个平台每个POI最多采集30条，目标不是数据量，而是验证：

- 平台地点搜索和POI匹配；
- 评论或笔记正文提取；
- 发布时间、评分和来源URL；
- 匿名化和去重；
- DeepSeek主题与属性抽取；
- 聚合结果能否进入离线L2/L3和RAG。

目标文件：

```text
data/sample/offline_collection_targets.csv
```

## 2. 准备Cookie

在浏览器中正常登录本人账号，将Cookie导出为JSON，并分别保存到：

```text
secrets/ctrip_cookies.json
secrets/xiaohongshu_cookies.json
```

不要把Cookie发到聊天、提交到Git或放入前端。完成后运行：

```powershell
python scripts/validate_review_cookies.py
```

必须看到：

```text
ctrip: OK
xiaohongshu: OK
```

遇到验证码、登录失效或平台访问限制时停止，不实现规避逻辑。

## 3. 采集器职责

每个平台适配器只负责将正常可见内容转换为统一原始记录：

```json
{
  "source": "ctrip",
  "source_poi_id": "platform-poi-id",
  "map_poi_id": "B035301NFU",
  "poi_name": "甲秀楼",
  "published_at": "2026-06-01T12:00:00+08:00",
  "collected_at": "2026-06-13T12:00:00+08:00",
  "rating": 4.5,
  "text": "匿名化后的正文",
  "source_url": "https://...",
  "content_type": "review",
  "is_anonymized": true
}
```

输出目录：

```text
data/raw/reviews/ctrip/
data/raw/reviews/xiaohongshu/
```

### 按L1名单采集携程

L1名单默认路径：

```text
data/processed/guiyang_poi_l1.csv
```

名单至少需要包含 `map_poi_id`、`name`、`district` 三列。先生成携程映射：

```powershell
python scripts\discover_ctrip_pois.py --targets data\processed\guiyang_poi_l1.csv --max-list-pages 100
```

映射文件 `data/processed/reviews/ctrip_poi_mapping.csv` 使用三种状态：

- `matched`：详情页名称已验证，可以采集；
- `not_found`：贵阳携程景点列表中没有发现候选；
- `needs_review`：发现相似候选，但详情页名称无法可靠确认。

只采集 `matched` 记录的全部可用评论：

```powershell
python scripts\collect_ctrip_reviews.py --max-items 0 --page-size 20 --delay 2.5 --timeout 45 --retries 3
```

采集结果中的有效评论数、最近评论时间、匹配置信度和内容质量用于
L1到L2筛选；携程 `not_found` 只表示该平台未找到，不能单独作为淘汰POI的依据。

## 4. 清洗顺序

```text
原始记录
→ 删除作者身份字段
→ 正文规范化
→ 评论哈希去重
→ POI名称/位置匹配
→ 广告和无关内容识别
→ 时间和来源校验
→ 统一JSONL
```

清洗后的文件：

```text
data/processed/reviews/normalized_reviews.jsonl
data/processed/reviews/review_rejects.jsonl
```

## 5. DeepSeek处理

先处理20—50条样本，不直接处理全部内容。单条输出：

- POI匹配置信度；
- 是否广告或无关；
- 情绪；
- 固定主题和开放主题；
- 摄影、亲子、适老、体力、台阶、拥挤等属性；
- 短证据片段；
- 抽取置信度。

统计程序负责计算比例和均值，DeepSeek不得自行估算。

## 6. L2/L3和RAG输出

离线流水线最终生成：

```text
poi_l2.csv
poi_l2_review_queue.csv
poi_attributes.csv
poi_long_term_topics.json
knowledge_chunks.jsonl
```

- L2：确认是具有真实游客体验的独立旅游目的地；
- L3：具有稳定评论属性和长期主题；
- RAG：只写清洗后的摘要、主题、短证据和来源，不存大段原评论。

## 7. 本轮验收

- 两个平台至少一个能够正常采集；
- 每个POI至少获得10条有效内容；
- 不保存作者昵称、ID和头像；
- 重复内容可识别；
- POI匹配错误进入审核队列；
- DeepSeek输出合法JSON；
- 生成两个POI的长期主题和属性报告；
- 数据未进入近期体验缓存或在线服务。

## 8. 扩大规模

两个POI通过后：

1. 扩展到20个核心POI；
2. 每个平台每个POI采集50—200条；
3. 根据失败率调整速率与任务队列；
4. 再扩展到全部高价值L1 POI；
5. 按月增量更新离线RAG。
