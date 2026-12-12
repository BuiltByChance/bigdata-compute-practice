import sys
from pathlib import Path
from pyspark import SparkConf, SparkContext

def parse(line):
    user, status, size = line.split("\t")
    return user, (int(status), int(size))

def add(a, b):
    return a[0] + b[0], a[1] + b[1]

conf = (SparkConf().setMaster("local[2]").setAppName("book-features")
        .set("spark.ui.enabled", "false")
        .set("spark.driver.host", "127.0.0.1")
        .set("spark.driver.bindAddress", "127.0.0.1"))
with SparkContext(conf=conf) as sc:
    sc.setLogLevel("ERROR")
    raw = sc.textFile(Path("access.tsv").resolve().as_uri(), minPartitions=2)
    valid = raw.map(parse).filter(lambda p: p[1][0] == 200)
    features = (valid.mapValues(lambda s: (1, s[1]))
                .reduceByKey(add, numPartitions=2).persist())
    print("partitions", features.getNumPartitions())
    print("lineage", features.toDebugString().decode())
    n = features.count()
    totals = features.values().reduce(add)
    rows = sorted(features.collect())   # 只取本章三条小结果
    print("users", n, "totals", totals, "features", rows)
    assert (n, totals) == (3, (6, 1040))
    assert rows == [("alice",(3,450)), ("bob",(2,500)), ("cara",(1,90))]
    if len(sys.argv) == 2:
        with open(sys.argv[1], "x", encoding="utf-8", newline="\n") as out:
            for name, (visits, size) in rows:
                out.write(f"{name}\t{visits}\t{size}\n")
    features.unpersist()
