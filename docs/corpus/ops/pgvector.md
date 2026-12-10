# pgvector 使用要点

## 建表

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (embedding vector(1536) NOT NULL);
```

## 查询

余弦距离用 `<=>`，相似度是 `1 - distance`。

## 常见错误

- `type "vector" does not exist`：没执行 `CREATE EXTENSION`。
- `expected 1536 dimensions`：embedding 模型换了，但表还是旧维度。
