# pgvector 部署记录（本地 + 测试环境）

## 镜像选择

用官方 `pgvector/pgvector:pg16`，比自己编译省事，扩展随镜像预装。

```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: rag
      POSTGRES_PASSWORD: rag
      POSTGRES_DB: rag
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U rag -d rag"]
      interval: 5s
      retries: 10
volumes:
  pgdata:
```

## 建库与扩展

```sql
CREATE EXTENSION IF NOT EXISTS vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
```

注意扩展是**按库生效**的，换一个 database 要再执行一次 `CREATE EXTENSION`。

## 版本对照

| 组件 | 版本 | 备注 |
| --- | --- | --- |
| PostgreSQL | 16.4 | 镜像自带 |
| pgvector | 0.7.x | 支持 HNSW |
| psycopg | 3.2 | 用 binary 版省编译 |
| Python | 3.12 | 项目要求 >=3.12 |

## 踩过的坑

1. 端口写 5433 是为了避开本机已有的 5432，连接的 DSN 要同步改。
2. `vector` 扩展装不上时先看镜像是不是 `postgres:16` 而不是 `pgvector/pgvector`。
3. 数据卷删了重建会丢数据，测试环境可以，生产必须走备份流程。
4. healthcheck 不加的话，应用启动比库快，第一次连接必然失败。
