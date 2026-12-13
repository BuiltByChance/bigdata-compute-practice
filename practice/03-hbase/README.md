# 03　HBase 用行键查连续两天，用版本查修正前的数值

[← 上一章](../02-hadoop/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-spark/README.md)

**验收目标**　能设计行键、列族和限定符，用 get 与 scan 证明时间版本和行范围是两个维度。

**实测**　HBase 2.6.7 Hadoop 3 二进制包、JDK 17、单机本地文件系统。建表、写入、读两个版本、区间和前缀扫描

<details>
<summary>本章文件 · 1 份</summary>

- [visits.hbase](visits.hbase)

</details>

<a id="learn-d0705"></a>

**先读懂这一步**　[Apache HBase](../../learn/hbase.md)

<details>
<summary>先修回顾与原始资料 · Apache HBase</summary>

**Apache HBase**　HBase 是受 Bigtable 启发的分布式宽列数据库，常用 HDFS 存储底层文件。行按行键字典序组织，连续的行键范围由不同 Region 管理。

[hbase.apache.org](https://hbase.apache.org/book.html)　·　[独立练习](#try-d0705)

</details>

同一天的访问量会被更正。Alice 的 12 月 1 日先记为 2，补入漏掉的请求后改为 3。需要同时支持「查当前值」「查上次版本」「取两天范围」。HBase 把按字典序相邻的一段行划入一个 Region，按行键范围读取比到处过滤用户字段更自然。

## 启动单机实例

使用隔离的 Linux 测试环境和普通用户。下载并校验 [HBase 2.6.7 的 Hadoop 3 发行包](https://hbase.apache.org/downloads.html)。设置 HBASE_HOME 为解压目录、JAVA_HOME 为 JDK 17。使用全新工作目录，确保没有同名表，2181、16000 等端口空闲。这里用发行包默认 standalone 配置和嵌入式 ZooKeeper，无须另启上一章的 HDFS。此模式只适合开发，本地文件系统的持久性条件与分布式配置有差异。

```sh
export HBASE_HEAPSIZE=640
export HBASE_OPTS="-XX:ActiveProcessorCount=2"
"$HBASE_HOME/bin/hbase" master start
```

等到日志显示 Master 已完成初始化。另一个终端设置相同的 JAVA_HOME 和 HBASE_HOME，进入本章目录。可先交互执行 `"$HBASE_HOME/bin/hbase" shell`，依次粘贴文件中的命令。也可用非交互模式完整跑一次，两者选其一。

```sh
"$HBASE_HOME/bin/hbase" shell -n < visits.hbase
```

**[visits.hbase](visits.hbase)**

```hbase
create 'visit_lab', {NAME => 'm', VERSIONS => 3}
put 'visit_lab', 'alice#20261201', 'm:views', '2', 1000
put 'visit_lab', 'alice#20261201', 'm:views', '3', 2000
put 'visit_lab', 'alice#20261201', 'm:bytes', '450', 2000
put 'visit_lab', 'alice#20261202', 'm:views', '1', 3000
put 'visit_lab', 'bob#20261201', 'm:views', '5', 4000
get 'visit_lab', 'alice#20261201', {COLUMN => 'm:views', VERSIONS => 3}
scan 'visit_lab', {STARTROW => 'alice#20261201', STOPROW => 'alice#20261203', COLUMNS => ['m:views']}
scan 'visit_lab', {ROWPREFIXFILTER => 'bob#'}
exit
```

## 为什么结果有时一行两个值，有时两行各一个值

- 表预先声明列族 m，限定符 views 和 bytes 随写入出现。列族允许保留最多 3 个版本。写入时间戳 1000 等是为了精确排序而选用的毫秒示例，屏幕上可能显示为 1970 年附近。业务日期在行键中。
- 第一次 get 固定同一行和一列，要求最多 3 个版本，应看到时间较新的 3 和较老的 2，输出仍是 1 row。若用同一时间戳重写同一单元，不能指望出现第二个独立版本。
- 第一次 scan 限定起始行和排他停止行，只投影 m:views。应输出 alice 的两天，值为 3 和 1。它使用默认最新版本，既不包含 m:bytes，也不包含 bob。
- 第二次 scan 只读取 `bob#` 前缀，得到 5。加分隔符可以避免把 bobby 当成 bob。

**为什么写入和查询快慢有差异**　普通写入路径涉及预写日志和内存中的 MemStore，之后数据刷成存储文件，并通过压缩合并控制文件数量。查询要在合适的行范围、列和版本里合并可见数据。跨用户的全表访问量不适合在每次页面请求时扫描整表，可以用批处理预先汇总。

## 改写与排错

增加 `alice#20261203` 的一条访问记录，原区间扫描应仍是两行。把停止行改成 04 才能得到三行。新开一个 shell，按原行键写入时间戳 1500 的更正值 9，再 get 三个版本。顺序应为 3、9、2。查询默认版本仍应为 3。列族版本或 TTL 限制可能让旧值消失，不能假定历史永久存在。

重复运行时若 create 报表已存在，保留表并跳过建表，或更换整套练习表名。若 shell 报无法连接，先确认是在同一网络环境、使用相同配置，并检查 Master 是否已完成初始化。退出 shell 并停止自己启动的前台进程。

[HBase 手册与 Shell](https://hbase.apache.org/book.html) · [运行模式](https://hbase.apache.org/docs/configuration/hbase-run-models)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0705"></a>

### Apache HBase

在 HBase 读取 alice 第一天 m:views 的两个版本，再扫描她连续两天的最新值。

<details>
<summary>核对做法与结果</summary>

列族保留版本数要足够，get 指定 VERSIONS 能看到 2000 时的 3 与 1000 时的 2。scan 的起止行针对行键，得到两行各一个最新值。列族、限定符与业务日期各有不同职责。

[回看讲解](#learn-d0705)

</details>

---

[← 上一章](../02-hadoop/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-spark/README.md)
