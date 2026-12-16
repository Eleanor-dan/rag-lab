from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .citations import Citation, build_citations
from .config import Settings
from .embed import OpenAIEmbedder
from .store import PgVectorStore
from .prompt import assemble_context, build_messages
from .types import SearchHit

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

class VectorRetriever:
    def __init__(self, settings:Settings) -> None:
        self.embedder = OpenAIEmbedder(settings)
        self.store = PgVectorStore(settings.database_url, settings.embed_dim)

    def retrieve(self, query: str, top_k: int = 5) -> list[SearchHit]:
        vector = self.embedder.embed_batch([query])[0]
        return self.store.search(vector, top_k=top_k)

def should_refuse(hits, min_score: float) -> bool:
    return not hits or hits[0].score < min_score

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

    if should_refuse(hits, settings.min_score):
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
    )

def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="rag-ask", description="带引用的回答")
    parser.add_argument("question")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args(argv)

    settings = Settings()
    if not settings.api_key:
        print("RAG_API_KEY is not set.")
        return 2

    result = ask(args.question, settings=settings, top_k=args.top_k)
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


