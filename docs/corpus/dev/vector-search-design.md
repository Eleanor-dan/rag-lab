# 向量检索接口设计

## 接口

`POST /search`，输入 query 文本与 top_k，返回命中的片段及其分数。

## 参数

| 字段 | 类型 | 必填 | 默认 | 说明 |
| --- | --- | --- | --- | --- |
| `q` | string | 是 | - | 查询文本，长度限制 512 字 |
| `top_k` | int | 否 | 5 | 1~50，超过按 50 截断 |
| `source_prefix` | string | 否 | null | 按来源目录过滤，如 `ops/` |
| `min_score` | float | 否 | 0.2 | 低于阈值的直接丢弃 |
| `rerank` | bool | 否 | false | 是否走二阶段重排 |

## 返回结构

```json
{
  "query": "pgvector 建索引",
  "hits": [
    {"source": "ops/pgvector-deploy.md", "heading": "建索引", "score": 0.83, "content": "..."}
  ],
  "took_ms": 38
}
```

## 实现要点

1. 查询向量必须用**和入库同一个模型、同一维度**，否则结果全错但不报错。
2. pgvector 的距离运算符和索引类型要对齐：余弦用 `<=>` 配 `vector_cosine_ops`。
3. `source_prefix` 用 `LIKE 'ops/%'`，命中前缀索引；不带前缀时走全表，要限制 top_k。
4. 分数 = `1 - 余弦距离`，范围 0~1，前端直接展示成百分比即可。

## 空结果处理

`hits` 为空时不要返回 500，返回 200 + 空数组，让前端决定是提示“没找到”还是降级到通用回答。低于 `min_score` 的片段会被过滤，这时也要保留 `query` 原样，方便排查是检索没召回还是阈值太高。

## 后续

- 增加 `debug=true` 返回未过滤的候选，便于调参。
- 增加多 query 扩展（同义改写），先并行检索再按分数合并去重。
