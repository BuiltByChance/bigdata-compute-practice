# 05　TensorFlow 从三个用户的特征学回已知公式

[← 上一章](../04-spark/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-05)

**验收目标**　能给张量每个轴命名，用 GradientTape 完成训练循环，识别广播导致的静默错误。

**实测**　TensorFlow CPU 2.22.0、Python 3.12。直接读取上章 Spark 输出，检查形状、第一步梯度、损失下降与新样本分数

<details>
<summary>本章文件 · 3 份</summary>

- [features.tsv](features.tsv)
- [requirements.txt](requirements.txt)
- [train.py](train.py)

</details>

<a id="learn-d0803"></a><a id="learn-d0804"></a>

**先读懂这一步**　[张量](../../learn/tensor.md)　·　[TensorFlow](../../learn/tensorflow.md)

<details>
<summary>先修回顾与原始资料 · 张量 / TensorFlow</summary>

**张量（Tensor）**　稠密张量是同一种数据类型的多维数组。秩表示轴的数量，形状列出各轴的长度。输入约定明确了每个轴表达的业务含义。

[tensorflow.org](https://www.tensorflow.org/guide/tensor)　·　[独立练习](#try-d0803)

**TensorFlow**　TensorFlow 支持张量计算与自动微分。训练时用 `tf.GradientTape` 记录涉及被跟踪变量的计算，随后求出损失对各变量的梯度，优化器再据此更新参数。

[tensorflow.org](https://www.tensorflow.org/guide/autodiff)　·　[独立练习](#try-d0804)

</details>

我们先造一道知道答案的题。用户分数等于 `2 × 访问次数 + 字节数 / 100`。让程序从零学习两个权重，然后拿一条新输入面对手算值。标签在这里由程序构造，这个练习只能验证张量与训练过程，不能证明模型学到了真实用户偏好。

## 准备数据

推荐 Linux x86-64、Python 3.12 和支持本版本的 CPU。单独创建虚拟环境，不要求安装 GPU 工具。进入本章目录。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python train.py
```

若刚完成第 04 章，可把最后一行换成 `python train.py ../04-spark/result.tsv`。本章也提供等价输入。第一列为名字，只用于核对顺序，不能直接当作有大小关系的数值输入。

**[features.tsv](features.tsv)**

```tsv
alice	3	450
bob	2	500
cara	1	90
```

## 先核对秩与形状

| 张量 | 形状 | 业务含义 |
| --- | --- | --- |
| x | [3, 2] | 每行是一个用户，每列是访问次数或百字节数 |
| w | [2, 1] | 两项特征分别对应一个待训练权重 |
| y、pred | [3, 1] | 每个用户对应一个数值，保留最后的单列轴 |
| loss | [] | 全部样本平方误差的均值，是标量 |

前三个都是秩 2，秩是轴的数量。元素类型使用 float32。`x[:, :1]` 保留形状 [3,1]，`x[:, 0]` 却得到 [3]。后者与 [3,1] 相减时，广播可能生成 [3,3]。运算本身合法，含义却变成用户两两比较。代码在计算前检查预测和标签形状。

**[train.py](train.py)**

```python
from pathlib import Path
import sys
import tensorflow as tf

path = Path(sys.argv[1] if len(sys.argv) > 1 else "features.tsv")
records = [r.split("\t") for r in path.read_text("utf-8").splitlines()]
x = tf.constant([[int(r[1]), int(r[2]) / 100] for r in records], dtype=tf.float32)
tf.debugging.assert_shapes([(x, ("batch", 2))])
# 为了验算，按已知规则构造标签。每行的两列分别是访问数、百字节数。
y = 2.0 * x[:, :1] + x[:, 1:]
w = tf.Variable([[0.0], [0.0]])
def loss():
    pred = tf.matmul(x, w)
    tf.debugging.assert_equal(tf.shape(pred), tf.shape(y))
    return tf.reduce_mean(tf.square(pred - y))

initial = float(loss())
for step in range(350):
    with tf.GradientTape() as tape:
        value = loss()
    g = tape.gradient(value, w)
    if step == 0:
        print("shape", x.shape, w.shape, y.shape, "gradient", g.numpy().ravel())
    w.assign_sub(0.02 * g)
final = float(loss())
new = tf.constant([[2.0, 3.0]])
score = float(tf.matmul(new, w)[0, 0])
print("loss", initial, "->", final, "weights", w.numpy().ravel(), "score", score)
assert final < initial / 1000 and abs(score - 7) < .05
```

## 手算第一步然后看收敛

1. 根据 x 的三行，算出 y 为 10.5、9、2.9。初始权重全零，预测全零。平均平方误差是 `(10.5² + 9² + 2.9²) / 3 ≈ 66.5533`。
2. `tf.GradientTape` 记录变量参与的运算。设误差为 e = xw − y，梯度为 `2 xᵀ e / 3`。首轮应约为 [-34.9333, -63.24]。损失函数必须在 tape 的记录范围内计算。
3. 每轮用 `w.assign_sub(0.02 * g)` 沿负梯度移动。不要误写成 Python 名字重新绑定，导致下一轮失去可跟踪的变量。每次新建一个 tape，只对这一步求一次梯度。
4. 本次 350 步后权重约 [1.9776, 1.0121]，损失约 0.000181。访问 2 次、300 字节的样本传入 `[2,3]`，输出约 6.991，接近手算的 7。浮点数以误差范围验收，不要求所有硬件逐位相同。

## 故意改坏再修正

把 y 临时压成 [3] 并观察 shape 断言，让它在算损失前报错。再把权重恢复、学习率改大，在小循环里观察是否振荡。若出现 NaN，先看输入单位、损失范围和学习率。梯度为 None 时检查变量是否被追踪、是否提前转为 NumPy 数组，以及运算是否在 tape 内。

**延伸**　将目标改为 `2 × 次数 + 百字节数 + 1`，新增标量 bias，预测改为 `tf.matmul(x, w) + bias`。用 `tape.gradient(value, [w, bias])` 一次求两个梯度并更新。新增多组独立样本后再检验拟合。若训练真实模型，标签要独立测量，留出验证数据，避免把答案或未来数据直接塞进特征。

[安装方法](https://www.tensorflow.org/install/pip) · [张量指南](https://www.tensorflow.org/guide/tensor) · [自动微分](https://www.tensorflow.org/guide/autodiff)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0803"></a>

### 张量（Tensor）

把 x[:, :1] 改为 x[:, 0]，手算它与另一个形状为 [3,1] 的列相加会得到什么形状。

<details>
<summary>核对做法与结果</summary>

切片保留列轴时是 [3,1]，单索引变成 [3]。后者与 [3,1] 按广播会形成 [3,3]，损失仍可能是标量而含义已错。先在逐元素误差前断言预测和标签形状相同。

[回看讲解](#learn-d0803)

</details>

<a id="try-d0804"></a>

### TensorFlow

给生成标签的公式增加偏置 1，让 TensorFlow 同时训练权重和偏置。新输入 [2,3] 应趋向多少？

<details>
<summary>核对做法与结果</summary>

在 GradientTape 记录的算式中加入可训练 bias，分别取得并更新两个梯度。目标为 2×2+3+1=8。重新制定收敛阈值和测试步数，检查损失趋势。合成标签的拟合不能证明真实预测能力。

[回看讲解](#learn-d0804)

</details>

---

[← 上一章](../04-spark/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-05)
