# 分布式存储与批量计算 · 从头学

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)

从几行访问记录手算每个页面的访问次数。随后把同一批计算分给多处完成，再把结果整理成数值输入。

## 先完成一件小事　用七行访问记录算访问次数

[Python 变量、缩进、列表、字典和循环](basics/python.md) → [Python 按行读日志、拆列和求和](basics/py-table.md) → [MapReduce](mapreduce.md)

把相同的键放到一起再相加。手算一遍，然后让程序给出相同答案。

## 逐篇学习

第一次读代码，先按 [基础课目录](basics/README.md) 选择要补的写法。每篇开头给出本篇会用到的基础。遇到长程序先跟一组明确输入，看执行到哪一行时结果发生变化。每篇结尾有一道情境题，先选答案，再展开三种说法的理由，最后独立修改配套程序。

| 顺序 | 这篇解决什么问题 | 动手 |
| ---: | --- | --- |
| 01 | [Google 文件系统 GFS，读 7 个字节为什么可能访问两个块](gfs.md) | [实作 01](../practice/01-models/README.md#learn-d0701) · [自己试](../practice/01-models/README.md#try-d0701) |
| 02 | [Google Bigtable，想查的是哪一天，还是那一天的哪次修正](bigtable.md) | [实作 01](../practice/01-models/README.md#learn-d0703) · [自己试](../practice/01-models/README.md#try-d0703) |
| 03 | [MapReduce 用七行访问日志亲手走过映射、归组与汇总](mapreduce.md) | [实作 02](../practice/02-hadoop/README.md#learn-d0702) · [自己试](../practice/02-hadoop/README.md#try-d0702) |
| 04 | [Apache Hadoop 一份访问日志怎样进入 HDFS，再变成三行统计](hadoop.md) | [实作 02](../practice/02-hadoop/README.md#learn-d0704) · [自己试](../practice/02-hadoop/README.md#try-d0704) |
| 05 | [Apache HBase，明明写了五次为什么有时只看到一行](hbase.md) | [实作 03](../practice/03-hbase/README.md#learn-d0705) · [自己试](../practice/03-hbase/README.md#try-d0705) |
| 06 | [Apache Spark 先用四个数字启动计算，再做七行日志的用户报告](spark.md) | [实作 04](../practice/04-spark/README.md#learn-d0801) · [自己试](../practice/04-spark/README.md#try-d0801) |
| 07 | [RDD 到底保存了什么，为什么写了 map 还看不到结果](rdd.md) | [实作 04](../practice/04-spark/README.md#learn-d0802) · [自己试](../practice/04-spark/README.md#try-d0802) |
| 08 | [张量从一个数开始，亲手画出 3 行 2 列，再查一次形状错误](tensor.md) | [实作 05](../practice/05-tensorflow/README.md#learn-d0803) · [自己试](../practice/05-tensorflow/README.md#try-d0803) |
| 09 | [TensorFlow 从一次手算的纠错开始，让程序学回两个权重](tensorflow.md) | [实作 05](../practice/05-tensorflow/README.md#learn-d0804) · [自己试](../practice/05-tensorflow/README.md#try-d0804) |

---

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)
