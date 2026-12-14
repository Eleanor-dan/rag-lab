# PostgreSQL 备份与恢复流程

## 日常备份

```bash
# 逻辑备份，单库
pg_dump -h localhost -p 5433 -U rag -d rag \
  --format=custom --file=/backup/rag-$(date +%F).dump

# 只备份表结构
pg_dump -h localhost -p 5433 -U rag -d rag --schema-only > schema.sql
```

`--format=custom` 比纯 SQL 好在支持并行恢复和选择性恢复，体积也小。

## 恢复

```bash
pg_restore -h localhost -p 5433 -U rag -d rag_new \
  --clean --if-exists --jobs=4 /backup/rag-2026-12-01.dump
```

注意 `--clean` 会先删对象，生产环境执行前务必确认目标库名。

## 保留策略

| 类型 | 频率 | 保留 | 位置 |
| --- | --- | --- | --- |
| 全量 dump | 每日 | 14 天 | 本地 + 对象存储 |
| WAL 归档 | 持续 | 7 天 | 对象存储 |
| 月度归档 | 每月 1 日 | 12 个月 | 冷存储 |

## 恢复演练

每季度做一次，流程：

1. 起一个干净的实例，端口 5434。
2. `pg_restore` 最近一次全量。
3. 跑 `SELECT COUNT(*) FROM chunks` 与生产比对，差异超过 1% 算失败。
4. 用 `rag-search` 跑 10 条固定 query，人工看前 3 个结果是否合理。

## 注意

- 备份文件本身不加密，放对象存储要开服务端加密。
- 向量数据体积大，1 万篇文档约 2GB，压缩后约 700MB，别按纯文本估。
- 恢复后记得 `ANALYZE`，否则查询计划会很差。
