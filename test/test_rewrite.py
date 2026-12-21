from rag_lab.rewrite import rewrite
from test.fakes import FakeLLM


def test_rewrite_parses_queries() -> None:
    llm = FakeLLM(['{"queries": ["pgvector 维度 报错", "embedding 重建表"]}'])
    assert rewrite("它报错了", llm=llm) == ["pgvector 维度 报错", "embedding 重建表"]


def test_rewrite_falls_back_on_invalid_json() -> None:
    llm = FakeLLM(["抱歉，我无法完成"])
    assert rewrite("它报错了", llm=llm) == ["它报错了"]


def test_rewrite_rejects_too_many() -> None:
    llm = FakeLLM(['{"queries": ["a","b","c","d"]}'])
    assert rewrite("q", llm=llm) == ["q"]


def test_rewrite_cache_hits_once() -> None:
    llm = FakeLLM(['{"queries": ["x"]}'])
    cache: dict[str, list[str]] = {}
    rewrite("同一 个问题", llm=llm, cache=cache)
    rewrite("同一   个问题", llm=llm, cache=cache)

    assert len(llm.calls) == 1


