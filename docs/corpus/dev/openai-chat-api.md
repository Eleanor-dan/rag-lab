# OpenAI Chat Completions 接口速查

## 用途

给定一组 messages，返回模型的下一条消息。RAG 场景里通常把检索到的片段拼进 `system` 或最后一条 `user` 消息，再让模型基于上下文作答。

## 请求参数

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `model` | string | 例如 `gpt-4o-mini`，决定能力与价格 |
| `messages` | array | `role` 取 `system` / `user` / `assistant` |
| `temperature` | number | 0~2，越低越确定，抽取类任务建议 0 |
| `max_tokens` | int | 限制回复长度，注意别和上下文窗口搞混 |
| `stream` | bool | 为 true 时返回 SSE 增量 |
| `tools` | array | 函数调用的 schema 列表 |

## 最小示例

```python
from openai import OpenAI

client = OpenAI(api_key="sk-xxx", base_url="https://api.openai.com/v1")
resp = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "只根据给定资料回答，不知道就说不知道。"},
        {"role": "user", "content": "资料：退款需在 7 天内申请。\n问题：多久内能退款？"},
    ],
    temperature=0,
)
print(resp.choices[0].message.content)
```

## 常见坑

- `finish_reason` 为 `length` 说明被 `max_tokens` 截断，不是模型“不想说了”。
- 传 `stream=True` 时要自己拼接 delta，最后一个 chunk 的 `choices` 可能为空。
- 上下文超限报 400，错误码 `context_length_exceeded`，需要自己做裁剪或摘要。
- 计费按输入 token 算，把整篇文档塞进去之前先算预算。
