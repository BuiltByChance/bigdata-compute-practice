# 01　读日志文件和查某个人的历史，各需要什么索引

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-hadoop/README.md)

**验收目标**　能由字节范围计算要读的块，按行键与时间戳定位单元，说明故障后哪些结果需要重新验证。

**原理推演**　依据 Google 的 GFS 与 Bigtable 论文。Python 小模型已运行，未运行 Google 内部系统，未连接托管 Bigtable

<details>
<summary>本章文件 · 1 份</summary>

- [models.py](models.py)

</details>

## 任务一，读文件的一个区间

<a id="learn-d0701"></a>

**先读懂这一步**　[Google 文件系统](../../learn/gfs.md)

<details>
<summary>先修回顾与原始资料 · Google 文件系统</summary>

**Google 文件系统（GFS，Google File System）**　Google 的 GFS 论文描述了面向大文件的分布式存储。主节点管理元数据，文件切为大块，块服务器在多台机器保存副本来应对故障。

[Google Research](https://research.google/pubs/the-google-file-system/)　·　[独立练习](#try-d0701)

</details>

一天的访问日志很大，分析任务按区间顺序扫描。原始 GFS 设计面向大文件、顺序读和追加等负载。应用通过文件名和块序号向 master 查询块句柄与副本位置，客户端缓存元信息，再直接向对应 chunkserver 请求数据。master 负责名字空间与元数据管理，大块内容无需每次经过它。

原论文把固定块大小写作 64 MB，配套模型默认按 64 MiB 计算。手算时缩成 8 字节一块，读取从偏移 6 起的 7 字节。范围记作 `[6,13)`。用 `divmod(6,8)` 得到块 0、块内偏移 6。先读 2 字节，剩下 5 字节从块 1 偏移 0 开始。若只读 `[7,8)`，就不该多请求下一块。

| 出现的情况 | 下一步该决定什么 |
| --- | --- |
| 一个副本不可达 | 尝试其他有效副本，必要时刷新位置，系统可恢复副本数量 |
| 客户端拿到过时位置 | 检查块版本和元数据，避免把已失效副本当最新数据 |
| 追加提交后响应丢失 | 重试可能让同一记录出现多次，给业务记录稳定标识，在读取或汇总环节处理重复 |
| 所有人同时读很小的热门文件 | 大块减少元数据开销，也可能使热点集中在少量副本，需要单独评估缓存与负载分布 |

写操作还涉及租约及副本上的顺序协调。简化成一句「写三份」会漏掉谁决定顺序、某个副本失败后如何恢复等问题。下面的函数只计算读区间，不模拟网络、一致性协议或数据恢复。[GFS 原始论文入口](https://research.google/pubs/the-google-file-system/)

## 任务二，读某用户连续两天的统计值

<a id="learn-d0703"></a>

**先读懂这一步**　[Google Bigtable](../../learn/bigtable.md)

<details>
<summary>先修回顾与原始资料 · Google Bigtable</summary>

**Google Bigtable**　原始 Bigtable 论文把数据表示为稀疏、有序的多维映射。行键、列标识和时间戳共同定位单元版本，相邻行键有利于连续范围读取。

[Google Research](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/)　·　[docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/schema-design)　·　[独立练习](#try-d0703)

</details>

Bigtable 论文把数据组织成稀疏、有序、多版本的映射。定位一个值需要行键、列和时间戳。例如 `alice#20261201`、`m:views`、2000 对应数值 3。同一位置之前还写过 2，读取时间截点为 1500 时可以选择旧版本。m 是列族，views 是限定符。行里没写过的列无需填一整排空位。

先写查询句子「alice 从 12 月 1 日到 2 日按天看访问量」，再决定行键。把用户放前面、定长日期放后面，用户的记录会相邻。用左闭右开区间 `[alice#20261201,alice#20261203)` 就能扫描两天。若换成「同一天所有人」，这样的键会散开，可能需要另外的查询表。连续递增的前缀也可能把新写入集中到同一区间。[原始 Bigtable 论文](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/) · [托管产品的键设计](https://docs.cloud.google.com/bigtable/docs/schema-design)

## 用标准库验算

在本章目录执行 `python models.py`。先遮住实现，在纸上画两个块，再用三个坐标写出版本。检查首行是否为 `[(0, 6, 2), (1, 0, 5)]`。两个时间截点对应的访问量分别是 `[2]` 和 `[3, 1]`。

**[models.py](models.py)**

```python
from collections import defaultdict

def blocks(offset, length, chunk=64 * 1024 * 1024):
    if offset < 0 or length < 0 or chunk <= 0:
        raise ValueError("invalid range")
    while length:
        slot, pos = divmod(offset, chunk)
        n = min(length, chunk - pos)
        yield slot, pos, n
        offset += n
        length -= n

pieces = list(blocks(6, 7, chunk=8))
print("read", pieces)
assert pieces == [(0,6,2), (1,0,5)] and list(blocks(8,0,8)) == []
assert list(blocks(7,1,8)) == [(0,7,1)]

cells = defaultdict(dict)
def put(row, column, ts, value):
    cells[row, column][ts] = value

def snapshot(lo, hi, column, as_of):
    for (row, col), history in sorted(cells.items()):
        if lo <= row < hi and col == column:
            valid = [t for t in history if t <= as_of]
            if valid:
                ts = max(valid)
                yield row, ts, history[ts]

put("alice#20261201","m:views",1000,2)
put("alice#20261201","m:views",2000,3)
put("alice#20261201","m:bytes",2000,450)
put("alice#20261202","m:views",3000,1)
put("bob#20261201","m:views",4000,5)
for cutoff in [1500, 4000]:
    result = list(snapshot("alice#20261201","alice#20261203","m:views",cutoff))
    print("at", cutoff, result)
    assert [x[2] for x in result] == ([2] if cutoff == 1500 else [3,1])
```

代码用内存字典遍历，时间戳与行键中的日期分别表示版本与业务日期。这里的截点查询是一种教学选择，不能从它推断跨行全局快照。实际的列族保留策略还决定旧版本是否可读。第 03 章会在真实 HBase 中检查同一组键。

## 自测

读取 `[15,25)` 涉及几个 8 字节块？给 alice 增加 12 月 3 日一行会改变原扫描结果吗？

<details>
<summary>展开核对</summary>

块 1 读末尾 1 字节，块 2 读完整 8 字节，块 3 读开头 1 字节。12 月 3 日正好等于排他上界，不会进入结果。尝试删掉行键日期中的前导零，用 2 日和 10 日观察字符串排序为什么出错。

</details>

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0701"></a>

### Google 文件系统（GFS，Google File System）

仍用 8 字节教学块，画出读取半开区间 [7,18) 要向哪些块取多少字节。遇到副本失联应该保留哪些信息？

<details>
<summary>核对做法与结果</summary>

依次为 (0,7,1)、(1,0,8)、(2,0,2)，长度合计 11。区分从主控获取块元数据与向副本读数据。失败时保留范围和已核验的位置，重新确定有效副本。教学块大小不能当成论文中的实际配置。

[回看讲解](#learn-d0701)

</details>

<a id="try-d0703"></a>

### Google Bigtable

为 alice 的同一业务日写入两版访问数，再写次日访问数。怎样分别取历史修订和日期范围？

<details>
<summary>核对做法与结果</summary>

行键是用户加固定宽度日期，列为 m:views，时间戳选择同一单元的版本。较早的可见版本为 2，较晚为 3。扫描两个业务日可取 3、1，排他上界不能把下一天也算进来。

[回看讲解](#learn-d0703)

</details>

---

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-hadoop/README.md)
