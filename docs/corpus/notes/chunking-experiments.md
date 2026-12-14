# 切分策略实验笔记

## 起因

线上反馈“答非所问”，抽查发现很多 chunk 是从句子中间开始的，比如一条 chunk 以“但是需要先在配置文件里”开头，前半句丢了。

## 试过的三种方案

1. **固定长度**：`text[i:i+400]`，最简单，但会把句子、表格、代码块从中间切断。
2. **按段落切**：用 `\n\n` 分割，语义完整，但长短极不均匀，有的段 30 字、有的段 2000 字。
3. **窗口 + 回溯**：先按 400 字取窗口，再找最近的标点/换行回退，最后额外处理代码块和表格边界。

最终选了第三种。

## 关键代码

```python
def _avoid_table(text: str, end: int) -> int:
    line_start = text.rfind("\n", 0, end) + 1
    if not text[line_start:end].lstrip().startswith("|"):
        return end

    pos = end
    while True:
        nl = text.find("\n", pos)
        if nl == -1:
            return len(text)
        nxt = text.find("\n", nl + 1)
        line = text[nl + 1: nxt if nxt != -1 else len(text)]
        if line.lstrip().startswith("|"):
            pos = nl + 1
            continue
        return nl
```

逻辑是：如果切点落在表格行里，就一路往后找，直到遇到第一行非表格内容，保证整张表不被打断。

## 效果

| 指标 | 固定长度 | 窗口+回溯 |
| --- | --- | --- |
| 句子完整率 | 0.61 | 0.93 |
| 表格完整率 | 0.35 | 1.00 |
| 平均 chunk 长度 | 400 | 412 |

## 遗留问题

- overlap 在表格边界处会重复整张表，长表格可能占满一个 chunk。
- 列表项 `- x` 的连续性没处理，未来考虑像表格一样整块保留。
- 超长代码块（>1500 字）现在会独占一个 chunk，超过模型上限需要单独截断。
