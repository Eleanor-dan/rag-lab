# OpenAI Embeddings 接口说明

## 基本用法

`POST /v1/embeddings`，把一段文本映射成固定维度的浮点向量。输入可以是字符串，也可以是字符串数组（批量）。

```python
from openai import OpenAI

client = OpenAI()
resp = client.embeddings.create(
    model="text-embedding-3-small",
    input=["第一段文本", "第二段文本"],
    dimensions=1024,
)
vectors = [item.embedding for item in resp.data]
```

## 模型对比

| 模型 | 默认维度 | 可否降维 | 价格（相对） | 适用 |
| --- | --- | --- | --- | --- |
| `text-embedding-3-small` | 1536 | 支持 `dimensions` | 低 | 大多数检索场景 |
| `text-embedding-3-large` | 3072 | 支持 | 约 6 倍 | 召回要求高、预算充足 |
| `text-embedding-ada-002` | 1536 | 不支持 | 低 | 兼容旧系统，不建议新用 |

## 关键约束

1. 单次请求 input 总 token 有上限，批量时要做分片，通常按 32~128 条一批。
2. 返回顺序与输入顺序一致，但为空串的元素会被拒或返回零向量，入库前自己过滤。
3. **维度一旦写进表结构就不好改**：`vector(1024)` 换成 `vector(1536)` 需要重建列并全量重灌。
4. 归一化：`text-embedding-3-*` 输出已归一化，用余弦距离即可；自己算内积时要留意。

## 计费与限流

按输入 token 计费，批量调用比分次调用省不了 token，但能省 HTTP 往返和 429 概率。遇到 `429 rate_limit_exceeded` 用指数退避，别硬重试。
