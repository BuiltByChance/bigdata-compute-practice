# Apache Spark 先用四个数字启动计算，再做七行日志的用户报告

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-spark/README.md)　·　[独立练习](../practice/04-spark/README.md#try-d0801)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)

**需要时回看**　[MapReduce](mapreduce.md)

前一课的处理思路是「筛掉失败请求，把同一用户的数据合到一起」。现在还要多算几次，例如统计用户人数、所有用户的总字节、每人的特征。希望能把这些步骤组织成一套计算并重复利用中间结果。Spark 是用来描述和执行这类数据处理的计算引擎。通过 Python 使用它的接口叫 PySpark。

## 需要什么程序配合

本课使用 PySpark 4.3.0，配套在 Linux、JDK 21、Python 3.12 上验证，也可用自己的同版本兼容环境。Spark 的许多核心部分运行在 Java 虚拟机中，因此装好 Python 还要让系统能找到合适的 Java。进入配套 04-spark，先核对 `python --version`、`java -version` 和 JAVA_HOME，再按配套步骤创建虚拟环境、安装 requirements.txt。发行包较大，首次安装需要一些时间和磁盘空间。

我们先用一台机器运行。负责组织作业的程序称为 driver。计算被划分成多个较小任务，实际在集群里由 executor 等执行进程负责。`local[2]` 表示在本机使用两个工作线程试验，不能从它推断自己已经有了两台服务器。

## 先让四个数通过两道处理

新建 `first_spark.py`，从同目录运行 `python first_spark.py`。下面所有缩进都保留。

```python
from pyspark import SparkConf, SparkContext

conf = (SparkConf().setMaster("local[2]").setAppName("first-spark")
        .set("spark.ui.enabled", "false")
        .set("spark.driver.host", "127.0.0.1")
        .set("spark.driver.bindAddress", "127.0.0.1"))
with SparkContext(conf=conf) as sc:
    sc.setLogLevel("ERROR")
    raw = sc.parallelize([1, 2, 3, 4], 2)
    doubled = raw.map(lambda n: n * 2)
    kept = doubled.filter(lambda n: n >= 6)
    print("partitions", raw.getNumPartitions())
    print("kept", kept.collect())
    print("sum", kept.sum())
```

`SparkConf()` 新建配置。点号表示在前一步得到的对象上继续调用方法。设置本机模式、任务名、关闭本练习不使用的网页界面，并设置本机通信地址。外层圆括号允许换行书写。`with SparkContext(...) as sc` 打开这次计算所需的上下文，名字简写为 sc，退出缩进区域后停止它。

`parallelize` 把小列表变成能分成多份计算的数据集，最后的 2 表示初始分区数。这里用的对象叫 RDD，下一节会单独拆开。map 对每个 n 算 n 乘 2，概念上得到 2、4、6、8。filter 只让符合条件的 6、8 通过。collect 把结果送回当前 Python 程序，所以屏幕上能看到 `kept [6, 8]`，求和得到 14。

文件开始运行时会有系统日志。找到自己打印的三行即可。若无法创建 Java 网关，先核对 JDK 版本、JAVA_HOME 所指目录和本机进程的错误输出。若工作进程找不到 Python，确认 `PYSPARK_PYTHON` 指向刚刚安装依赖的解释器。

## 把数字换成访问记录

打开配套 features.py，执行 `python features.py`。输入与 Hadoop 相同。先用第一行 `alice\t200\t100` 在纸上走一次。`\t` 表示制表符。

| 代码位置 | 输入 | 结果 |
| --- | --- | --- |
| `sc.textFile(...)` | access.tsv 的本地文件地址 | 一行文字 |
| `raw.map(parse)` | 这一行文字 | `("alice", (200, 100))` |
| `filter(lambda p: p[1][0] == 200)` | 外层一对值 | 通过，404 那条被过滤 |
| `mapValues(lambda s: (1, s[1]))` | 用户名保持不变，只处理右侧 | `("alice", (1, 100))` |
| `reduceByKey(add)` | Alice 的三份数据 | `("alice", (3, 450))` |

`p[1][0]` 先取整行的第二项 (200,100)，再取里面的第一项 200。到 mapValues 时传入的 s 已经只是右边那一对值，因此 `s[1]` 直接得到 100。`add(a, b)` 让两个元组的第一列相加、第二列相加，再返回新的元组。避免直接写 `a + b`，Python 给元组做加法是首尾拼接。

## 计算什么时候真的执行

写下 map、filter 等转换时，Spark 先记住数据来自哪里和需要哪些操作。真正取结果的动作如 count、collect 才会触发计算。为了让多个动作能复用已经算过的分区，配套对汇总后的数据调用 persist。它是一个保存计算结果的请求，第一次动作才会填充相应分区。做完用 unpersist 释放。

`features.count()` 数的是合并后的用户行数 3。`features.values().reduce(add)` 取每个用户的右半部继续合计，得到 6 次、1040 字节。`collect()` 把三条小结果取回并排序，依次是 alice (3,450)、bob (2,500)、cara (1,90)。大型数据不要直接 collect 全量，先用 take 取样或把结果写到合适的存储中。

要传给下一阶段，执行 `python features.py result.tsv`。文件以 x 模式新建，若已存在请换新名字。和配套 Hadoop 的 expected.tsv 对照，同一任务应逐行一致。本篇只示范 Spark 的 RDD 路径，列结构清晰的实际分析任务也适合用 DataFrame 和 Spark SQL。

<details>
<summary>改写题　把四个数的过滤移到乘法之前，仍旧用 n 大于等于 6，会发生什么？</summary>

原始最大值只有 4，先过滤会得到空数据，最终列表为空。若要得到原结果，改为 `raw.filter(lambda n: n >= 3).map(lambda n: n * 2)`。日志里也应先过滤状态再丢掉状态这一列，否则就失去了判断依据。

</details>

[Spark RDD 编程指南](https://spark.apache.org/docs/latest/rdd-programming-guide.html)　·　[Spark SQL 与 DataFrame](https://spark.apache.org/docs/latest/sql-getting-started.html)

## 换个情况，自己判断

Spark 先筛掉失败请求，再从成功请求计算人数和总字节数。两项统计反复使用同一批筛选结果，怎样减少重复计算？

- **A**　只把变量名字缩短，系统就能记住全部分区结果
- **B**　先把所有原始日志收集到一台机器上再开始筛选
- **C**　缓存经常复用的中间结果，最后一次统计后再释放

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 两项统计能在可用时重用已计算的分区。是否有收益还要结合数据大小和内存压力测量。

**如果你选了 A**　名字长短影响阅读，数据是否保留由持久化和运行环境等因素决定。

**如果你选了 B**　这样会把原本可分散的工作压给驱动端，大量数据可能装不下。

</details>

---

**继续动手**　[Spark 用两份分区计算用户特征并复用中间结果](../practice/04-spark/README.md)　·　[独立完成一道变式](../practice/04-spark/README.md#try-d0801)

**原始资料**　[spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html)

[← Apache HBase](hbase.md)　·　[专题目录](README.md)　·　[弹性分布式数据集 →](rdd.md)
