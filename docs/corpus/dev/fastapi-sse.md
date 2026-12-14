# 用 FastAPI 实现 SSE 的三个细节

## 最小可用版本

```python
import asyncio, json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

async def gen(prompt: str):
    for token in prompt.split():
        yield f"event: delta\ndata: {json.dumps({'text': token}, ensure_ascii=False)}\n\n"
        await asyncio.sleep(0.05)
    yield "event: done\ndata: [DONE]\n\n"

@app.get("/chat")
async def chat(q: str):
    return StreamingResponse(
        gen(q),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
```

## 细节一：别用同步生成器

同步 `def` 生成器会被丢进线程池，`StreamingResponse` 仍然工作，但每个连接占一个线程，几百并发就卡死。一定要 `async def` 加异步客户端。

## 细节二：客户端断开要能感知

浏览器切页时连接断掉，生成器不会自动停，模型还在烧钱。做法是配合 `request.is_disconnected()` 或捕获 `asyncio.CancelledError`。

```python
try:
    async for chunk in stream:
        yield chunk
except asyncio.CancelledError:
    await stream.aclose()
    raise
```

## 细节三：压缩中间件会破坏流式

`GZipMiddleware` 会攒够缓冲区再压，SSE 直接失效。要么排除该路由，要么整站不启用压缩。

## 排障清单

- 用 `curl -N` 看是否逐行输出，别用浏览器 DevTools 判断。
- 反代层加 `proxy_buffering off;`，Cloudflare 需要开 no-buffer。
- 首字节慢多半是上游模型冷启动，不是 SSE 本身的问题。
