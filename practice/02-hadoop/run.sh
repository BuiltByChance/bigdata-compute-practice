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
