# 分布式存储与批量计算 · 自测

[回到专题首页](../README.md)　·　[按词找练习](index.md)

先回答，再展开核对。能解释原理后，回到对应小节，改动一个输入或条件，预测并检查结果。

[改错挑战 · 同一份日志，为什么换个分区数均值就变了](challenge/README.md)

<a id="quiz-01"></a>

## [01　读日志文件和查某个人的历史，各需要什么索引](01-models/README.md)

**1**　读取 1 GB 文件的实际内容时，主节点和块服务器各做什么？

<details>
<summary>展开核对</summary>

**[Google 文件系统（GFS，Google File System）](01-models/README.md#learn-d0701)**　Google 的 GFS 论文描述了面向大文件的分布式存储。主节点管理元数据，文件切为大块，块服务器在多台机器保存副本来应对故障。

读取一段日志时，客户端先向主节点获取块标识和副本位置，再直接从相应块服务器传输文件内容。

把全部文件内容经由主节点转发会造成瓶颈。论文里的设计将数据传输与元数据管理分开，侧重批量吞吐。

[用具体任务验证](01-models/README.md#try-d0701)

</details>

**2**　要保存网页历史版本，同时让相邻页面便于扫描，应分别考虑哪两个维度？

<details>
<summary>展开核对</summary>

**[Google Bigtable](01-models/README.md#learn-d0703)**　原始 Bigtable 论文把数据表示为稀疏、有序的多维映射。行键、列标识和时间戳共同定位单元版本，相邻行键有利于连续范围读取。

以页面编号为行键，在同一内容列下写入两个采集时间的快照。保留两个版本时，查询可以区分上周和本周的页面内容。

时间戳区分版本，行键决定数据邻近关系。若把单调递增时间放在行键最前面，集中写入容易形成热点。

[用具体任务验证](01-models/README.md#try-d0703)

</details>

<a id="quiz-02"></a>

## [02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](02-hadoop/README.md)

**3**　为什么只增加归约任务数量未必能消除单个热门键造成的拖慢？

<details>
<summary>展开核对</summary>

**[MapReduce](02-hadoop/README.md#learn-d0702)**　MapReduce 是批处理编程模型。Map 将输入转换为中间键值对，框架在 Shuffle 阶段把相同键的数据归组，Reduce 处理每组并生成结果。

统计访问量时，每次访问输出 `(页面, 1)`。不同机器输出的 A 页面记录会被送给负责 A 的归约任务，得到总次数。

一个大热页面可能使某个归约任务独自承担大量数据。如果运算允许局部合并，可在传输前先做局部计数。

[用具体任务验证](02-hadoop/README.md#try-d0702)

</details>

**4**　日志可读、计算代码也未启动，但作业一直等待资源，应先看哪个组件？

<details>
<summary>展开核对</summary>

**[Apache Hadoop](02-hadoop/README.md#learn-d0704)**　Hadoop 提供一组分布式基础组件。HDFS 负责存储文件，YARN 管理集群资源并调度作业，Hadoop MapReduce 负责并行批处理。

网站按天把日志写到 HDFS。夜间作业向 YARN 申请资源，由 MapReduce 任务读取日志、聚合访问量并把结果写回 HDFS。

作业排队时先看资源调度，文件缺块时先看存储，单组数据处理很慢时再检查键分布。三类问题对应不同组件。

[用具体任务验证](02-hadoop/README.md#try-d0704)

</details>

<a id="quiz-03"></a>

## [03　HBase 用行键查连续两天，用版本查修正前的数值](03-hbase/README.md)

**5**　给行键加散列前缀为什么可能让写入更均衡、读取却更复杂？

<details>
<summary>展开核对</summary>

**[Apache HBase](03-hbase/README.md#learn-d0705)**　HBase 是受 Bigtable 启发的分布式宽列数据库，常用 HDFS 存储底层文件。行按行键字典序组织，连续的行键范围由不同 Region 管理。

若行键形如 `site42#2026-06-01`，指定网站前缀后可以连续扫描该站点的数据，并按固定格式日期排列。

只把递增时间放在行键开头，写入可能集中在末尾的 Region。增加散列前缀有助于分散流量，但范围查询可能要合并多个扫描结果。

[用具体任务验证](03-hbase/README.md#try-d0705)

</details>

<a id="quiz-04"></a>

## [04　Spark 用两份分区计算用户特征并复用中间结果](04-spark/README.md)

**6**　同一段日志清洗流程，为什么在两次下游统计时更值得考虑缓存？

<details>
<summary>展开核对</summary>

**[Apache Spark](04-spark/README.md#learn-d0801)**　Spark 是分布式计算引擎。应用可把数据分区交给多个执行进程处理，并用转换和行动操作组织计算，在重复使用同一批结果时选择持久化。

对同一批清洗后的访问记录，先统计总量，再按页面聚合。若两次计算都要用到清洗结果，可持久化这份中间数据来减少重算。

持久化会消耗内存或磁盘。仅使用一次且计算很便宜的中间结果，缓存开销可能超过收益。

[用具体任务验证](04-spark/README.md#try-d0801)

</details>

**7**　过滤代码已经写好，为什么还看不到任务执行，也不必取回全部数据来计数？

<details>
<summary>展开核对</summary>

**[弹性分布式数据集（RDD）](04-spark/README.md#learn-d0802)**　RDD 是 Spark 中按分区组织、可并行处理的容错数据集合。转换操作惰性记录计算关系，行动操作才触发所需计算，丢失的分区可通过依赖关系重新计算。

给包含 1、2、3 的 RDD 执行 `rdd.filter(lambda x: x > 1)` 得到新的 RDD。对新对象调用 `count()` 才触发过滤并返回 2。

把巨大结果用 `collect()` 一次带回驱动进程可能耗尽内存。只求总数可直接调用 `count()`。

[用具体任务验证](04-spark/README.md#try-d0802)

</details>

<a id="quiz-05"></a>

## [05　TensorFlow 从三个用户的特征学回已知公式](05-tensorflow/README.md)

**8**　同为 6 个数，为什么 `[2, 3]` 和 `[3, 2]` 可能代表不同的训练输入？

<details>
<summary>展开核对</summary>

**[张量（Tensor）](05-tensorflow/README.md#learn-d0803)**　稠密张量是同一种数据类型的多维数组。秩表示轴的数量，形状列出各轴的长度。输入约定明确了每个轴表达的业务含义。

把两名用户的三个浮点特征排成两行三列，得到形状为 `[2, 3]` 的二阶张量。转置后形状为 `[3, 2]`，元素总数仍为 6。

只检查元素数量可能掩盖样本轴和特征轴被调换的问题。整理输入时要同时核对形状与轴的语义。

[用具体任务验证](05-tensorflow/README.md#try-d0803)

</details>

**9**　求得梯度后为什么权重还没有变化？返回 `None` 时应先查什么？

<details>
<summary>展开核对</summary>

**[TensorFlow](05-tensorflow/README.md#learn-d0804)**　TensorFlow 支持张量计算与自动微分。训练时用 `tf.GradientTape` 记录涉及被跟踪变量的计算，随后求出损失对各变量的梯度，优化器再据此更新参数。

令 `w = tf.Variable(3.0)`，在记录区间内计算 `loss = w * w`。调用 `tape.gradient(loss, w)` 得到 6，单纯求梯度后变量仍为 3。

若损失在记录区间外计算，或中途脱离受跟踪的运算，梯度可能为 `None`。这和导数恰好等于零含义不同。

[用具体任务验证](05-tensorflow/README.md#try-d0804)

</details>
