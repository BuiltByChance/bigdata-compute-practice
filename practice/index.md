# 分布式存储与批量计算 · 技术与任务对照

[回到专题首页](../README.md)　·　[闭卷自测](quiz.md)

按技术名搜索，点左栏进入对应操作。右栏直达规范、官方手册、维护方文档或原始论文。

[改错挑战 · 同一份日志，为什么换个分区数均值就变了](challenge/README.md)

## [01　读日志文件和查某个人的历史，各需要什么索引](01-models/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Google 文件系统（GFS，Google File System）](01-models/README.md#learn-d0701) | [做题](01-models/README.md#try-d0701) | [Google Research](https://research.google/pubs/the-google-file-system/) |
| [Google Bigtable](01-models/README.md#learn-d0703) | [做题](01-models/README.md#try-d0703) | [Google Research](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/)　·　[docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/schema-design) |

## [02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](02-hadoop/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [MapReduce](02-hadoop/README.md#learn-d0702) | [做题](02-hadoop/README.md#try-d0702) | [Google Research](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)　·　[hadoop.apache.org](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html) |
| [Apache Hadoop](02-hadoop/README.md#learn-d0704) | [做题](02-hadoop/README.md#try-d0704) | [hadoop.apache.org · 1](https://hadoop.apache.org/)　·　[hadoop.apache.org · 2](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html) |

## [03　HBase 用行键查连续两天，用版本查修正前的数值](03-hbase/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Apache HBase](03-hbase/README.md#learn-d0705) | [做题](03-hbase/README.md#try-d0705) | [hbase.apache.org](https://hbase.apache.org/book.html) |

## [04　Spark 用两份分区计算用户特征并复用中间结果](04-spark/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Apache Spark](04-spark/README.md#learn-d0801) | [做题](04-spark/README.md#try-d0801) | [spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html) |
| [弹性分布式数据集（RDD）](04-spark/README.md#learn-d0802) | [做题](04-spark/README.md#try-d0802) | [spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html) |

## [05　TensorFlow 从三个用户的特征学回已知公式](05-tensorflow/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [张量（Tensor）](05-tensorflow/README.md#learn-d0803) | [做题](05-tensorflow/README.md#try-d0803) | [tensorflow.org](https://www.tensorflow.org/guide/tensor) |
| [TensorFlow](05-tensorflow/README.md#learn-d0804) | [做题](05-tensorflow/README.md#try-d0804) | [tensorflow.org](https://www.tensorflow.org/guide/autodiff) |
