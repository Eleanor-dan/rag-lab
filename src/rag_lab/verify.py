from __future__ import annotations

import re
from dataclasses import dataclass, field

_CITE = re.compile(r"\[(\d+)\]")

@dataclass
class CiteCheck:
    ok: bool
    invalid: list[int] = field(default_factory=list)
    missing: bool = False

def verify_citations(answer: str, n_citations: int) -> CiteCheck:
    nums = [int(m.group(1)) for m in _CITE.finditer(answer)]
    invalid = [n for n in nums if n < 1 or n > n_citations]
    missing = bool(answer.strip()) and not nums

    return CiteCheck(ok=not invalid, missing=missing, invalid=invalid)

def strip_invalid(answer: str, n_citations: int) -> str:
    def repl(match: re.Match[str]) -> str:
        n = int(match.group(1))
        return match.group(0) if 1<= n <= n_citations else ""
    
    return _CITE.sub(repl, answer)
