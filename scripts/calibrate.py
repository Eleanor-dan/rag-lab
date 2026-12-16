from __future__ import annotations

import json
from pathlib import Path
from rag_lab.config import Settings
from rag_lab.ask import VectorRetriever

NO_ANSWER = [
    "公司年假怎么申请",
    "差旅报销需要哪些材料",
    "食堂几点开饭",
    "实习生的转正流程",
    "年终奖什么时候发",
    "公积金比例是多少",
    "内部推荐有奖金吗",
    "电脑坏了找谁换",
    "会议室怎么预订",
    "什么时候发工资",
]

def top1(query: str, retriever) -> float:
    hits = retriever.retrieve(query, top_k = 1)
    return hits[0].score if hits else 0.0

def main() -> int:
    settings = Settings()
    retriever = VectorRetriever(settings)
    have: list[float] = []

    rows = [json.loads(line) for line in Path("evals/queries.jsonl").read_text(encoding="utf-8").splitlines()]
    # have = top1(row["query"], retriever) for row in rows
    for row in rows:
        have.append(top1(row["query"], retriever))
    lack = sorted(top1(answer, retriever) for answer in NO_ANSWER)

    print("A 有答案:", [f"{x:.3f}" for x in have])
    print("B 没答案:", [f"{x:.3f}" for x in lack])
    print(f"A min={have[0]:.3f}  B max={lack[-1]:.3f}")
    print("建议阈值取两者之间，并留 0.02 余量")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())