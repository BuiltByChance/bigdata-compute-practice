# MapReduce 用七行访问日志亲手走过映射、归组与汇总

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-hadoop/README.md)　·　[独立练习](../practice/02-hadoop/README.md#try-d0702)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)

[先猜结果，再一步步核对](walk.md#walk-reduce)

**需要时回看**　[Google 文件系统](gfs.md)

把网站日志交给两个人，一人统计前半本，一人统计后半本。Alice 的记录分散在两人手里，要怎样保证最后只得到一行 Alice，又能算对次数和字节数？MapReduce 的核心是约定两次处理之间如何按键汇合数据。

## 先读最小输入

打开配套 02-hadoop 的 access.tsv。每行有三个字段，用制表符分开。用户名、HTTP 状态码、返回的字节数。我们约定只有状态码 200 计作成功，404 这一行不参加任何一项累计。

| 原始行 | 映射后发给哪一组 | 交出的次数、字节 |
| --- | --- | --- |
| alice 200 100 | alice | 1、100 |
| bob 200 300 | bob | 1、300 |
| alice 200 150 | alice | 1、150 |
| cara 200 90 | cara | 1、90 |
| bob 404 40 | 跳过 | 无 |
| alice 200 200 | alice | 1、200 |
| bob 200 200 | bob | 1、200 |

一条输入可以产生零条、一条或多条中间记录。这里成功的一条映射成 `(用户名, (1, 字节))`。用户名是键，后面那一对数是值。接下来每个人只需处理分给自己的用户名，前提是同名记录已经聚到一起。

## 先用一个 Python 文件看清三份中间结果

在 access.tsv 同一目录新建 `manual.py`，运行 `python manual.py`，无需先装 Hadoop。

```python
from pathlib import Path

mapped = []
for line in Path("access.tsv").read_text(encoding="utf-8").splitlines():
    user, status, size = line.split("\t")
    if status == "200":
        mapped.append((user, (1, int(size))))
print("map", mapped)

groups = {}
for user, value in mapped:
    if user not in groups:
        groups[user] = []
    groups[user].append(value)
print("group", groups)

for user in sorted(groups):
    visits = 0
    total = 0
    for count, size in groups[user]:
        visits += count
        total += size
    print(user, visits, total)
```

1. **Map**　Path 定位文件，read_text 读成一段文字，splitlines 拆成一行行。每行再按 Tab 拆成三个名字。状态码仍是字符串，因此右边有引号。`int(size)` 把字节数变成可相加的整数。
2. **Shuffle**　按相同键汇合。小程序用字典分组。真实框架还需要决定每个键由哪一个汇总任务处理，可能把记录传到另一台机器上，并按键排序或组织。这个过程可以带来大量网络和磁盘开销。
3. **Reduce**　每个用户从零开始累计。以 alice 为例，依次是 (1,100)、(2,250)、(3,450)。最后 bob 是 (2,500)，cara 是 (1,90)。合起来 6 次、1040 字节。

## 把三步拆给三个程序

在 Bash 中进入同一目录，先运行第一行，再运行第二行对照。`python3` 是这里 Python 可执行程序的名字。

```sh
python3 mapper.py < access.tsv
python3 mapper.py < access.tsv | LC_ALL=C sort | python3 reducer.py
```

小于号把输入文件交给 mapper 的标准输入。竖线把左边的标准输出接到右边标准输入。`LC_ALL=C` 给后面的 sort 指定这一次排序采用的区域规则。mapper 的 `print(f"{user}\t1\t{int(size)}")` 用制表符把键和值写在同一行。reducer 里的 `groupby` 只把**相邻**且键相同的记录分到一起，所以中间必须先排好。

去掉 sort 再试。开头的 Alice 和第三条 Alice 中间隔着 Bob，就会出现不止一行 Alice。字典版不排序也能全部汇合，因为它把所有分组保留在内存中。文件很大时，要考虑内存能否装下。配套 reducer 逐组读完就输出，依赖框架先组织好输入。

<details>
<summary>迁移题　要算每个用户平均一次返回多少字节，能不能先把每个分片的平均数再平均？</summary>

Alice 的头两条平均 125，剩下一条平均 200，直接平均是 162.5。真实结果是 450 除以 3，等于 150。局部先保存次数和字节和，合并完再除。这样即使某个分片提前汇总，多次合并也不会丢失每一批实际有几条这一信息。

</details>

[MapReduce 原论文](https://storage.googleapis.com/gweb-research2023-media/pubtools/4449.pdf)　·　[Python groupby 的相邻分组规则](https://docs.python.org/3/library/itertools.html#itertools.groupby)

## 换个情况，自己判断

两份日志里都有 alice。希望最后每位用户只有一行统计，映射阶段先按什么作为中间键？

- **A**　原文件的行号
- **B**　用户标识
- **C**　每次传输的字节数

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 归组会把键相同的中间记录聚到一起，汇总时就能同时看见用户在不同输入片段里的数据。

**如果你选了 A**　同一用户的不同访问往往在多行，用行号分组会把这些访问拆散。

**如果你选了 C**　字节数是要累计的量。按它分组会把传输量相同的不同用户混到一起。

</details>

---

**继续动手**　[Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](../practice/02-hadoop/README.md)　·　[独立完成一道变式](../practice/02-hadoop/README.md#try-d0702)

**原始资料**　[Google Research](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)　·　[hadoop.apache.org](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)

[← Google Bigtable](bigtable.md)　·　[专题目录](README.md)　·　[Apache Hadoop →](hadoop.md)
