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
