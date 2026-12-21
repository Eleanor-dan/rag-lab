from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from collections.abc import Iterator

from .citations import Citation, build_citations
from .config import Settings
from .embed import OpenAIEmbedder
from .store import PgVectorStore
from .prompt import assemble_context, build_messages
from .types import SearchHit
from .verify import verify_citations, strip_invalid
from .hybrid import HybridRetriever, BM25Index
from .rerank import HttpReranker, HeuristicReranker

REFUSAL = "资料中没有相关内容。你可以换一种问法，或补充相关文档。"

@dataclass
class Answer:
    answer: str
    citations: list[Citation] = field(default_factory=list)
    refused: bool = False
    usage: dict[str, int] = field(default_factory=dict)
    timings: dict[str, int] = field(default_factory=dict)
    suggestions: list[str] = field(default_factory=list)
    cost_cny: float = 0.0
    citation_ok: bool = True
    citation_missing: bool = False

class OpenAICompleter:
    def __init__(self, settings:Settings):
        from openai import OpenAI
        self._client = OpenAI(
            api_key = settings.api_key,
            base_url = settings.base_url,
        )
        self.model = settings.ask_model
        self.temperature = settings.ask_temperature
        self.max_tokens = settings.max_tokens
        self.last_usage: dict[str, int] = {}

    def complete(self, messages: list[dict[str, str]], **_:object) -> str:
        response = self._client.chat.completions.create(
            model = self.model,
            messages = messages,
            temperature = self.temperature,
            max_tokens = self.max_tokens,
        )
        usage = getattr(response, "usage", None)
        self.last_usage = (
            {
                "prompt_tokens": getattr(usage, "prompt_tokens", 0),
                "completion_tokens": getattr(usage, "completion_tokens", 0),
            }
            if usage
            else {}
        )
        return response.choices[0].message.content or ""
    
    def stream(self, messages: list[dict[str, str]], **_:object) -> Iterator[str]:
        response = self._client.chat.completions.create(
            model = self.model,
            messages = messages,
            temperature = self.temperature,
            max_tokens = self.max_tokens,
            stream = True,
        )
        for res in response:
            if not res.choices:
                continue
            text = res.choices[0].delta.content
            if text:
                yield text

class VectorRetriever:
    def __init__(self, settings:Settings) -> None:
        self.embedder = OpenAIEmbedder(settings)
        self.store = PgVectorStore(settings.database_url, settings.embed_dim)

    def retrieve(self, query: str, top_k: int = 5) -> list[SearchHit]:
        vector = self.embedder.embed_batch([query])[0]
        return self.store.search(vector, top_k=top_k)

def should_refuse(hits, min_score: float) -> bool:
    return not hits or (hits[0].raw_score or hits[0].score) < min_score

def nearby_titles(hits, limit: int = 3) -> list[str]:
    seen: list[str] = []
    for hit in hits:
        title = hit.chunk.heading or hit.chunk.source
        if title not in seen:
            seen.append(title)
        if len(seen) >= limit:
            break
    return seen

def ask(
    question: str,
    *,
    settings: Settings | None = None,
    llm = None,
    retriever = None,
    top_k: int = 5,
) -> Answer:
    settings = settings or Settings()
    retriever = retriever or VectorRetriever(settings)
    llm = llm or OpenAICompleter(settings)

    started = time.perf_counter()
    if settings.rewrite_enabled and llm is not None:
        from .rewrite import rewrite, retrieve_multi
        queries = rewrite(question, llm=llm)
        hits = retrieve_multi(retriever, queries, top_k=top_k)
    else:
        hits = retriever.retrieve(question, top_k)
    retrieved = time.perf_counter()

    if not hits:
        return Answer(
            answer="资料中没有相关内容",
            refused=True,
            timings={"retrieve_ms": int((retrieved - started) * 1000),
                    "generate_ms": 0,
                    "total_ms": int((retrieved - started) * 1000)},
        )
    min_score = (
        settings.min_rank_score
        if getattr(retriever, "scoring", "") == "rerank"
        else settings.min_score
    )

    if should_refuse(hits, min_score):
        return Answer(
            answer=REFUSAL,
            refused=True,
            timings={"retrieve_ms": int((retrieved - started) * 1000),
                    "generate_ms": 0,
                    "total_ms": int((retrieved - started) * 1000)},
            suggestions=nearby_titles(hits)
        )

    citations = build_citations(hits, Path(settings.corpus_root))
    context = assemble_context(hits, citations,max_chars=settings.max_context_chars, per_chunk_chars=settings.per_chunk_chars)
    raw = llm.complete(build_messages(question, context))
    check = verify_citations(raw, len(citations))
    if not check.ok:
        fix = (
            f"你引用了不存在的标号：{check.invalid}。"
            f"你只能使用1..{len(citations)}。请重写答案"
        )
        retry = llm.complete(build_messages(question, context)
                             + [{"role":"assistant", "content": raw}, {"role": "user", "content": fix}]).strip()
        check = verify_citations(retry, len(citations))
        raw = retry if check.ok else strip_invalid(retry, len(citations))

    finished = time.perf_counter()

    usage = getattr(llm, "last_usage", {}) or {}
    return Answer(
        answer=raw.strip(),
        citations=citations,
        usage=usage,
        timings={
            "retrieve_ms": int((retrieved - started) * 1000),
            "generate_ms": int((finished - retrieved) * 1000),
            "total_ms": int((finished - started) * 1000),
        },
        citation_ok=check.ok,
        citation_missing=check.missing
    )

def stream_ask(
    question: str,
    *,
    settings: Settings | None = None,
    llm = None,
    retriever = None,
):
    settings = settings or Settings()
    retriever = retriever or VectorRetriever(settings)
    llm = llm or OpenAICompleter(settings)

    hits = retriever.retrieve(question, top_k = settings.top_k)
    if should_refuse(hits, settings.min_score):
        yield {"event": "citations", "data": []}
        yield {"event": "token", "data": {"text": REFUSAL}}
        yield {"event": "done", "data": {"refused": True}}
        return

    citations = build_citations(hits, Path(settings.corpus_root))
    yield {"event": "citations", "data": [asdict(c) for c in citations]}

    context = assemble_context(hits, citations, max_chars=settings.max_context_chars)
    for text in llm.stream(build_messages(question, context)):
        yield {"event": "token", "data": {"text": text}}

    yield {"event": "done", "data": {"refused": False}}

def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="rag-ask", description="带引用的回答")
    parser.add_argument("question")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--mode", choices=["vector", "bm25", "hybrid"], default="hybrid")
    parser.add_argument("--rerank", action="store_true", help="启用重排")
    args = parser.parse_args(argv)

    settings = Settings()
    if not settings.api_key:
        print("RAG_API_KEY is not set.")
        return 2

    reranker = None
    if args.rerank:
        if settings.rerank_provider == "http":
            reranker = HttpReranker(
                url= settings.rerank_url,
                api_key=settings.rerank_api_key,
                model=settings.rerank_model,
                timeout=settings.rerank_timeout,
            )
        else:
            reranker = HeuristicReranker()

    if args.mode == "vector":
        retriever = VectorRetriever(settings)
    else:
        chunks = PgVectorStore(settings.database_url, settings.embed_dim).all_chunks()
        retriever = HybridRetriever(
            embedder=OpenAIEmbedder(settings),
            store = PgVectorStore(settings.database_url, settings.embed_dim),
            bm25=BM25Index(chunks),
            mode=args.mode,
            reranker=reranker,
        )

    result = ask(args.question, retriever=retriever, settings=settings, top_k=args.top_k)
    print(result.answer)
    if result.citations:
        print("\n引用：")
        for cite in result.citations:
            print(f"[{cite.n}] {cite.label()} {cite.heading}")
    print(f"\ntimings: {result.timings}")
    print(result.usage)
    return 0

def run() -> int:
    return main()

if __name__ == "__main__":
    raise SystemExit(main())


