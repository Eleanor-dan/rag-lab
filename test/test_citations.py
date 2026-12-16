from pathlib import Path
from rag_lab.citations import build_citations, line_of
from test.fakes import make_hit

def test_line_of_first_line() -> None:
    assert line_of("abc\ndef", 0) == 1

def test_line_of_middle() -> None:
    assert line_of("abc\ndef", 4) == 2

def test_line_of_out_of_range_clamps() -> None:
    assert line_of("abc\ndef", 999) == 2

def test_build_citations_resolve_lines(tmp_path: Path) -> None:
    (tmp_path / "ops").mkdir()
    (tmp_path / "ops" / "pgvector.md").write_text("第一行\n第二行\n第三行", encoding="utf-8")

    hits = [make_hit("第二行", source="ops/pgvector.md", char_start=4)]
    cites = build_citations(hits, tmp_path)

    assert cites[0].n == 1
    assert cites[0].line_start == 2
    assert cites[0].label() == "ops/pgvector.md:2"