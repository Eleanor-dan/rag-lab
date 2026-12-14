# asyncio 踩坑笔记

## 坑一：在协程里调用同步阻塞函数

```python
async def handler():
    resp = requests.get(url)   # 阻塞整个事件循环
```

`requests` 是同步库，一调用就卡住所有协程。改用 `httpx.AsyncClient`，或者至少丢进 `run_in_executor`：

```python
loop = asyncio.get_running_loop()
resp = await loop.run_in_executor(None, requests.get, url)
```

## 坑二：create_task 之后没人 await

```python
asyncio.create_task(send_email())   # 异常被吞掉，任务可能被 GC
```

任务对象要保存引用，否则可能提前被回收；异常也不会自动抛出。规范做法：

```python
task = asyncio.create_task(send_email())
task.add_done_callback(lambda t: t.exception())
```

## 坑三：gather 遇到异常

`asyncio.gather(*tasks)` 默认一个失败就整体抛错，其他任务还在跑。要等全部完成用 `return_exceptions=True`，然后自己筛异常。

```python
results = await asyncio.gather(*tasks, return_exceptions=True)
errors = [r for r in results if isinstance(r, Exception)]
```

## 坑四：超时不会杀线程

`asyncio.wait_for` 只能取消**可取消**的协程。如果里面是 `run_in_executor` 的同步调用，超时后线程照跑，只是没人等结果。

## 坑五：全局锁 + 数据库连接

在协程里用 `threading.Lock` 保护连接池是错的，协程不会阻塞在锁上，会直接死锁。用 `asyncio.Lock`。

## 小结

| 场景 | 正确做法 |
| --- | --- |
| HTTP 请求 | `httpx.AsyncClient` |
| 文件 IO | `aiofiles` 或 executor |
| 并发限流 | `asyncio.Semaphore` |
| 超时 | `asyncio.timeout()`（3.11+） |
| 任务异常 | `add_done_callback` 或 `gather(..., return_exceptions=True)` |
