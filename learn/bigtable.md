# Google Bigtable，想查的是哪一天，还是那一天的哪次修正

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-models/README.md)　·　[独立练习](../practice/01-models/README.md#try-d0703)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)

**需要时回看**　[Google 文件系统](gfs.md)

Alice 在 12 月 1 日的访问次数最初记为 2，后来发现少记一次，修正成 3。12 月 2 日她访问 1 次。现在回答两个不同的问题。「Alice 这两天各访问多少次」「12 月 1 日那一行在更正前显示多少」。如果只保存当前值，第二个问题就无从回答。

## 用三个坐标找到一个单元格

Bigtable 原论文用一个有序、稀疏、支持多版本的映射来描述数据。可以先当成从三项输入到一个值的查询。行键确定哪行，列名确定要看的指标，时间戳确定这一格的哪一版。

| 行键 row key | 列 | 版本时间戳 | 值 |
| --- | --- | ---: | ---: |
| alice#20261201 | m:views | 1000 | 2 |
| alice#20261201 | m:views | 2000 | 3 |
| alice#20261201 | m:bytes | 2000 | 450 |
| alice#20261202 | m:views | 3000 | 1 |
| bob#20261201 | m:views | 4000 | 5 |

井号和八位日期是我们设计的行键格式。列名里 m 是列族，给一组相关列起的共同名字，views 和 bytes 是列限定符，区分要取哪个指标。没有写入 bytes 的行不需要补一整排空字段，这就叫稀疏。1000、2000 是为了看清版本先后取的演示数字，和业务日历里的 12 月 1 日是两个维度。

## 用 Python 选出某时刻仍然有效的值

在空目录保存 `history.py`，运行 `python history.py`。

```python
cells = {
    ("alice#20261201", "m:views"): {1000: 2, 2000: 3},
    ("alice#20261201", "m:bytes"): {2000: 450},
    ("alice#20261202", "m:views"): {3000: 1},
    ("bob#20261201", "m:views"): {4000: 5}
}

def look(cutoff):
    for (row, column), versions in sorted(cells.items()):
        if "alice#20261201" <= row < "alice#20261203" and column == "m:views":
            valid = [t for t in versions if t <= cutoff]
            if valid:
                latest = max(valid)
                print(row, latest, versions[latest])

look(1500)
print("---")
look(4000)
```

外层字典用「行、列」组成的元组作键，里面的字典再把时间戳对应到数值。`cells.items()` 给出一项项键值对。循环左边的 `(row, column), versions` 先拆出键和版本字典，再把键拆成两个名字。`sorted` 为演示把行列排好序。

两个比较连起来表示左边界包括、右边界不包括。日期固定为八位，文字顺序才和日期先后对得上。只选 alice 的头两天和 views 列。`valid` 收集小于或等于截止时间的版本。空列表在 if 中为假，存在候选时再取其中最大的时间戳。

- 截到 1500，只能看到第一天的版本 1000，值为 2。第二天还没有符合条件的版本。
- 截到 4000，第一天两个版本都可用，选 2000 的值 3。第二天选 3000 的值 1。Bob 和 bytes 不能混入。

## 为什么要先想查询再写键

按行键相邻的记录便于做连续范围读取。原始设计会把连续的一段行划成管理和分配的单位，称为 tablet。用户放前面，方便扫描这个用户多天的数据。要改查某一天的全部用户，这种键就会把目标分散在不同用户下。可以考虑另一张按日期组织的查询表，还要评估持续递增前缀带来的写入热点。

配套模型只在程序里对保留的历史选版本。真实系统会按保留规则清理旧版本，版本读取也不能自动提供跨所有行的事务快照。Google Cloud Bigtable 是实际托管产品，使用时应核对产品的数据类型、时间戳单位、过滤规则和垃圾回收策略。这里没有连接账户或创建云资源。

<details>
<summary>改变输入　把第一天时间戳 1500 的数值 9 插进版本字典。分别查 1200、1500、4000。</summary>

第一天依次看到 2、9、3。时间戳 1500 的值虽然是最后手动补进去的，按版本时间选择时仍在 1000 和 2000 之间。第二天依旧只在第三次查询出现。若要保证长期审计，不能仅仅假定旧版本一定保留。

</details>

[Bigtable 原始论文](https://storage.googleapis.com/gweb-research2023-media/pubtools/4443.pdf)　·　[云产品的表与行键设计](https://docs.cloud.google.com/bigtable/docs/schema-design)

## 换个情况，自己判断

一天访问数先保存 2，修正为 3，第二天最新值是 1。按 Bigtable 模型计算两天最新总数，应得到几次？

- **A**　6
- **B**　1
- **C**　4

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 按业务日期区分两行，每行只取访问数最新的一版。第一天用 3，第二天用 1。

**如果你选了 A**　把更正前的 2 和更正后的 3 都加了进去。两个版本描述的是同一天的同一个指标。

**如果你选了 B**　这只选了所有时间中最晚的一笔。要先分行，再选择各自的最新版本。

</details>

---

**继续动手**　[读日志文件和查某个人的历史，各需要什么索引](../practice/01-models/README.md)　·　[独立完成一道变式](../practice/01-models/README.md#try-d0703)

**原始资料**　[Google Research](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/)　·　[docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/schema-design)

[← Google 文件系统](gfs.md)　·　[专题目录](README.md)　·　[MapReduce →](mapreduce.md)
