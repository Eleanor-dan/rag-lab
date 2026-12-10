# SSE 流式输出

## 格式

每条事件以 `data: ` 开头，以空行结尾，结束时发 `data: [DONE]`。

## 反代缓冲

Nginx 默认会缓冲响应，导致“看起来不流”。需要加：

```text
X-Accel-Buffering: no
```

## 客户端

`curl` 要加 `-N` 关闭自己的缓冲。
