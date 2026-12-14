# pgvector 索引选型与调参

## 两种索引怎么选

| 索引 | 建索引速度 | 查询速度 | 召回 | 适用 |
| --- | --- | --- | --- | --- |
| 无索引 | - | 全表扫描，慢 | 100% | 小于 1 万行 |
| IVFFlat | 快 | 快 | 取决于 `lists`/`probes` | 静态数据，写入少 |
| HNSW | 慢、吃内存 | 很快 | 高 | 在线写入，量大 |

结论：文档库会持续增量写入，选 HNSW。

## 建索引

```sql
-- 维度必须和列定义一致
CREATE INDEX IF NOT EXISTS chunks_embedding_idx
ON chunks USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

## 参数含义

- `m`：每个节点的邻居数，越大召回越高、内存越大，16 是常用起点。
- `ef_construction`：建索引时的候选集大小，64~200，越大建得越慢但质量越好。
- `hnsw.ef_search`：查询时动态扫描范围，默认 40，调大召回更高但更慢。

```sql
SET hnsw.ef_search = 100;
```

## 经验值

1. 10 万行以内，`m=16`、`ef_construction=64` 足够，召回 0.95 以上。
2. 索引必须在**数据灌完之后**建，边写边建会慢一个数量级。
3. 索引大小约为原始向量的 1.2~1.5 倍，1024 维 × 10 万行大约 0.5GB，内存要留够。
4. 距离运算符必须和索引的 `ops` 匹配：`<=>` 配 `vector_cosine_ops`，用错会退化成全表扫描。

## 验证方法

```sql
EXPLAIN ANALYZE
SELECT id FROM chunks ORDER BY embedding <=> '[0.1,0.2]'::vector LIMIT 5;
```

出现 `Index Scan using chunks_embedding_idx` 才算生效；出现 `Seq Scan` 说明运算符或 `ops` 不匹配。
