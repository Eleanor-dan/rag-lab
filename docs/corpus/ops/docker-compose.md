# Docker Compose 部署笔记

## 目录约定

```text
rag-lab/
├── docker-compose.yml
├── .env                 # 不进仓库
├── sql/init.sql         # 首次启动执行
└── src/rag_lab/
```

## 常用命令

| 目的 | 命令 |
| --- | --- |
| 后台启动 | `docker compose up -d` |
| 看日志 | `docker compose logs -f db` |
| 进容器 | `docker compose exec db psql -U rag -d rag` |
| 重建容器 | `docker compose up -d --force-recreate` |
| 停但保数据 | `docker compose stop` |
| 连数据一起删 | `docker compose down -v` |

## init.sql 的执行时机

`/docker-entrypoint-initdb.d` 下的脚本**只在数据目录为空时执行一次**。改了 `init.sql` 不生效，是因为卷里已经有数据，要么手动执行，要么 `down -v` 重来（数据会丢）。

```sql
-- sql/init.sql
CREATE EXTENSION IF NOT EXISTS vector;
```

## 环境变量注入

compose 里的 `environment` 优先级高于镜像默认值，但低于启动时 `docker compose run -e`。`.env` 文件只用于替换 compose 文件里的 `${VAR}` 占位，**不会自动进容器**，要进容器得在 `environment` 里显式声明。

## 常见故障

- 端口占用：`bind: address already in use`，改宿主机端口映射。
- 权限问题：挂载的宿主目录属主是 root，容器内用户写不进去。
- 健康检查一直 unhealthy：多半是初始化脚本报错，`logs` 里能看到具体 SQL 错误。
