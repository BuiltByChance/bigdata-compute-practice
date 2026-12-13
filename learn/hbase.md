# Apache HBase，明明写了五次为什么有时只看到一行

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-hbase/README.md)　·　[独立练习](../practice/03-hbase/README.md#try-d0705)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)

**需要时回看**　[Google Bigtable](bigtable.md)　·　[Apache Hadoop](hadoop.md)

把访问报告做成一个能查询的服务。Alice 的 12 月 1 日访问量先记为 2，补齐日志后变成 3。她还要看连续两天的数据。HBase 可以把一段相邻行键放在一起，并给一个单元格保留多个版本。现在真正建一张表，分辨一次查询里返回了多少行、多少列、每列几个版本。

## 先选查询入口

要按用户看连续日期，行键选 `alice#20261201`。读者从左到右先见用户名再见日期，相同用户的键会在按字节排列的行中靠近。把相邻的一段行分配和管理的单位叫 Region。真正提供这些区域数据访问的进程称为 RegionServer。Master 管理区域分配等集群工作。测试版的单机模式把很多组件放在一起启动，便于观察读写。

先跟配套 03-hbase 的说明，在独立 Linux 练习目录准备 HBase 2.6.7、JDK 17 并启动 standalone 实例。本例用本地文件系统，不需要保留上一课的 HDFS 进程。等到初始化完成，另开终端执行 `"$HBASE_HOME/bin/hbase" shell`。下面各段输入 HBase Shell，使用一张先前不存在的练习表。如果想一次跑完，改用同一目录的 visits.hbase，不要重复创建已存在的表。

## 创建表与写入

```text
create 'visit_lab', {NAME => 'm', VERSIONS => 3}
put 'visit_lab', 'alice#20261201', 'm:views', '2', 1000
put 'visit_lab', 'alice#20261201', 'm:views', '3', 2000
put 'visit_lab', 'alice#20261201', 'm:bytes', '450', 2000
put 'visit_lab', 'alice#20261202', 'm:views', '1', 3000
put 'visit_lab', 'bob#20261201', 'm:views', '5', 4000
```

- `create` 后面先写表名。花括号是这一列族的设置，`=>` 左边是选项，右边是值。NAME 给列族取名 m，VERSIONS 允许保存最多 3 个版本。它不会凭空造出 3 个值。
- 每条 put 后依次是表名、行键、列、内容和时间戳。`m:views` 里的 m 是预先创建的列族，views 是这个族中的限定符。新增 bytes 指标时不需要再建一个 m。
- 这里的 `'2'` 和 `'450'` 以字符串形式输入。HBase 的单元内容是字节，客户端要约定如何编码和解释。末尾 1000、2000 等是很小的毫秒时间戳，因此在屏幕上看到 1970 年附近并不奇怪。业务日期保存在行键中。

## 固定一行，取它的两次修正

```text
get 'visit_lab', 'alice#20261201', {COLUMN => 'm:views', VERSIONS => 3}
```

get 要求具体行键。COLUMN 只取 views，VERSIONS 最多取 3 份。这里确实只有 2 个版本，按新到旧看到值 3、2，底部仍会显示 1 row。因为两份值都属于 12 月 1 日这一行。若不明确请求多个版本，通常只返回最新值。

## 放宽行范围，每行只取最新的

```text
scan 'visit_lab', {STARTROW => 'alice#20261201', STOPROW => 'alice#20261203', COLUMNS => ['m:views']}
scan 'visit_lab', {ROWPREFIXFILTER => 'bob#'}
```

scan 扫描一段行。起点包含 01，终点排除 03，因此本次得到 01 与 02 两行，分别为 3 和 1。`COLUMNS` 后面的方括号是一列或多列组成的列表。第二条只要行键以 bob# 开头，得到 5。井号也能防止把 bobby 的记录包含进来。

再在交互窗口补入 `put 'visit_lab', 'alice#20261201', 'm:views', '9', 1500`，重复 get。按时间戳从新到旧，应是 3、9、2。你最后写入了 9，选择最新**版本**时仍然是 3。完成后输入 `exit` 退出并停止自己的练习实例。

## 写得进去之后还要考虑什么

记录写入时，通常先有供故障恢复的预写日志和内存中的 MemStore。内存内容达到条件后刷成存储文件，后台合并多个文件，查询再按行、列、时间等规则取可见值。保留版本数与 TTL 会影响历史值能否继续读取。要做全站每天总访问量，不宜让每个页面每次扫所有用户，可以提前用批处理整理出面向报表的另一份结果。

<details>
<summary>改题　行键改为 20261201#alice 后，哪个需求更方便，哪个需要重新设计？</summary>

取某一天所有用户可以按日期前缀扫描。取某一个人连续多天的查询会分散到不同日期。还要评估新写入都集中到今天这个前缀时的热点。没有一种字段顺序能自动让所有问题都只需一次短扫描。

</details>

[HBase 参考手册](https://hbase.apache.org/book.html)　·　[HBase 运行模式](https://hbase.apache.org/docs/configuration/hbase-run-models)

## 换个情况，自己判断

同一行同一列允许保留 3 个版本。先 put 值 4、时间戳 3000，后 put 值 9、时间戳 2000。get 只取最新一版，会读到什么？

- **A**　13
- **B**　4
- **C**　9

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 在本例中按版本时间戳选最新，3000 大于 2000。最后到达的写入可以带着较早的版本。

**如果你选了 A**　写两个版本并不会自动把内容相加。要做求和必须明确指定计算规则。

**如果你选了 C**　这是最后输入的值，给它的时间戳却更小。区分操作到达顺序和版本顺序。

</details>

---

**继续动手**　[HBase 用行键查连续两天，用版本查修正前的数值](../practice/03-hbase/README.md)　·　[独立完成一道变式](../practice/03-hbase/README.md#try-d0705)

**原始资料**　[hbase.apache.org](https://hbase.apache.org/book.html)

[← Apache Hadoop](hadoop.md)　·　[专题目录](README.md)　·　[Apache Spark →](spark.md)
