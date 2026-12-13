# 改错挑战 · 同一份日志，为什么换个分区数均值就变了

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)

**目标**　用可合并的中间结果统计每个用户的成功响应平均字节数，验证重分区不会改答案。

**实测**　Python 3.13。已验证初始实现触发失败，参考实现通过同一套 5 项检查。

## 先复现失败

工作目录 `practice/challenge`。运行环境为 Python 3.10+ 标准库。初始文件特意保留了问题，第一次出现失败属于预期。只改 [work.py](work.py)，保留 [检查程序](check.py) 作为对照。

一名用户有三次成功响应，字节数分别是 100、100、700。前两条进第一分区，最后一条进第二分区。两边各算一个平均数再取平均，结果是 400。手算三次响应的正确结果后，再看代码中丢掉了什么信息。

```sh
python check.py
```

修好后用 `python check.py --answer` 对照。Windows 也可用 `py -3` 代替 python。

## 写下预测后再改

1. 测试传入一组分区。每条记录是 `(用户, HTTP 状态码, 字节数)`，输入已解析且字节数非负。与正文一致，只统计 200，每条成功记录各计一次，只有失败记录的用户不出现。
2. `partial(partition)` 输出每个用户的局部统计，`combine(left,right)` 合并两个统计，`finish(stats)` 最后才给出每人均值。中间值结构自己定，不能在结果里保留全部原始日志。
3. 同一组分区按不同顺序或不同的树形结构合并，应有相同答案。处理空分区时不丢值。不要修改传入的中间结果。

**[work.py](work.py)**

```python
def partial(partition):
    groups = {}
    for user, status, size in partition:
        if status == 200:
            groups.setdefault(user, []).append(size)
    return {k: sum(v)/len(v) for k, v in groups.items()}


def combine(left, right):
    result = left.copy()
    for key, value in right.items():
        result[key] = (result[key] + value)/2 if key in result else value
    return result


def finish(stats):
    return stats
```

## 对照答案

<details>
<summary>先尝试自己修好，再展开看原因和参考代码</summary>

保留总字节和成功次数两个整数，各自按键相加。这两个分量的加法都满足结合律、交换律，缺少的键可用二元组 (0, 0) 作为零值。只在最终按用户做一次除法。局部值合并后仍是相同类型，可再交给下一个合并器。这个练习验证聚合逻辑，调度和跨机传输要结合真实的 Hadoop、Spark 作业观察。

**[answer.py](answer.py)**

```python
def partial(partition):
    groups = {}
    for user, status, size in partition:
        if status == 200:
            total, count = groups.get(user, (0, 0))
            groups[user] = total + size, count + 1
    return groups


def combine(left, right):
    result = left.copy()
    for user, (size, n) in right.items():
        total, count = result.get(user, (0, 0))
        result[user] = total + size, count + n
    return result


def finish(stats):
    return {user: total/count for user, (total, count) in stats.items()}
```

</details>

## 再加一条测试

在 Hadoop 与 Spark 两章输入中增加一名用户，分别加入 100、100、700 三条成功记录。换一种划分方式重跑。核对总次数 3、总字节 900、平均值 300。再构造一条失败记录证明它不会改变统计。

[Hadoop MapReduce 教程](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)　·　[Spark 按键合并](https://spark.apache.org/docs/latest/api/python/reference/api/pyspark.RDD.reduceByKey.html)

**回到对应章节**　[02-hadoop](../02-hadoop/README.md)　·　[04-spark](../04-spark/README.md)

---

**全部文件**　[answer.py](answer.py)　·　[check.py](check.py)　·　[work.py](work.py)

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)
