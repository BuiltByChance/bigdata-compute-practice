# 04　Spark 用两份分区计算用户特征并复用中间结果

[← 上一章](../03-hbase/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)　·　[下一章 →](../05-tensorflow/README.md)

**验收目标**　能写一组 RDD 转换和行动操作，读懂 shuffle，计算请求数与字节总量，并给下一章输出三行特征。

**实测**　PySpark 4.3.0、Java 21、Python 3.12。local[2] 运行，输出与 Hadoop 结果逐字节一致。未模拟集群节点损失

<details>
<summary>本章文件 · 3 份</summary>

- [access.tsv](access.tsv)
- [features.py](features.py)
- [requirements.txt](requirements.txt)

</details>

<a id="learn-d0801"></a><a id="learn-d0802"></a>

**先读懂这一步**　[Apache Spark](../../learn/spark.md)　·　[弹性分布式数据集](../../learn/rdd.md)

<details>
<summary>先修回顾与原始资料 · Apache Spark / 弹性分布式数据集</summary>

**Apache Spark**　Spark 是分布式计算引擎。应用可把数据分区交给多个执行进程处理，并用转换和行动操作组织计算，在重复使用同一批结果时选择持久化。

[spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html)　·　[独立练习](#try-d0801)

**弹性分布式数据集（RDD）**　RDD 是 Spark 中按分区组织、可并行处理的容错数据集合。转换操作惰性记录计算关系，行动操作才触发所需计算，丢失的分区可通过依赖关系重新计算。

[spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html)　·　[独立练习](#try-d0802)

</details>

## 先运行，再调换操作的顺序

使用 Linux、JDK 21 和 Python 3.12，设置 JAVA_HOME 指向 JDK 根目录。本章自带 [同一份七行输入](access.tsv)，不依赖 HDFS。进入当前目录后执行。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PYSPARK_PYTHON="$VIRTUAL_ENV/bin/python"
export SPARK_LOCAL_IP=127.0.0.1
python features.py result.tsv
diff -u ../02-hadoop/expected.tsv result.tsv
```

输出文件以独占模式新建，重复实验换新文件名，或不传文件名只显示结果。若只有本章源码，按下表核对即可。

| 用户 | 200 次数 | 字节和 |
| --- | --- | --- |
| alice | 3 | 450 |
| bob | 2 | 500 |
| cara | 1 | 90 |

**[features.py](features.py)**

```python
import sys
from pathlib import Path
from pyspark import SparkConf, SparkContext

def parse(line):
    user, status, size = line.split("\t")
    return user, (int(status), int(size))

def add(a, b):
    return a[0] + b[0], a[1] + b[1]

conf = (SparkConf().setMaster("local[2]").setAppName("book-features")
        .set("spark.ui.enabled", "false")
        .set("spark.driver.host", "127.0.0.1")
        .set("spark.driver.bindAddress", "127.0.0.1"))
with SparkContext(conf=conf) as sc:
    sc.setLogLevel("ERROR")
    raw = sc.textFile(Path("access.tsv").resolve().as_uri(), minPartitions=2)
    valid = raw.map(parse).filter(lambda p: p[1][0] == 200)
    features = (valid.mapValues(lambda s: (1, s[1]))
                .reduceByKey(add, numPartitions=2).persist())
    print("partitions", features.getNumPartitions())
    print("lineage", features.toDebugString().decode())
    n = features.count()
    totals = features.values().reduce(add)
    rows = sorted(features.collect())   # 只取本章三条小结果
    print("users", n, "totals", totals, "features", rows)
    assert (n, totals) == (3, (6, 1040))
    assert rows == [("alice",(3,450)), ("bob",(2,500)), ("cara",(1,90))]
    if len(sys.argv) == 2:
        with open(sys.argv[1], "x", encoding="utf-8", newline="\n") as out:
            for name, (visits, size) in rows:
                out.write(f"{name}\t{visits}\t{size}\n")
    features.unpersist()
```

## 这段程序在哪里真正动起来

1. **Driver 和分区**　SparkContext 组织作业。local[2] 指定本机两个工作线程，数据分区数由输入和算子决定。一次只处理一个分区的任务可由线程执行，不能把两个线程当作两台机器。
2. **转换**　textFile 建立读取入口，map 和 filter 描述每行如何处理。mapValues 把状态和字节转换为 `(1, bytes)`，保留用户键。创建 RDD 主要记下依赖关系，真正遍历记录要等行动操作。
3. **Shuffle**　同一用户的输入可能在两端。reduceByKey 允许先做分区内合并，再按键重新分发。查看 toDebugString 中的 ShuffledRDD 和分区数 2，尝试解释为何不能只做一次独立 map。求和满足结合与交换要求，字符串按原始到达顺序拼接则没有这个保证。
4. **复用**　persist 声明复用意图，count 首次计算并填充可用缓存。第二次 reduce 合计得到 (6, 1040)，第三次 collect 返回三行。丢失可重算分区时，Spark 可依输入与依赖重建。缓存会被驱逐，输入可重读和转换可重复执行都很重要。用完 unpersist。
5. **取回边界**　collect 把全部结果带回驱动端。这里只剩三行。面对大结果改用分区输出或有限采样。不要在 map 里直接发送不可重复的外部请求，任务重试可能重复副作用。

## 独立验收

给 bob 的 404 改成 200，先改预期结果再运行。用户数仍为 3，总次数变为 7，总字节为 1080，bob 是 (3, 540)。将 reduceByKey 的分区数改为 3，观察调试信息，最终统计应不变。去掉 persist 后，语义仍相同，但后续行动操作可能需要重算。判断性能应查看阶段和任务指标，避免从极小样本的单次耗时下结论。

**排错**　网关提前退出先看 Java 版本与 JAVA_HOME。工作进程 Python 版本不一致时，确认 PYSPARK_PYTHON 指向同一虚拟环境。文件找不到时先核对工作目录和本机 file URI。集群上各机器不一定看得到驱动机本地路径。

[安装与依赖](https://spark.apache.org/docs/latest/api/python/getting_started/install.html) · [RDD 编程指南](https://spark.apache.org/docs/latest/rdd-programming-guide.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0801"></a>

### Apache Spark

Spark 只处理状态为 200 的请求。预先手算聚合结果，然后多加一条非 200 日志。

<details>
<summary>核对做法与结果</summary>

先确认 3 个用户共 6 次与 1040 字节。额外失败行不改变结果。观察 reduceByKey 前后的 lineage 和分区，保留小数据 collect 的边界，大结果应使用分布式输出。

[回看讲解](#learn-d0801)

</details>

<a id="try-d0802"></a>

### 弹性分布式数据集（RDD）

给 RDD 转换链上的 map、filter、reduceByKey、persist、count、collect 分类。哪一步真正开始计算？

<details>
<summary>核对做法与结果</summary>

前面三项建立转换关系，persist 声明物化后的复用策略，第一次行动 count 触发所需计算。后续 collect 可复用仍在缓存的分区。取消缓存也不改变确定性转换应得的值。

[回看讲解](#learn-d0802)

</details>

---

[← 上一章](../03-hbase/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)　·　[下一章 →](../05-tensorflow/README.md)
