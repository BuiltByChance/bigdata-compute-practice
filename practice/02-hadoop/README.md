# 02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总

[← 上一章](../01-models/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-hbase/README.md)

**验收目标**　能编写 mapper 和 reducer，解释归组、排序及局部合并的条件，向空 HDFS 写文件并核对作业输出。

**实测**　Hadoop 3.5.0、JDK 17、Python 3。真实 HDFS 单节点 NameNode 和 DataNode，Streaming 本地执行，逐行比对三行结果。未启用 YARN

<details>
<summary>本章文件 · 5 份</summary>

- [access.tsv](access.tsv)
- [expected.tsv](expected.tsv)
- [mapper.py](mapper.py)
- [reducer.py](reducer.py)
- [run.sh](run.sh)

</details>

## 先用管道解题

<a id="learn-d0702"></a>

**先读懂这一步**　[MapReduce](../../learn/mapreduce.md)

<details>
<summary>先修回顾与原始资料 · MapReduce</summary>

**MapReduce**　MapReduce 是批处理编程模型。Map 将输入转换为中间键值对，框架在 Shuffle 阶段把相同键的数据归组，Reduce 处理每组并生成结果。

[Google Research](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)　·　[hadoop.apache.org](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)　·　[独立练习](#try-d0702)

</details>

日志每行依次为用户、HTTP 状态、传输字节，字段由制表符分隔。要求统计每人成功响应次数和字节和，本题把成功限定为 200。下方七行里 bob 有一次 404，不能计算成访问量或字节数。

**[access.tsv](access.tsv)**

```tsv
alice	200	100
bob	200	300
alice	200	150
cara	200	90
bob	404	40
alice	200	200
bob	200	200
```

只用 Bash、Python 3 和 sort 即可先检查转换逻辑。在源码目录运行，`pipefail` 使中间失败能传到命令退出状态。

```sh
set -o pipefail
python3 mapper.py <access.tsv | LC_ALL=C sort | python3 reducer.py | diff -u expected.tsv -
```

**[mapper.py](mapper.py)**

```python
import sys

for line in sys.stdin:
    user, status, size = line.rstrip("\n").split("\t")
    if status == "200":
        print(f"{user}\t1\t{int(size)}")
```

**[reducer.py](reducer.py)**

```python
import sys
from itertools import groupby

def split(line):
    user, count, size = line.rstrip("\n").split("\t")
    return user, int(count), int(size)

for key, values in groupby(map(split, sys.stdin), key=lambda row: row[0]):
    visits = size = 0
    for _, n, b in values:
        visits += n
        size += b
    print(f"{key}\t{visits}\t{size}")
```

Map 产生 `用户 → (1,字节)`。Shuffle 按 key 分区，使相同用户进入同一个 reducer，并把分区内的键排序。Reduce 在一段连续的键上逐行累加。手工管道的 sort 只模拟单个分区内的排序。如果删掉 sort，`groupby` 只会合并相邻的同名记录，alice 会出现多行。

**能不能先在 mapper 端局部合并**　可以先算部分次数和部分字节和，再把结果相加。合并逻辑必须在不执行、执行一次或多次时都给出相同最终语义。用「每批平均值的平均」代替总和除总次数，在分批大小不同时会出错。保留分子和分母到最后一步。

## 接入 Hadoop

<a id="learn-d0704"></a>

**先读懂这一步**　[Apache Hadoop](../../learn/hadoop.md)

<details>
<summary>先修回顾与原始资料 · Apache Hadoop</summary>

**Apache Hadoop**　Hadoop 提供一组分布式基础组件。HDFS 负责存储文件，YARN 管理集群资源并调度作业，Hadoop MapReduce 负责并行批处理。

[hadoop.apache.org · 1](https://hadoop.apache.org/)　·　[hadoop.apache.org · 2](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)　·　[独立练习](#try-d0704)

</details>

HDFS 的 NameNode 管文件名字空间和块信息，DataNode 保存块。集群里 YARN 可以分配计算资源，MapReduce 负责拆分输入、排任务和整理中间结果。本实验用两个真实存储进程，计算通过 LocalJobRunner 执行，便于只观察存储和数据流。

下载并核对 [Hadoop 3.5.0](https://hadoop.apache.org/releases.html)，解压后设置 HADOOP_HOME 和指向 JDK 17 的 JAVA_HOME，准备 Python 3。以普通用户在独立、仅回环网络的 Linux 环境运行。只使用本章目录中的样本。确认本机 19000 至 19004 端口空闲，临时目录有足够空间。

```sh
"$HADOOP_HOME/bin/hadoop" version
bash run.sh
```

[完整启动与检查脚本](run.sh) 每次在系统临时目录生成全新的配置和数据目录。先读取实际的名字目录并核对，才初始化本次新名字空间。脚本退出时停止自己启动的两个进程，保留本次目录供排查。已有集群、共享账号与真实数据环境绝不能直接套用格式化命令。

1. 先看 `dfsadmin -report`。需要一台存活的 DataNode，否则检查本次目录的 nn.log、dn.log。
2. `dfs -mkdir` 和 `dfs -put` 写入 HDFS 的 /logs 路径。`fsck` 列出文件、块和位置。这里只有一个存储进程，副本数为 1，无法检验多机副本恢复。
3. Streaming 通过 `-files` 分发两个 Python 文件。命令中的 `-D` 通用配置在作业参数之前。标准输出只放中间数据，诊断信息写到标准错误。
4. 程序读取 `/counts/part-*` 再与本地期望文件做 diff。日志应含 6 条成功输入映射到 3 条输出，末行是 `OK: output matches expected.tsv`。文件里成功字节共 1040。

**[expected.tsv](expected.tsv)**

```tsv
alice	3	450
bob	2	500
cara	1	90
```

## 读一次完整脚本

**[run.sh](run.sh)**

```bash
#!/usr/bin/env bash
set -euo pipefail
: "${HADOOP_HOME:?Set HADOOP_HOME to Hadoop 3.5.0}"
: "${JAVA_HOME:?Set JAVA_HOME to JDK 17}"
lab="$(mktemp -d /tmp/visit-hdfs.XXXXXXXX)"
echo "Lab: $lab"
export HADOOP_CONF_DIR="$lab/conf"
export HADOOP_LOG_DIR="$lab/logs"
export HADOOP_PID_DIR="$lab/pids"
export HADOOP_HEAPSIZE_MAX=512
export HADOOP_OPTS="-XX:ActiveProcessorCount=2"
mkdir "$HADOOP_CONF_DIR" "$HADOOP_LOG_DIR" "$HADOOP_PID_DIR"
cat >"$HADOOP_CONF_DIR/core-site.xml" <<EOF
<configuration>
 <property><name>fs.defaultFS</name><value>hdfs://127.0.0.1:19000</value></property>
 <property><name>hadoop.tmp.dir</name><value>$lab/work</value></property>
</configuration>
EOF
cat >"$HADOOP_CONF_DIR/hdfs-site.xml" <<EOF
<configuration>
 <property><name>dfs.namenode.name.dir</name><value>file://$lab/name</value></property>
 <property><name>dfs.datanode.data.dir</name><value>file://$lab/data</value></property>
 <property><name>dfs.replication</name><value>1</value></property>
 <property><name>dfs.namenode.http-address</name><value>127.0.0.1:19001</value></property>
 <property><name>dfs.datanode.address</name><value>127.0.0.1:19002</value></property>
 <property><name>dfs.datanode.http.address</name><value>127.0.0.1:19003</value></property>
 <property><name>dfs.datanode.ipc.address</name><value>127.0.0.1:19004</value></property>
</configuration>
EOF
hdfs="$HADOOP_HOME/bin/hdfs"
hadoop="$HADOOP_HOME/bin/hadoop"
# 只允许新生成的名字目录，避免连接旧集群
[[ $("$hdfs" getconf -confKey dfs.namenode.name.dir) == "file://$lab/name" ]]
[[ ! -e "$lab/name" ]]
"$hdfs" namenode -format -nonInteractive >"$lab/format.log" 2>&1
pids=()
stop_lab() {
  for pid in "${pids[@]}"; do kill -TERM "$pid" 2>/dev/null || true; done
  wait || true
}
trap stop_lab EXIT
"$hdfs" namenode >"$lab/nn.log" 2>&1 &
pids+=("$!")
"$hdfs" datanode >"$lab/dn.log" 2>&1 &
pids+=("$!")
ready=false
for i in {1..12}; do
  for pid in "${pids[@]}"; do kill -0 "$pid"; done
  if "$hdfs" dfsadmin -report >"$lab/report" 2>&1 && grep -q 'Live datanodes (1)' "$lab/report"; then
    ready=true
    break
  fi
  sleep 1
done
[[ "$ready" == true ]]
"$hdfs" dfs -mkdir /logs
"$hdfs" dfs -put access.tsv /logs/
"$hdfs" dfs -ls /logs
"$hdfs" fsck /logs -files -blocks -locations
"$hadoop" jar "$HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-3.5.0.jar" \
  -D mapreduce.framework.name=local -D mapreduce.job.reduces=1 \
  -files mapper.py,reducer.py -input /logs -output /counts \
  -mapper 'python3 mapper.py' -reducer 'python3 reducer.py'
"$hdfs" dfs -cat '/counts/part-*' >"$lab/result.tsv"
cat "$lab/result.tsv"
diff -u expected.tsv "$lab/result.tsv"
echo "OK: output matches expected.tsv"
```

**排错**　出现输出目录已存在时换一个全新输出路径。作业把结果当新目录写出，不能假设它会追加。遇到数字解析失败，先把对应行独立送进 mapper，核对分隔符和是否有标题行。若临时配置缺少 log4j.properties，发行包可能给出日志配置警告，可把该发行包自带的日志配置复制到新配置目录。

## 改写题

把状态 304 也计为一次成功但只计 0 字节。加一条 alice 的 304，alice 应得到 4 和 450。再给 alice 多加一条 404，聚合不得改变。改成两个 reducer 后，比较结果前要按键排序，不要依赖各 part 文件的输出次序。

[论文](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/) · [HDFS 设计](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html) · [单节点](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-common/SingleCluster.html) · [Streaming](https://hadoop.apache.org/docs/r3.5.0/hadoop-streaming/HadoopStreaming.html) · [MapReduce 教程](https://hadoop.apache.org/docs/r3.5.0/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0702"></a>

### MapReduce

把访问日志拆成两批，各自先做局部合并再全局相加。为什么不能直接把各批的平均响应大小再平均？

<details>
<summary>核对做法与结果</summary>

每个有效记录映射为用户和 (1,字节数)，按键分别合并计数与总量。alice 最终为 3、450，平均 150。批量不等大时必须用总字节除以总次数。

[回看讲解](#learn-d0702)

</details>

<a id="try-d0704"></a>

### Apache Hadoop

先用本机管道再用 Hadoop Streaming 处理同一份访问日志，证明输出经过 HDFS。

<details>
<summary>核对做法与结果</summary>

检查 NameNode 与 DataNode 的本机练习状态，核对输入文件、输出 part 文件与 expected.tsv。将结果排序后逐行比较。HDFS 存储与 LocalRunner 计算是两个维度，不据此推断多节点调度。

[回看讲解](#learn-d0704)

</details>

---

[← 上一章](../01-models/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-hbase/README.md)
