from __future__ import annotations
import json

REWRITE_PROMPT = """把用户问题改写成2-3条是和检索的短查询。
要求：
1.保留专有名词、错误码、配置项原名，不要翻译。
2.补全指代（“它”“这个报错”要还原成具体的对象。
3.只输出json, 格式：{"queries":["...","..."]}
4.不要解释，不要道歉。
"""

def _normalize(question: str) -> str:
    return " ".join(question.split()).lower()

def rewrite(
    question: str,
    *,
    history: str = "",
    llm = None,
    cache: dict[str, list[str]] | None = None,
) -> list[str]:
    key = _normalize(question)
    if cache is not None and key in cache:
        return cache[key]

    queries: list[str] = []

    try:
        user = question if not history else f"上一轮：{history[:200]}\n本轮:{question}"
        raw = llm.complete(
            [
                {"role": "system", "content": REWRITE_PROMPT},
                {"role": "user", "content": user},
            ]
        )
        data = json.loads(raw)
        queries = [str(q).strip() for q in data.get("queries", []) if str(q).strip()]
    except Exception:
        queries = []

    if not queries or len(queries) > 3 or any(len(q) > 200 for q in queries):
        queries = [question]

    if cache is not None:
        cache[key] = queries

    return queries

def retrieve_multi(retriever, queries: list[str], *, per_query_k: int = 10, top_k: int = 5):
    from .hybrid import rrf_fuse
    rankings: list[list[str]] = []
    pool = {}

    for query in queries:
        hits = retriever.retrieve(query, top_k = per_query_k)
        rankings.append(hit.chunk.content_hash for hit in hits)
        for hit in hits:
            pool.setdefault(hit.chunk.content_hash, hit)

    if not rankings:
        return []
    if len(rankings) == 1:
        return [pool[i] for i in rankings[0][:top_k]]

    return [pool[doc] for doc, _ in  rrf_fuse(rankings)[:top_k]]

