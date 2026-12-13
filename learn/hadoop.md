# Apache Hadoop 一份访问日志怎样进入 HDFS，再变成三行统计

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-hadoop/README.md)　·　[独立练习](../practice/02-hadoop/README.md#try-d0704)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)　·　[配置文件、缩进、环境变量与占位符](basics/config.md)

**需要时回看**　[MapReduce](mapreduce.md)　·　[Google 文件系统](gfs.md)

前一篇用 Python 把七条日志分组。若文件不在当前电脑上，而是分散在不同机器的硬盘上，程序还得知道怎样找数据、把计算分给谁、如何在任务失败时处理。Hadoop 是一组协作的开源项目，先把存储和计算两件事分开。

## 各组件替你管哪一步

| 名称 | 它管理的东西 | 在本例中找什么证据 |
| --- | --- | --- |
| HDFS | 文件名、文件块及副本 | /logs/access.tsv，块所在位置 |
| Hadoop MapReduce | 输入切分、计算任务、中间结果和汇总 | mapper 收到行，reducer 收到同键的一组 |
| YARN | 集群中任务所需的计算资源和调度 | 本实验用本地执行器，未启用这一层 |

HDFS 中 NameNode 维护文件如何组织以及块的信息。DataNode 存放实际的块。客户端先取位置，再与合适的存储节点传输内容。一整个文件可以有多个块。同一个块也可以有多个副本。计算时划分给某个 map 任务的输入范围叫 split，不能一概把每个块等同于一条业务记录或一个固定任务。

## 不装集群，先看 Hadoop 交给你的两个文件

打开配套 02-hadoop，先运行上一课的 mapper、sort、reducer。回到 reducer.py 看最容易跳过的一行。

```python
for key, values in groupby(map(split, sys.stdin), key=lambda row: row[0]):
    visits = size = 0
    for _, n, b in values:
        visits += n
        size += b
    print(f"{key}\t{visits}\t{size}")
```

- `sys.stdin` 逐行接收前面交过来的数据。`split` 是文件中自定义的函数，按制表符拆开并将最后两列转成整数。一行会得到 `("alice", 1, 100)`。
- 这里小写的 `map(split, ...)` 是 Python 自带的函数，对每行应用 split。前面谈的整个 MapReduce 框架管理着更大的数据处理过程。
- `lambda row: row[0]` 从每行中取第一个值。`groupby` 看到一段相邻同名记录就交出用户名 key 和这一组可依次读取的 values。
- `visits = size = 0` 把两个计数变量从 0 开始。`_` 是我们不打算再用的名字，n 和 b 是本条次数与字节数。print 和内层 for 左侧对齐，所以读完整组才打印一次。

## 运行真实的单节点 HDFS

准备配套标明的独立 Linux 练习环境、JDK 17、Hadoop 3.5.0 二进制包与 Python 3。设置 JAVA_HOME 与 HADOOP_HOME 指向各自的解压根目录。只在自己的隔离练习环境，在 02-hadoop 目录执行。

```sh
"$JAVA_HOME/bin/java" -version
"$HADOOP_HOME/bin/hadoop" version
bash run.sh
```

前两条核对工具。双引号保证目录有空格时仍被当作一个路径，美元符号让 Bash 取变量的值。第三条运行本仓库的脚本。**先读 run.sh 中的目录检查**。它用 mktemp 建自己的新临时目录，把本次配置、日志、名字目录和块目录指向那里。只有核对配置路径且名字目录不存在时才初始化一次。切勿把初始化步骤拆出来用于已有 HDFS。

脚本开头打印本轮 Lab 路径。后面启动 NameNode 和 DataNode，等待看到一台存活的 DataNode，再执行下面三类动作。下面命令是给你在 run.sh 内定位的片段，依赖脚本设置的变量。程序退出后会停止这两个练习进程。

### 先分清本地路径和 HDFS 路径

```sh
"$hdfs" dfs -mkdir /logs
"$hdfs" dfs -put access.tsv /logs/
"$hdfs" dfs -ls /logs
"$hdfs" fsck /logs -files -blocks -locations
```

第一条在配置指向的 HDFS 中建目录，第二条把当前机器的 access.tsv 上传到 HDFS。第三条列远端目录内容，第四条检查文件对应的块和位置。这里的 `/logs` 由 HDFS 命令解释。直接在系统文件管理器找本地 /logs 不会得到同一个位置。

### 再读作业命令里的参数

Streaming 可以用能读标准输入、写标准输出的程序当 mapper 与 reducer。名字里的 Streaming 在这里表示通过输入输出流接上外部程序，本次仍是读完固定文件的一次批处理。

`-files` 分发 Python 文件，`-input /logs` 指向原始文件目录，`-output /counts` 是作业输出目录。`-mapper` 和 `-reducer` 后面各是一条要执行的命令。配置指定本地执行与一个 reducer。若在 mapper 用普通 print 输出调试文字，它也会当作中间数据传过去。可把诊断信息写到 `sys.stderr`。

### 最后看批处理是否真的正确

`dfs -cat '/counts/part-*'` 把本次输出文件读回，单引号避免本地 shell 提前展开星号。`diff -u` 与 expected.tsv 逐行比较。应该是 alice 3 次 450 字节，bob 2 次 500 字节，cara 1 次 90 字节。总共 6 次、1040 字节。启动成功却输出不符时，先检查原文件分隔符、mapper 的筛选和 reducer 的分组，别急着重装服务。

<details>
<summary>迁移题　增加一行 bob、200、50，怎样验证整条处理流程？</summary>

在练习副本的 access.tsv 末尾用真正的 Tab 增加这行，并更新 expected.tsv 中的 bob 为 3 次 550 字节。先验证管道，再用 run.sh 的新临时目录重跑。用户数仍为 3，成功响应增到 7，总字节为 1090。多节点副本恢复与 YARN 调度仍需单独的集群实验。

</details>

[HDFS 架构](https://hadoop.apache.org/docs/stable/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html)　·　[Hadoop Streaming](https://hadoop.apache.org/docs/stable/hadoop-streaming/HadoopStreaming.html)　·　[YARN](https://hadoop.apache.org/docs/stable/hadoop-yarn/hadoop-yarn-site/YARN.html)

## 换个情况，自己判断

已经把本机 access.tsv 上传到 HDFS 的 /logs。之后只改本机文件，作业仍读取 HDFS 原路径。为什么输出没变？

- **A**　Hadoop 会把每次新增的最后一行自动丢掉
- **B**　输入仍是之前上传的副本，需要把新输入交给作业再重跑
- **C**　只要本地文件名相同，HDFS 必定已同步，错误只可能在汇总公式

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 上传建立了另一份数据。核对 HDFS 的实际输入内容，给下一次运行选择新的输入与输出路径。

**如果你选了 A**　没有规则要求忽略最后一行。先确认那条记录是否出现在程序实际读取的文件中。

**如果你选了 C**　普通上传不会持续监视本地文件变化。输入源还没排查完就不能锁定公式。

</details>

---

**继续动手**　[Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](../practice/02-hadoop/README.md)　·　[独立完成一道变式](../practice/02-hadoop/README.md#try-d0704)

**原始资料**　[hadoop.apache.org · 1](https://hadoop.apache.org/)　·　[hadoop.apache.org · 2](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)

[← MapReduce](mapreduce.md)　·　[专题目录](README.md)　·　[Apache HBase →](hbase.md)
