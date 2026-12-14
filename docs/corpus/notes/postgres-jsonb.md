# PostgreSQL JSONB 使用笔记

## 什么时候用 JSONB

适合结构不固定、查询不频繁的附加信息，比如 `metadata`。结构化字段还是老老实实建列，别全塞 JSONB——它没有类型约束，写错了要到查询时才发现。

## 基本操作

```sql
-- 建表
CREATE TABLE docs (
    id    bigserial PRIMARY KEY,
    meta  jsonb NOT NULL DEFAULT '{}'::jsonb
);

-- 插入
INSERT INTO docs (meta) VALUES ('{"lang":"zh","tags":["rag","db"]}');

-- 取值（->> 返回文本，-> 返回 jsonb）
SELECT meta->>'lang' FROM docs;
SELECT meta->'tags'->>0 FROM docs;

-- 包含判断
SELECT * FROM docs WHERE meta @> '{"lang":"zh"}';
```

## 索引

| 查询方式 | 需要的索引 |
| --- | --- |
| `meta @> '{...}'` | `GIN (meta jsonb_path_ops)` |
| `meta->>'lang' = 'zh'` | `BTREE ((meta->>'lang'))` |
| 范围查询某数字字段 | `BTREE (((meta->>'score')::int))` |

```sql
CREATE INDEX docs_meta_gin ON docs USING gin (meta jsonb_path_ops);
```

`jsonb_path_ops` 比默认的 `jsonb_ops` 小很多，但只支持 `@>`，不支持 `?`、`?|` 这类键存在判断。按实际查询选。

## 坑

1. `->` 和 `->>` 混淆是最常见的错误，后者才返回字符串。
2. JSONB 不保留键顺序，也不保留重复键（后者覆盖前者）。
3. 更新局部字段用 `jsonb_set`，直接整体重写会丢并发写。
4. `jsonb` 与 `json` 不同，`json` 保留原文、查询慢，基本不用。

## 更新示例

```sql
UPDATE docs
SET meta = jsonb_set(meta, '{lang}', '"en"')
WHERE id = 1;
```
