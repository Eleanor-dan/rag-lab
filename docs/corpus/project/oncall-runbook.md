# 值班手册（on-call runbook）

## 报警分级

| 级别 | 例子 | 响应时间 | 处理人 |
| --- | --- | --- | --- |
| P0 | 检索全挂、数据丢失 | 5 分钟 | 值班 + 负责人 |
| P1 | 错误率 > 5%、P95 翻倍 | 15 分钟 | 值班 |
| P2 | 入库延迟、单条 bad case | 次日 | 值班 |

## 第一步：确认影响面

```bash
curl -s -o /dev/null -w "%{http_code} %{time_total}\n" \
  -X POST localhost:8000/search \
  -H 'Content-Type: application/json' \
  -d '{"q":"测试","top_k":1}'
```

返回 200 但很慢 → 查数据库；返回 5xx → 查应用日志；连不上 → 查容器。

## 常见故障速查

### 检索全空

1. `SELECT COUNT(*) FROM chunks;` 有没有数据。
2. `SELECT atttypmod ...` 维度是否和配置一致。
3. embedding 模型是否换了但没重灌。

### 连接池耗尽

```sql
SELECT count(*), state FROM pg_stat_activity GROUP BY state;
```

看到大量 `idle in transaction`，说明有代码开了事务没提交，定位到具体应用后重启。

### 入库卡住

看最后一条心跳日志的批次号，若停在同一个 batch 超过 10 分钟，基本是上游超时。先 `kill`，再用 `--dry-run` 验证配置，最后重跑。

## 升级路径

P0 处理 15 分钟无进展 → 拉负责人进群；涉及数据损坏 → 先停写入，再评估是否从备份恢复。

## 交接

值班记录必须写：时间、现象、影响、处理、遗留。不要只写“已恢复”。
