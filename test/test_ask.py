from pathlib import Path
from rag_lab.ask import ask
from rag_lab.config import Settings
from test.fakes import FakeLLM, FakeRetriever, make_hit

def _settings(tmp_path: Path) -> Settings:
    return Settings(_env_file=None, corpus_root=str(tmp_path), api_key="test")

def test_empty_hits_refuses_without_calling_llm() -> None:
    llm = FakeLLM("不该被调用")
    result = ask("x", settings=_settings(Path("/tmp")), llm=llm, retriever=FakeRetriever([]))

    assert result.refused == True
    assert llm.calls == []

def test_answer_has_citations_and_timings(tmp_path: Path) -> None:
    (tmp_path / "ops").mkdir()
    (tmp_path / "ops" / "pgvector.md").write_text("第一行\n第二行", encoding="utf-8")

    hits = [make_hit("第二行", char_start=4)]
    llm = FakeLLM(["先清表再重建 [1]"])
    result = ask("维度报错", settings=_settings(tmp_path), llm=llm, retriever=FakeRetriever(hits))

    assert result.citations[0].line_start == 2
    assert "[1]" in result.answer
    assert result.timings["total_ms"] >= 0