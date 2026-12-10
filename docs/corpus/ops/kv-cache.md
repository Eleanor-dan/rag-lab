# KV Cache

推理时缓存历史 token 的 Key/Value，避免每生成一个 token 都重算注意力。

## 显存估算

近似公式：

```text
2 * layers * heads * head_dim * seq_len * dtype_bytes
```

## 为什么 decode 阶段是 memory-bound

每生成一个 token 都要把整个 KV Cache 读一遍，计算量很小，带宽是瓶颈。
