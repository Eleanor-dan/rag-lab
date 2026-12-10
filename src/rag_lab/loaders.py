from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from .types import Document

SUFFIXES = {".md", "markdown", ".txt", ".html", ".htm"}

_H1 = re.compile(r"^#\s+(.+)$", re.MULTILINE)

class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._skip = 0
        self._in_title = False
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style"}:
            self._skip += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str):
        if self._skip:
            return
        if self._in_title:
            self.title += data.strip()
        else:
            self.parts.append(data)

    @property
    def text(self) -> str:
        lines = [line.strip() for line in "".join(self.parts).splitlines()]
        return "\n".join(line for line in lines if line)

def load_file(path: Path, root: Path) -> Document:
    source = str(path.relative_to(root))
    suffix = path.suffix.lower()

    if suffix in {".html", ".htm"}:
        parser = _HTMLText()
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        title = parser.title or path.stem
        text = parser.text
    else:
        text = path.read_text(encoding="utf-8", errors="replace")
        match = _H1.search(text)
        title = match.group(1).strip() if match else path.stem

    return Document(source=source, title = title, text=text)

def load_path(root: Path| str) -> list[Document]:
    base = Path(root).resolve()
    docs: list[Document] = []

    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUFFIXES:
            continue
        if any(part.startswith(".") for part in path.relative_to(base).parts):
            continue

        docs.append(load_file(path, base))
    return docs

