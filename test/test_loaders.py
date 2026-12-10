from __future__ import annotations

from pathlib import Path

from rag_lab.loaders import load_file, load_path


def test_load_markdown_uses_h1_as_title(tmp_path: Path) -> None:
    path = tmp_path / "a.md"
    path.write_text("# KV Cache\n\n正文", encoding="utf-8")

    doc = load_file(path, tmp_path)

    assert doc.source == "a.md"
    assert doc.title == "KV Cache"
    assert "正文" in doc.text


def test_load_plain_text_uses_stem(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("hello", encoding="utf-8")

    doc = load_file(path, tmp_path)

    assert doc.title == "notes"


def test_load_html_strips_tags_and_scripts(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        "<html><head><title>文档标题</title><script>bad()</script></head>"
        "<body><p>Hello</p><p>World</p></body></html>",
        encoding="utf-8",
    )

    doc = load_file(path, tmp_path)

    assert doc.title == "文档标题"
    assert "Hello" in doc.text
    assert "World" in doc.text
    assert "bad()" not in doc.text


def test_load_path_skips_hidden_and_unknown(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("# A", encoding="utf-8")
    (tmp_path / "b.pdf").write_text("ignored", encoding="utf-8")
    hidden = tmp_path / ".git"
    hidden.mkdir()
    (hidden / "c.md").write_text("# C", encoding="utf-8")

    docs = load_path(tmp_path)

    assert [doc.source for doc in docs] == ["a.md"]
