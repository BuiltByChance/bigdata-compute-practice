# TensorFlow 从一次手算的纠错开始，让程序学回两个权重

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/05-tensorflow/README.md)　·　[独立练习](../practice/05-tensorflow/README.md#try-d0804)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)

**需要时回看**　[张量](tensor.md)

已知计算分数的方法是「访问次数乘 2，再加上以百字节为单位的传输量」。上一节直接把 2 和 1 告诉了程序。现在先把这两个系数遮住，只给输入和正确分数。让程序从 0 开始每次调整一点，最后用没参与学习的一条数据检验它。

TensorFlow 提供张量计算、可修改的变量，以及根据计算过程自动求导的工具。先只学一个参数，就能看清训练循环为何有效。

## 只有一个参数时，自己先猜三次

假设输入 x 是 2，正确答案 y 是 6，程序用 `预测 = x × w`。这里 w 是可以修改的权重。我们用「预测减正确答案」表示误差，再将误差平方得到损失。平方让正负误差都受到惩罚，猜得越偏，损失越大。

| 权重 w | 预测 | 误差 | 损失 |
| ---: | ---: | ---: | ---: |
| 0 | 0 | -6 | 36 |
| 2 | 4 | -2 | 4 |
| 3 | 6 | 0 | 0 |
| 4 | 8 | 2 | 4 |

训练是想把这个损失变小。如果 w 还是 0，稍微增大它，损失就往下走。如果 w 已经 4，继续增大反而更差。**梯度**告诉我们，在当前这个点，参数向增大的方向移动一小步时，损失怎样变化。一个参数时可以先把它理解成损失曲线在该处的斜率。

## 一次只走一步，打开自动求导

按配套 05-tensorflow 建 Python 虚拟环境和安装 CPU 依赖。可先运行 `python -c "import tensorflow as tf; print(tf.__version__)"`，确认能导入。本课的命令分别执行独立文件。Windows 安装时，若最后的错误指向很深的 tensorflow/include 路径，并提示 Long Path，先尝试在较短的独立练习路径中重新建环境，必要时也检查本次安装使用的临时目录长度。新建 `one_step.py`，运行 `python one_step.py`。

```python
import tensorflow as tf

x = tf.constant(2.0)
target = tf.constant(6.0)
w = tf.Variable(0.0)

with tf.GradientTape() as tape:
    prediction = x * w
    loss = tf.square(prediction - target)

gradient = tape.gradient(loss, w)
print("before", float(w), float(prediction), float(loss))
print("gradient", float(gradient))
w.assign_sub(0.1 * gradient)
print("after", float(w), float(x * w), float(tf.square(x * w - target)))
```

1. `import ... as tf` 给库起简短名字。两个 constant 保存本次不训练的数字。`Variable` 创建能在训练中修改的权重，初始值为浮点 0。
2. `with tf.GradientTape() as tape` 开始记录计算。缩进内先求预测 0，再用 `square` 求平方，得到 36。注意产生损失的运算必须被记录，事后只交给它一个普通数字，它无法知道这个数怎样由 w 得来。
3. `tape.gradient(loss, w)` 问的是损失相对 w 的变化率，结果为 -24。负号告诉你增加权重会使当前损失下降。这里 float 只用于把一个标量输出给人看。
4. `assign_sub` 是从变量现值中减掉一个量。`0.1` 叫学习率，控制本次步幅。`0 - 0.1 × (-24) = 2.4`。新预测 4.8，新损失约 1.44。要重新计算这两个数，前一次的 prediction 和 loss 仍保存当时算出的数。

## -24 到底怎么来的

不熟悉微积分也能用两次试算核对方向。w 从 0 到 0.01，预测从 0 到 0.02，损失从 36 到 35.7604。单位变化约为 `(35.7604 - 36) / 0.01 = -23.96`。把步长缩得越来越小，这个比值趋向 -24。知道求导规则后也可以写成 `2 × (x × w - target) × x`。代入就是 `2 × (-6) × 2`。

把学习率从 0.1 改成 1.0 再跑一次。新权重变 24，预测 48，损失变成 1764。方向刚开始对，步子却跨过了最低点。只看训练轮数不能判断训练是否在改善。

## 从一个权重走向两个

回到配套 train.py。左边 x 现在有 3 个用户、2 个特征。w 有 2 行 1 列。正确标签 y 是我们为了核验而构造的，实务中标签要来自可靠数据。读这部分时可以同时打开前一课的形状表。

```python
y = 2.0 * x[:, :1] + x[:, 1:]
w = tf.Variable([[0.0], [0.0]])
def loss():
    pred = tf.matmul(x, w)
    tf.debugging.assert_equal(tf.shape(pred), tf.shape(y))
    return tf.reduce_mean(tf.square(pred - y))
```

`x[:, :1]` 取所有人的第一列并保留列轴，`x[:, 1:]` 取第二列。两项加起来仍是 [3,1]。矩阵乘法一次给三人打分。先用 assert_equal 比较形状，避免 [3,1] 和 [3] 意外相减成 [3,3]。然后将三个误差分别平方，再用 reduce_mean 求平均，这个数叫均方误差。

初始权重为零，三人的预测全是 0。手算 `(10.5² + 9² + 2.9²) / 3`，约 66.5533。这是你在训练前就能推出来的第一项验收结果。

## 阅读训练循环与最终输出

```python
for step in range(350):
    with tf.GradientTape() as tape:
        value = loss()
    g = tape.gradient(value, w)
    w.assign_sub(0.02 * g)
```

配套文件还在第一次更新前多打印了一次梯度。`range(350)` 依次产生 0 到 349。每一轮对现在的 w 重新预测、计算损失、求出两个方向、整体更新。运行 `python train.py`。这里提供一组 CPU 运行结果，最后几位浮点数会有差异。

| 核对点 | 观察结果 | 怎样判断 |
| --- | --- | --- |
| x、w、y 形状 | (3,2)、(2,1)、(3,1) | 两个系数对齐两列，三人各一个分数 |
| 第一次梯度 | 约 -34.93、-63.24 | 减去负数，两个权重都会增加 |
| 损失 | 66.5533 降到约 0.000181 | 下降到初始值的千分之一以下 |
| 权重 | 约 1.978、1.012 | 接近埋在造题规则中的 2 和 1 |
| 新输入 [2,3] | 约 6.991 | 与手算的 7 相差不到 0.05 |

若已经跑过 Spark，可以用 `python train.py ../04-spark/result.tsv` 直接读上一章生成的同格式文件。若损失不降，先检查特征单位、预测与标签形状、梯度是否为 None 和学习率。这个练习能验证计算和训练机制。三个虚构用户和自行生成的标签无法证明真实业务的预测效果。

<details>
<summary>独立改写　把真实规则换成每次访问 3 分，每百字节仍为 1 分。要改哪些地方？</summary>

将构造 y 时的 2.0 改为 3.0。新输入 [2,3] 的目标从 7 变成 9，记得同步修改最后的分数断言。先看权重是否靠近 3 和 1，损失是否在下降。若只是末位尚有小误差，可以增加迭代次数。本次用 350 步和这个新规则测试，权重约 2.962 与 1.020，新输入得到 8.986。不要把待训练的 w 直接写成正确答案，那样就失去了验证学习过程的意义。

</details>

[TensorFlow 安装](https://www.tensorflow.org/install/pip)　·　[自动求导的说明](https://www.tensorflow.org/guide/autodiff)　·　[GradientTape](https://www.tensorflow.org/api_docs/python/tf/GradientTape)　·　[可训练变量](https://www.tensorflow.org/api_docs/python/tf/Variable)

## 换个情况，自己判断

TensorFlow 训练中 w 初值为 0，算出的梯度是 −24。执行 w.assign&#95;sub(0.1 &#42; gradient)，更新后 w 是多少？

- **A**　2.4 左右
- **B**　−2.4 左右
- **C**　24 左右

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** assign&#95;sub 从当前值减去给定量。0 减去负的 2.4，参数向正方向移动。

**如果你选了 B**　这是乘以学习率后的梯度，还要从旧权重中减去它。

**如果你选了 C**　方向虽然对了，但漏掉了学习率 0.1 对这次改动幅度的缩放。

</details>

---

**继续动手**　[TensorFlow 从三个用户的特征学回已知公式](../practice/05-tensorflow/README.md)　·　[独立完成一道变式](../practice/05-tensorflow/README.md#try-d0804)

**原始资料**　[tensorflow.org](https://www.tensorflow.org/guide/autodiff)

[← 张量](tensor.md)　·　[专题目录](README.md)
