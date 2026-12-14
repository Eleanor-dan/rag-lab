# rag-lab 项目说明

## 项目定位

一个最小可用的 RAG 数据管道：把本地文档解析、切分、向量化，存进 PostgreSQL + pgvector，再提供检索接口。目标不是做框架，而是把每一步都写得能看懂、能改。

## 目录结构

```text
rag-lab/
├── src/rag_lab/
│   ├── config.py      # Settings，读 .env
│   ├── loaders.py     # md / txt / html 解析
│   ├── chunking.py    # 分节 + 窗口切分
│   ├── embed.py       # OpenAI 兼容 embedding 客户端
│   ├── store.py       # InMemoryStore / PgVectorStore
│   ├── ingest.py      # 入库 CLI
│   └── search.py      # 检索 CLI
├── sql/init.sql
├── test/
├── docs/corpus/       # 语料
├── docker-compose.yml
└── pyproject.toml
```

## 快速开始

```bash
uv sync
docker compose up -d
uv run rag-ingest docs/corpus
uv run rag-search "pgvector 建索引" --top-k 5
```

## 设计取舍

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| 存储 | pgvector | 复用已有 PG，少一个组件 |
| 切分 | 窗口 + 回溯 | 简单、可测、不引入 NLP 依赖 |
| embedding | OpenAI 兼容接口 | 可换自建服务，改 base_url 即可 |
| 测试 | 纯单元测试 | 不依赖数据库，CI 快 |

## 已知限制

- 只支持三种格式，PDF 没做。
- 检索是纯向量，没有关键词召回。
- 没有权限模型，内网使用。
