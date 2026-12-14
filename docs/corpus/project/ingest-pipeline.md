# 入库流水线设计文档

## 流程图

```text
loaders.load_path(root)
        │  List[Document]
        ▼
chunk_document(doc, chunk_size, overlap, parent_size)
        │  List[Chunk]，带 content_hash / char_start / char_end
        ▼
[ 批量取 embed ] ──► OpenAIEmbedder.embed_batch()
        │  List[List[float]]
        ▼
store.upsert(chunks, vectors)
        │  ON CONFLICT(content_hash) DO NOTHING
        ▼
statistics（documents / chunks / skipped / failed / seconds）
```

## 各阶段职责

| 阶段 | 输入 | 输出 | 失败处理 |
| --- | --- | --- | --- |
| 解析 | 文件路径 | 纯文本 + 标题 | 单文件失败记入 failed，继续 |
| 切分 | Document | Chunk 列表 | 空文本直接跳过 |
| 向量化 | 文本批次 | 向量批次 | 重试 3 次，仍失败则整批丢弃 |
| 入库 | chunk + 向量 | 新增行数 | 冲突忽略，保证幂等 |

## 幂等设计

`content_hash` 由 `source + ord + content` 哈希得到，建唯一索引。重跑同一份语料不会产生重复行，这也是“增量入库”的基础——先查一遍已有 hash，只对新内容调 embedding，省掉大头花费。

## 批处理参数

- `embed_batch=32`：太小请求多，太大容易触发 429。
- `chunk_size=400`、`overlap=60`：约 15% 重叠，兼顾召回和存储。
- 并发度不超过 4，超过后上游开始限流。

## 失败可见性

`IngestStats.failed` 记录批次号和错误类型，`--report` 输出 Markdown 报告。当前实现有个问题：失败批次不会重试同一条，只是记下来，需要人工重跑整个任务。

## 后续

- 按 `content_hash` 预过滤，跳过已入库内容。
- 失败批次单独落盘，支持只补失败。
- 支持 `--dry-run`，只统计不调模型。
