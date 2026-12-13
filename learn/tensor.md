# 张量从一个数开始，亲手画出 3 行 2 列，再查一次形状错误

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/05-tensorflow/README.md)　·　[独立练习](../practice/05-tensorflow/README.md#try-d0803)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)

**需要时回看**　[Apache Spark](spark.md)

取出上一节的用户报告。去掉姓名，保留「访问次数」和「每 100 字节为一份的传输量」。我们暂时假设分数是每次访问 2 分，每百字节 1 分。先在纸上算出来，等会儿让程序核对。

| 用户 | 次数 | 百字节数 | 目标分数 |
| --- | ---: | ---: | ---: |
| alice | 3 | 450 / 100 = 4.5 | 3 × 2 + 4.5 × 1 = 10.5 |
| bob | 2 | 500 / 100 = 5 | 9 |
| cara | 1 | 90 / 100 = 0.9 | 2.9 |

## 先认清轴、形状和数据类型

在 TensorFlow 的入门语境中，张量是一份按规则的轴组织、元素有共同数据类型的数据。先把它和熟悉的数字、列表、表格联系起来。

| 写法 | 输入几个下标才能取一个数 | 形状 | 叫法 |
| --- | ---: | --- | --- |
| `3.0` | 0 | `[]` | 标量 |
| `[3.0, 4.5]` | 1 | `[2]` | 向量 |
| `[[3.0, 4.5]]` | 2 | `[1, 2]` | 一行两列的矩阵 |
| `[[3,4.5], [2,5], [1,0.9]]` | 2 | `[3, 2]` | 三行两列的矩阵 |

这里的**秩**指有几条轴，shape 形状指每条轴有多长。最后一行有两条轴，一条选择用户，一条选择这个用户的哪一项特征。它的秩是 2，元素总数是 6。dtype 是数据类型，`tf.float32` 表示每个数按 32 位浮点数表示，适合本次带小数的输入，十进制小数可能有微小舍入误差。

## 只用 Python 算一次每行的分数

保存为 `score.py`，运行 `python score.py`。

```python
x = [[3.0, 4.5], [2.0, 5.0], [1.0, 0.9]]
weights = [2.0, 1.0]
print(len(x), len(x[0]))
print(x[0], x[0][1])
for row in x:
    result = row[0] * weights[0] + row[1] * weights[1]
    print(result)
```

外层列表有三行，第一行的内部列表有两项。`x[0]` 拿到 Alice 的整行，再写 `[1]` 才拿到她的第二项 4.5。权重是每项特征乘多少，乘完按行相加。输出正是 10.5、9.0、2.9。若把第二列改回原始字节 450、500、90，第二个权重应改为 0.01 才能保持同一含义。

## 在 TensorFlow 里一次算完

进入配套 05-tensorflow，在单独的 Python 环境安装 `python -m pip install -r requirements.txt`。本章使用 CPU 版 TensorFlow 2.22.0。新建 `shapes.py`，运行 `python shapes.py`。

```python
import tensorflow as tf

x = tf.constant([[3.0, 4.5], [2.0, 5.0], [1.0, 0.9]], dtype=tf.float32)
w = tf.constant([[2.0], [1.0]])
pred = tf.matmul(x, w)
print(x.shape, w.shape, pred.shape)
print(pred.numpy())
print(x[:, 0].shape, x[:, :1].shape)
```

`tf.constant` 从嵌套列表创建张量。w 多加了一层方括号，变成 2 行 1 列的权重表。`tf.matmul` 做矩阵乘法。一张 [3,2] 的表乘 [2,1]，中间的 2 与 2 必须对应。左边每一行与右边的一列逐项相乘再相加，外面的 3 和 1 留下来，得到三行一列。`.numpy()` 在这里把具体数值取成可以显示的数组。

冒号表示取一个范围。`x[:, 0]` 逗号前取所有行，逗号后指定单列位置 0，结果形状 [3]。`x[:, :1]` 逗号后改用切片取第 0 列到第 1 列之前，保留这一条列轴，形状 [3,1]。

## 一个不会报错的计算错误

把下面的内容接到 shapes.py 后面。

```python
target = tf.constant([10.5, 9.0, 2.9])
wrong = pred - target
right = pred - target[:, None]
print("wrong", wrong.shape, wrong.numpy())
print("right", right.shape, right.numpy())
```

本来每个预测都几乎等于正确答案。为什么 wrong 却有 9 个数？按广播规则，形状从末尾开始对齐。右边的 [3] 仿佛横向一排 [1,3]，左边 [3,1] 是竖向一列，两边可以扩成 [3,3]。第一行在算 10.5 分别减 10.5、9、2.9，比较了三个不同用户。第二种写法 `[:, None]` 在末尾补一条长度为 1 的轴，目标也为 [3,1]，这次才是同一个人对同一个人。

<details>
<summary>独立检查　如果把权重写成 [[2.0, 1.0]]，还能做相同的矩阵乘法吗？</summary>

这时权重形状 [1,2]，输入的列数 2 对不上权重的行数 1，矩阵乘法会报形状不兼容。可以用 `tf.transpose(w)` 交换这张权重表的行列，或按示例直接构造 [2,1]。和上面的错误广播相比，立即报错反而更容易发现。训练前应明确核对预测与目标的形状。

</details>

[TensorFlow 张量、形状和广播](https://www.tensorflow.org/guide/tensor)　·　[矩阵乘法](https://www.tensorflow.org/api_docs/python/tf/linalg/matmul)

## 换个情况，自己判断

输入张量是 3 行 2 列，每行一个人、每列一个指标。每人要按两个权重算出一个分数。右侧权重矩阵应是什么形状？

- **A**　2 行 1 列
- **B**　1 行 2 列
- **C**　3 行 1 列

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 矩阵乘法要求中间维度对齐。3×2 乘 2×1 得到 3×1，正好每个人一个分数。

**如果你选了 B**　两个权重都有，但方向错了。左边的 2 列无法和右边的 1 行配对。

**如果你选了 C**　3 是样本数。需要给两个指标配权重，因此右侧第一维要对上 2。

</details>

---

**继续动手**　[TensorFlow 从三个用户的特征学回已知公式](../practice/05-tensorflow/README.md)　·　[独立完成一道变式](../practice/05-tensorflow/README.md#try-d0803)

**原始资料**　[tensorflow.org](https://www.tensorflow.org/guide/tensor)

[← 弹性分布式数据集](rdd.md)　·　[专题目录](README.md)　·　[TensorFlow →](tensorflow.md)
