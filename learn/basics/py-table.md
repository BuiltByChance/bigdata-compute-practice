# Python 读一行日志，把文字拆成三列，再把两列数字相加

[← 上一篇](python-env.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](numbers.md)

[先猜结果，再一步步核对](../walk.md#walk-log)

打开日志文件可能看见一串名字和数字。先把一行看成一段文字，再决定按什么规则切成列。下面所有代码依次附加到 `lines.py`，在所在目录用 `python lines.py` 运行。只用 Python 3 自带功能。

```python
line = "alice\t200\t150\n"
print(line)
print(repr(line))
fields = line.rstrip("\n").split("\t")
print(fields)
user, status, size = fields
print(user, status == "200", int(size) + 50)
```

`\t` 表示一个制表符，常叫 Tab。`\n` 表示换行。文件以制表符分列时，常用扩展名 .tsv。`print(line)` 会按这些符号换列换行，`repr` 用能辨认特殊字符的写法显示同一份内容。

`rstrip("\n")` 去掉末尾的换行，再按制表符 `split` 成三段，得到 `['alice', '200', '150']`。用三个变量名按对应位置拆开。此时状态和大小还是字符串。用 `status == "200"` 比较两段文字，返回 True。要做加法，先用 `int` 转为整数，得到 200。若写 `size + "50"`，则是拼接文字，得到 15050。

## 给每个人保留两个值

```python
rows = [("alice", 100), ("bob", 300), ("alice", 150)]
totals = {}
for name, size in rows:
    count, amount = totals.get(name, (0, 0))
    totals[name] = (count + 1, amount + size)
    print(name, totals[name])
```

小括号内的两个值组成一个元组。第一次查 alice 还没有记录，`get` 的第二个参数给出默认的 (0, 0)。登记 1 次，100 字节，写回 (1, 100)。第二次 alice 出现时，取出原来的 (1, 100)，改为 (2, 250)。这里创建一对新值并换掉旧值。用无上下文的数字很容易把两列搞反，先在纸上写出顺序是「次数、字节」。

## 读懂 map、filter 和 lambda

```python
sizes = [100, 300, 150]
big = filter(lambda n: n >= 150, sizes)
print(list(big))
hundreds = map(lambda n: n / 100, sizes)
print(list(hundreds))
```

`lambda n: n >= 150` 是接收一个值、回答真假的短函数。filter 逐个调用它，保留符合条件的项，得到 [300, 150]。map 逐项计算新值，得到 [1.0, 3.0, 1.5]。这里 Python 的 map、filter 给出的是迭代器，交给 list 才逐个取出。再次 `print(list(big))` 会看到空列表，第一次已经把它读完。分布式计算框架也用 map 等名字，运行地点与触发计算的规则要按具体框架理解。

## 用一条命令把文件交给程序

```python
from pathlib import Path
path = Path("tiny-sample.tsv")
with path.open("x", encoding="utf-8") as f:
    f.write("alice\t200\t150\nbob\t404\t40\n")
with path.open(encoding="utf-8") as f:
    for text in f:
        print(text.rstrip("\n").split("\t"))
```

`"x"` 表示新建，已有同名文件时会提示 FileExistsError，避免覆盖。重复练习可另取文件名，或保留已有文件，只执行后半段读取。`with` 的缩进范围结束后文件关闭。另一种输入方法是让程序从 `sys.stdin` 逐行读，这就是标准输入。Bash 中 `python3 mapper.py < access.tsv` 里的小于号把右边的文件接给左边程序。管道符 `|` 则把前一个程序的输出交给下一个程序的输入。

<details>
<summary>试着去掉一列　如果输入只有 alice 与 200 两项，会在什么时候报错？</summary>

split 仍会给出列表，但只有两项。解包到三个名字时会得到 ValueError。真实批处理要决定如何记录坏行、是否跳过、怎样计数。只为了程序不报错而把缺失的字节数默认为零，可能悄悄改变报表含义。

</details>

[文本与文件操作](https://docs.python.org/3/tutorial/inputoutput.html)　·　[序列与字典](https://docs.python.org/3/tutorial/datastructures.html)　·　[map 与 filter](https://docs.python.org/3/library/functions.html)

---

[先猜结果，再一步步核对](../walk.md#walk-log)　·　[← 上一篇](python-env.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](numbers.md)
