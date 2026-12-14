# SSE 流式会话接口设计（v2）

## 背景

前端对话页需要“打字机”效果。第一版用轮询，每 300ms 查一次 `GET /messages/{id}`，20 并发下把网关 CPU 打到 40%，首字延迟平均 1.8s。改成 SSE 后首字延迟降到 400ms 以内，网关负载下降约六成。

## 目标与非目标

- 目标：单连接单向推送；断线 3s 内自动重连；服务端可主动结束会话。
- 非目标：双向通信（不引入 WebSocket）、消息可靠投递（不做 at-least-once）。

## 协议约定

每条事件固定三段 `event`、`id`、`data`，以空行结束。`id` 用自增序号，配合 `Last-Event-ID` 做续传。

```text
event: delta
id: 42
data: {"text":"你"}

event: done
data: [DONE]
```

## 关键实现点

1. 响应头必须带 `Content-Type: text/event-stream`、`Cache-Control: no-cache`、`X-Accel-Buffering: no`。
2. 每 15s 发一次注释行 `: ping`，防止中间层按 idle timeout 断链。
3. 业务错误不能改 HTTP 状态码（响应头已发出），改用 `event: error` 携带 `code` 与 `message`。

## 风险

- 浏览器 `EventSource` 不支持自定义 Header，鉴权只能走 Cookie 或 query token。
- Nginx / ALB 默认缓冲响应，必须显式关闭，否则表现成“攒一波再吐”，看着不像流式。
