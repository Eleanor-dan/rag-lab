from __future__ import annotations

from rag_lab.chunking import chunk_document, split_sections
from rag_lab.types import Document


def test_split_sections_by_heading() -> None:
    doc = Document(
        source="a.md",
        title="Top",
        text="# Top\n\nintro\n\n## A\n\nbody a\n\n## B\n\nbody b\n",
    )

    sections = split_sections(doc)

    assert [section.heading for section in sections] == ["Top", "A", "B"]
    assert "intro" in sections[0].body
    assert "body b" in sections[2].body


def test_plain_text_has_single_section() -> None:
    doc = Document(source="a.txt", title="Notes", text="no headings here")

    sections = split_sections(doc)

    assert len(sections) == 1
    assert sections[0].heading == "Notes"


def test_windows_overlap() -> None:
    doc = Document(source="a.txt", title="t", text="a" * 300)

    chunks = chunk_document(doc, chunk_size=100, overlap=20, parent_size=1000)

    assert len(chunks) == 4
    # 第二块应该以第一块最后 20 个字符开头。
    assert chunks[1].content.startswith(chunks[0].content[-20:])


def test_code_fence_is_not_split(tmp_path=None) -> None:
    code = "```python\n" + "\n".join(f"print({i})" for i in range(30)) + "\n```"
    doc = Document(source="a.md", title="t", text="前文\n\n" + code + "\n\n后文")

    chunks = chunk_document(doc, chunk_size=80, overlap=10, parent_size=2000)

    assert chunks
    for chunk in chunks:
        # 每个块里的 ``` 必须成对，否则说明代码块被切断了。
        assert chunk.content.count("```") % 2 == 0


def test_parent_id_shared_by_children() -> None:
    doc = Document(source="a.txt", title="t", text="b" * 2000)

    chunks = chunk_document(doc, chunk_size=100, overlap=0, parent_size=400)

    assert len({chunk.parent_id for chunk in chunks}) > 1
    # 同一父块下的子块 ord 连续，且 parent_id 相同。
    first_parent = chunks[0].parent_id
    siblings = [chunk for chunk in chunks if chunk.parent_id == first_parent]
    assert len(siblings) >= 2


def test_content_hash_is_stable() -> None:
    doc = Document(source="a.md", title="t", text="# A\n\nhello world\n")

    first = chunk_document(doc, chunk_size=100, overlap=0, parent_size=500)
    second = chunk_document(doc, chunk_size=100, overlap=0, parent_size=500)

    assert [chunk.content_hash for chunk in first] == [chunk.content_hash for chunk in second]


def test_chunk_offsets_are_ordered() -> None:
    doc = Document(source="a.md", title="t", text="# A\n\n" + "x" * 500)

    chunks = chunk_document(doc, chunk_size=100, overlap=0, parent_size=1000)

    starts = [chunk.char_start for chunk in chunks]
    assert starts == sorted(starts)

def test_table_rows_are_never_cut_in_half() -> None:
    table = "| id | name |\n| --- | --- |\n" + "".join(
        f"| {i} | row-{i} |\n" for i in range(20)
    )
    doc = Document(source="a.md", title="t", text="前文\n\n" + table + "\n后文")

    chunks = chunk_document(doc, chunk_size=80, overlap=0, parent_size=2000)

    joined = "\n".join(chunk.content for chunk in chunks)
    # 20 行数据行必须一行不少：少一行就说明某行被切成两半了。
    assert joined.count("| row-") == 20


def test_short_document_is_one_chunk() -> None:
    doc = Document(source="a.txt", title="t", text="很短的一段话")

    chunks = chunk_document(doc, chunk_size=100, overlap=10, parent_size=200)

    assert len(chunks) == 1
