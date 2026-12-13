# RDD 到底保存了什么，为什么写了 map 还看不到结果

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-spark/README.md)　·　[独立练习](../practice/04-spark/README.md#try-d0802)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)

**需要时回看**　[Apache Spark](spark.md)　·　[MapReduce](mapreduce.md)

RDD 是 Resilient Distributed Dataset，常译为弹性分布式数据集。先把这三个词对应到上一节的操作。数据集表示一批可处理的记录。分布式表示能按分区安排到不同计算资源上。弹性表示 Spark 能依据生成过程重新计算丢失的分区，前提是输入和依赖仍然可用。RDD 对外提供不可变的分区数据集合，每次转换得到新的 RDD。

## 在同一个 SparkContext 里观察前后两个对象

复制上一课的 first_spark.py 为 `pairs.py`，保留开头到 `sc.setLogLevel("ERROR")` 那一行为止。把下面代码放在同一 with 里面，和 setLogLevel 保持相同缩进。运行 `python pairs.py`。

```python
    pairs = sc.parallelize([("alice", 100), ("bob", 300), ("alice", 150)], 2)
    raised = pairs.mapValues(lambda n: n + 10)
    totals = raised.reduceByKey(lambda a, b: a + b, numPartitions=2)
    print(totals.toDebugString().decode())
    print("old", pairs.collect())
    print("new", raised.collect())
    print("result", sorted(totals.collect()))
```

`("alice", 100)` 是一个键值对。这里的值是一个整数。`mapValues` 保留键，只把值加 10。第一行输出数据应当还是原来的 100、300、150，第二份为 110、310、160。原始 pairs 从未被改写。最后把相同键的整数相加，Alice 为 270，Bob 为 310。sorted 用来稳定打印顺序。

## 哪一步要把数据搬到一起

想象两个分区分别交给两个人。第一人手里有 Alice 100，第二人手里有 Bob 300 和 Alice 150。要把各自的值加 10，单独处理自己的记录就行。要合计同一个 Alice 的两项，结果必须在某处汇合。Spark 会根据分区规则安排相同的键相遇，这一步通常需要 shuffle，可能产生序列化、网络传输和磁盘读写。

`toDebugString()` 给出一份依赖关系的文字表示，`decode()` 把字节转成普通字符串。从来源沿依赖关系读，寻找 ShuffledRDD 等线索。数字编号会因版本和运行次序变化。不要拿出现的行数当作启动了几台机器。

`reduceByKey` 可以先在各分区合并局部结果，再把结果送往汇总处。整数加法允许换顺序、换分组。减法就有问题，`(10 - 4) - 1` 等于 5，而 `10 - (4 - 1)` 等于 7。自定义合并函数要满足运算的组合要求，不能依赖固定的到达次序。

## 两次动作会不会重新计算

在打印前加以下语句，仍然留在同一个 with 中。

```python
    totals.persist()
    print("users", totals.count())
    print("sample", totals.take(1))
    totals.unpersist()
```

`persist` 标记计划保留将来算出的分区。`count` 是一个行动操作，需要真正访问所有输出记录，结果是 2。`take(1)` 只请求一条，可能复用已经保留的分区。不要假定拿到的必定是按用户名排序的第一条。`unpersist` 取消保留这些结果，之后的动作仍能利用记录的计算过程产生结果。

分区丢失后能借助原来的输入与转换重算，称为利用血缘关系恢复。若每次 map 都向外发一封邮件，任务重试会重复发信。如果输入文件被替换，重新读取也可能与第一次不同。把计算尽量写成同样输入产生同样输出，外部副作用单独处理。

<details>
<summary>独立题　加 10 放在汇总之后，数字还一样吗？</summary>

先对 pairs 按键求和，再对每个用户加 10。Alice 原来有两项，100 加 150 后只加一次 10，变成 260。Bob 只有一项，仍为 310。原流程给每条记录加 10，改后给每个用户加 10。先说清楚「每条」还是「每人」，再选转换顺序。

</details>

[RDD 转换、行动和持久化](https://spark.apache.org/docs/latest/rdd-programming-guide.html)　·　[reduceByKey 的合并要求](https://spark.apache.org/docs/latest/api/python/reference/api/pyspark.RDD.reduceByKey.html)

## 换个情况，自己判断

写了 rows.map(转换函数) 得到 nextRows，没有缓存也没有后续动作。为什么还看不到所有转换后的数据？

- **A**　map 先描述转换规则，用 take(2) 触发取样
- **B**　它已经把 rows 原地全部改写了，直接查看原变量即可
- **C**　只有把分区数改成 1，转换函数才允许执行

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** RDD 的转换通常按需执行。动作提出具体结果需求后，Spark 才调度所需计算。

**如果你选了 B**　转换会生成新的 RDD 描述，原本的 rows 保持原有含义。

**如果你选了 C**　map 可以作用于多个分区。决定是否启动计算的关键在于下游需要什么结果。

</details>

---

**继续动手**　[Spark 用两份分区计算用户特征并复用中间结果](../practice/04-spark/README.md)　·　[独立完成一道变式](../practice/04-spark/README.md#try-d0802)

**原始资料**　[spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html)

[← Apache Spark](spark.md)　·　[专题目录](README.md)　·　[张量 →](tensor.md)
