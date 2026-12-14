# 前端 EventSource 使用笔记

## 基础写法

```javascript
const es = new EventSource("/chat?q=" + encodeURIComponent(text));

es.addEventListener("delta", (e) => {
  const { text } = JSON.parse(e.data);
  appendToBubble(text);
});

es.addEventListener("done", () => {
  es.close();
});

es.onerror = () => {
  // 浏览器会自动重连，默认 3s
  setStatus("reconnecting");
};
```

## 默认行为容易误解

| 现象 | 真实原因 |
| --- | --- |
| 断线后自己又连上了 | `EventSource` 内置重连，`retry:` 字段可改间隔 |
| 重连后收到重复内容 | 服务端没处理 `Last-Event-ID`，从头推了 |
| POST 请求发不出去 | 规范只支持 GET，要 POST 得用 fetch + ReadableStream |
| 想加 Authorization 头 | 不支持，只能靠 Cookie 或 URL 参数 |

## 用 fetch 替代的场合

需要自定义 Header、需要 POST、或者要精确控制重连策略时，改用 fetch 手写解析：

```javascript
const resp = await fetch("/chat", {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
  body: JSON.stringify({ q: text }),
});
const reader = resp.body.getReader();
const decoder = new TextDecoder();
let buf = "";
while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  buf += decoder.decode(value, { stream: true });
  const parts = buf.split("\n\n");
  buf = parts.pop();
  for (const p of parts) handleEvent(p);
}
```

## 注意

- 手动解析要自己处理跨 chunk 截断，`buf` 不能直接清空。
- 页面卸载时务必 `es.close()`，否则 Safari 会保留连接直到超时。
