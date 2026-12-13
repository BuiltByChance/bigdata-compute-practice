# 分布式存储与批量计算实战笔记

从几行访问记录手算每个页面的访问次数。随后把同一批计算分给多处完成，再把结果整理成数值输入。

**第一次学**　[从保存文件、运行命令开始](learn/basics/README.md)　·　[看懂术语和符号](learn/basics/symbols.md)　·　[逐步看](learn/walk.md)　·　[第 1 篇　Google 文件系统 GFS，读 7 个字节为什么可能访问两个块](learn/gfs.md)　·　[全部 9 篇讲解](learn/README.md)

**短路线**　[用七行访问记录算访问次数](learn/README.md)　把相同的键放到一起再相加。手算一遍，然后让程序给出相同答案。

把七行日志变成可以验算的用户特征。GFS 与 Bigtable 通过论文、小模型和边界问题理解。MapReduce 与 Spark 用同一份输入分别实现。HBase 验证历史版本，TensorFlow 用聚合结果学回两个已知参数。

先用 Python 运行第 01 章和第 02 章的管道，不需要集群。准备好隔离 Linux 环境再完成单节点 HDFS、HBase、Spark 与 TensorFlow。02、03 用 JDK 17，04 用 JDK 21，Python 示例在 3.12 下验证。每章有独立输入，可以分开完成。完整路线建议按 01 → 02 → 04 → 05，再用 03 保存和查询修正后的特征。

[下载源码与笔记 ZIP](https://github.com/BuiltByChance/bigdata-compute-practice/archive/refs/heads/main.zip)　·　[首次运行指南](https://github.com/BuiltByChance/web-protocols-review/blob/main/GETTING_STARTED.md)　·　[按词查找](practice/index.md)　·　[闭卷自测](practice/quiz.md)　·　[离线阅读](https://github.com/BuiltByChance/bigdata-compute-practice/raw/refs/heads/main/workshop.html)　·　[18 个专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)

**5 章 · 9 个条目 · 9 道分项练习与对应解法 · 1 道改错挑战 · 1 项综合验收**

## 按技术从头看

先看讲解中的例子，做篇末情境题，对照三种说法的理由。再合上答案自己改一个条件，到配套实作对照源码。

**01　读日志文件和查某个人的历史，各需要什么索引**

[Google 文件系统](learn/gfs.md)　·　[Google Bigtable](learn/bigtable.md)

**02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总**

[MapReduce](learn/mapreduce.md)　·　[Apache Hadoop](learn/hadoop.md)

**03　HBase 用行键查连续两天，用版本查修正前的数值**

[Apache HBase](learn/hbase.md)

**04　Spark 用两份分区计算用户特征并复用中间结果**

[Apache Spark](learn/spark.md)　·　[弹性分布式数据集](learn/rdd.md)

**05　TensorFlow 从三个用户的特征学回已知公式**

[张量](learn/tensor.md)　·　[TensorFlow](learn/tensorflow.md)

## 第一次动手

从仓库下载 ZIP 并解压。准备 Python 3，进入 [practice/01-models](practice/01-models/README.md)。

`python models.py`

**通过条件**　预测跨块位置和两次截点读数，再核对计算结果。

## 改错挑战

**[同一份日志，为什么换个分区数均值就变了](practice/challenge/README.md)**　用可合并的中间结果统计每个用户的成功响应平均字节数，验证重分区不会改答案。

在 `practice/challenge` 中先运行检查，观察失败再改代码。初始版本故意保留问题。Python 3.13。已验证初始实现触发失败，参考实现通过同一套 5 项检查。

## 从访问日志得到聚合特征，再交给张量计算

各章以对应的章节文件夹为工作目录。先预测结果，再运行示例。完成章末的改写任务后，用下方综合练习检验自己能否脱离原代码。

| 章节 | 完成时能验证什么 | 验证范围 |
| --- | --- | --- |
| [01　读日志文件和查某个人的历史，各需要什么索引](practice/01-models/README.md) | 能由字节范围计算要读的块，按行键与时间戳定位单元，说明故障后哪些结果需要重新验证。 | 原理推演 |
| [02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](practice/02-hadoop/README.md) | 能编写 mapper 和 reducer，解释归组、排序及局部合并的条件，向空 HDFS 写文件并核对作业输出。 | 实测 |
| [03　HBase 用行键查连续两天，用版本查修正前的数值](practice/03-hbase/README.md) | 能设计行键、列族和限定符，用 get 与 scan 证明时间版本和行范围是两个维度。 | 实测 |
| [04　Spark 用两份分区计算用户特征并复用中间结果](practice/04-spark/README.md) | 能写一组 RDD 转换和行动操作，读懂 shuffle，计算请求数与字节总量，并给下一章输出三行特征。 | 实测 |
| [05　TensorFlow 从三个用户的特征学回已知公式](practice/05-tensorflow/README.md) | 能给张量每个轴命名，用 GradientTape 完成训练循环，识别广播导致的静默错误。 | 实测 |

## 独立验收

给访问日志增加 3 行，让一个新用户成功两次，另有一次失败。先写手算的用户数、访问量和字节和，再分别修改 MapReduce 与 Spark 的验收断言。

1. 按键排序，比对两份制表符文件。解释计数不守恒时应该从解析、过滤、重复记录还是归组检查。
2. 存一条更正前和更正后的 HBase 单元，分别查最新值和历史值。说清业务日期和版本时间戳。
3. 把新输出交给训练脚本，标出新的 batch 大小、特征轴及标签形状。选一个训练集中没有的输入并手算结果，保存实际误差。最后说明单节点实验不能验证的网络、容错和资源调度假设。

## 怎样核对

每章开头注明实际验证的环境和边界。章内可展开概念回顾和原始资料。示例使用练习数据，真实系统还需根据版本、权限、容量与部署环境核对。

**离线复习**　解压后打开 `workshop.html`，点「入门 → 动手改代码」试运行简单的网页。可以在代码旁查语法、选择情境题答案并查看理由、在本机记录进度。首次装依赖和查阅外部资料可能需要网络。

## 接着练

[12　关系型、文档型与分布式数据库](https://github.com/BuiltByChance/data-systems-review)　·　[17　服务监控、日志与前端观测](https://github.com/BuiltByChance/observability-practice)

[跨专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)　·　[双窗口综合项目](https://github.com/BuiltByChance/web-protocols-review/blob/main/practice/project/README.md)
