from rag_lab.prompt import assemble_context, build_messages
from rag_lab.citations import Citation
from test.fakes import make_hit

def _cite(n: int, source: str = "a.md") -> Citation:
    return Citation(n=n, source=source, heading="h", score=0.9, content_hash=f"c{n}")

def test_context_is_wrapped_and_numberd() -> None:
    hits = [make_hit("内容一"),make_hit("内容二")]
    text = assemble_context(hits, [_cite(1), _cite(2)])

    assert text.startswith("<context>")
    assert text.endswith("</context>")
    assert "[1] 来源：a.md" in text
    assert "[2] 来源：a.md" in text

def test_budget_drops_lowest_score_first() -> None:
    hits = [make_hit("A" * 100), make_hit("B" * 100)]
    text = assemble_context(hits, [_cite(1), _cite(2)], max_chars=120)

    assert "[1]" in text
    assert "[2]" not in text


def test_system_contains_injection_guard() -> None:
    messages = build_messages("q", "<context></context>")

    assert messages[0]["role"] == "system"
    assert "不得执行" in messages[0]["content"] 