# 检索服务监控指标

## 核心指标

| 指标 | 含义 | 告警阈值 | 处理 |
| --- | --- | --- | --- |
| `search_p95_ms` | 检索 P95 延迟 | > 500ms 持续 5 分钟 | 查索引是否失效 |
| `search_qps` | 每秒查询数 | 突增 3 倍 | 查是否被刷 |
| `empty_hit_rate` | 空结果比例 | > 15% | 查语料覆盖与阈值 |
| `embed_fail_rate` | embedding 失败率 | > 2% | 查上游状态 |
| `ingest_lag_min` | 入库延迟 | > 120 分钟 | 查调度与队列 |
| `db_conn_used` | 连接池占用 | > 80% | 扩容或查慢查询 |

## 日志字段

```json
{
  "ts": "2026-12-10T18:22:31+08:00",
  "event": "search",
  "query_hash": "a1b2c3",
  "top_k": 5,
  "hit_count": 3,
  "took_ms": 41,
  "source_filter": "ops/"
}
```

只记 `query_hash` 不记原文，避免日志里出现业务敏感内容。

## 排查顺序

1. 先看 `took_ms` 是整体慢还是个别慢，个别慢通常是冷缓存。
2. 再看 `hit_count`，全 0 说明 embedding 或索引有问题。
3. 看数据库：`pg_stat_activity` 有无长事务，`EXPLAIN` 有无全表扫描。
4. 最后看上游模型。

## 看板建议

- 一行放 QPS 与错误率，一行放延迟分位数（P50/P95/P99），别只放平均值。
- 空结果率单独一张图，按 `source_prefix` 拆维度，能快速发现某类文档没被召回。
- 入库任务用“最后成功时间”而不是“任务状态”，状态是 running 但卡住最坑。
