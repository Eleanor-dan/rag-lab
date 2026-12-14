# 检索 API 规格说明（v1）

## 端点

`POST /search`，`Content-Type: application/json`。

## 请求体

```json
{
  "q": "pgvector 怎么建 HNSW 索引",
  "top_k": 5,
  "source_prefix": "ops/",
  "min_score": 0.2,
  "rerank": false
}
```

## 字段约束

| 字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `q` | string | 是 | 1~512 字符，去首尾空白 |
| `top_k` | integer | 否 | 1~50，默认 5 |
| `source_prefix` | string | 否 | 以 `/` 结尾更精确，缺省不过滤 |
| `min_score` | number | 否 | 0~1，默认 0.2 |
| `rerank` | boolean | 否 | 默认 false，开启后延迟增加约 80ms |

## 响应

```json
{
  "query": "pgvector 怎么建 HNSW 索引",
  "hits": [
    {
      "source": "ops/hnsw-tuning.md",
      "heading": "建索引",
      "score": 0.83,
      "content": "CREATE INDEX ... USING hnsw ..."
    }
  ],
  "took_ms": 38,
  "request_id": "req_7f3a9c"
}
```

## 错误

| HTTP | code | 场景 |
| --- | --- | --- |
| 400 | 10001 | `q` 为空或超长 |
| 429 | 10002 | 超出限流 |
| 500 | 50001 | 向量化失败 |
| 503 | 30001 | 索引未就绪 |

## 版本策略

路径不带版本号，通过请求头 `X-API-Version: 2026-12-01` 灰度。破坏性变更提前两周公告，老版本保留 90 天。

## 性能目标

单次 P95 < 200ms（不含上游模型），`rerank=true` 时放宽到 300ms。

## 调用约定

前端只需要传 `q` 和 `top_k`，其余字段留空即可。服务端会对 `q` 做去空白和长度校验，中文按字符数计，不做分词截断。响应里的 `score` 已经归一化到 0~1，可以直接当作相关度百分比展示，不需要再换算距离。若调用方需要原始距离，可在请求头加 `X-Debug: 1`，仅测试环境生效。

## 兼容性

字段只增不改。新增字段一律可选并带默认值，老客户端不传也能正常工作；确需废弃某个字段时，先在文档里标记 deprecated，观察一个月的调用量之后再删除。
