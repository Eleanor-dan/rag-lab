# Token 预算与上下文拼装

## 为什么要算

模型按输入 token 计费，且上下文窗口有限。一个 8k 窗口的模型，塞 10 个 800 字的中文片段就直接超了。拼 prompt 前必须先算账。

## 粗算公式

中文大约 1 个字 = 1~1.5 token，英文 1 个词 ≈ 1.3 token，代码更多。工程上先用 `len(text)` 做保守估计，真要精确再用 `tiktoken`。

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")

def count(text: str) -> int:
    return len(enc.encode(text))

def build_context(chunks, budget=3000):
    picked, used = [], 0
    for c in chunks:                 # 已按分数降序
        n = count(c.content)
        if used + n > budget:
            continue                 # 跳过，不要直接 break
        picked.append(c)
        used += n
    return picked, used
```

## 分配建议

| 部分 | 占比 | 说明 |
| --- | --- | --- |
| system 指令 | 10% | 固定模板，不要随用户输入膨胀 |
| 检索片段 | 60% | 核心，按分数贪心装入 |
| 对话历史 | 20% | 超过 3 轮做摘要 |
| 输出预留 | 10% | 通过 `max_tokens` 卡住 |

## 注意

- `continue` 而不是 `break`：大片段装不下不代表后面的都装不下，跳过更划算。
- 拼装时给每个片段加编号 `[1]`，方便要求模型在回答里引用。
- 片段之间用分隔线，别让模型把两篇文档的内容串成一段。
- 超预算时优先丢“历史对话”，其次丢“低分片段”，别动 system。
