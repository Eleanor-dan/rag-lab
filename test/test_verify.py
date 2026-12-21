from rag_lab.verify import strip_invalid, verify_citations
from rag_lab.ask import ask
from rag_lab.config import Settings
from test.fakes import FakeLLM, FakeRetriever, make_hit

def test_valid_citations_pass() -> None:
    check = verify_citations("结论 A [1]，结论 B [2][1]", 2)
    assert check.ok is True
    assert check.invalid == []

def test_out_of_range_is_invalid() -> None:
    check = verify_citations("结论 [9]", 2)
    assert check.ok is False
    assert check.invalid == [9]

def test_zero_citation_is_missing_but_not_invalid() -> None:
    check = verify_citations("没有引用的结论", 2)
    assert check.ok is True
    assert check.missing is True

def test_strip_invalid_keeps_valid_numbers() -> None:
    assert strip_invalid("A [1] B [9]", 2) == "A [1] B "

def _settings() -> Settings:
    return Settings(_env_file=None, api_key="test", corpus_root="docs/corpus")


def test_retry_then_valid() -> None:
    llm = FakeLLM(["错的 [9]", "对的 [1]"])
    result = ask("q", settings=_settings(), llm=llm, retriever=FakeRetriever([make_hit("内容")]))

    assert result.answer == "对的 [1]"
    assert len(llm.calls) == 2


def test_retry_twice_still_invalid_strips_numbers() -> None:
    llm = FakeLLM(["错的 [9]", "还是错 [8]"])
    result = ask("q", settings=_settings(), llm=llm, retriever=FakeRetriever([make_hit("内容")]))

    assert "[9]" not in result.answer
    assert "[8]" not in result.answer
    assert len(llm.calls) == 2          # 最多两次，不能无限重试