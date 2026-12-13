# 在 Bash 中读懂美元符号、引号、重定向和管道

[← 上一篇](java.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[去本专题的逐篇讲解](../README.md)

[先猜结果，再一步步核对](../walk.md#walk-quotes)

很多 Linux 实验在启动程序以前，会出现几行 `export`、`"$HOME/..."` 或 `$(...)`。它们由命令解释器 Bash 先处理，处理完才轮到后面的程序拿到参数。理解「这一行交给哪个程序」「它最后收到几个参数」，长命令就能拆开读。

本课的代码用 Bash。在 Linux 或已安装的 Git Bash 里，先进入一个自己创建的**空白练习目录**。PowerShell 有自己的语法，不能把这里的整段直接粘过去。只想试这些基本写法可以用 Git Bash，后续启动 Linux 内核、容器、Hadoop 等仍需对应的真实运行环境。

## 变量是名字，美元符号取出值

```bash
title="Blue Sea"
printf '<%s>\n' "$title"
printf '<%s>\n' $title
printf '<%s>\n' '$title'
```

第一行给变量赋值，等号两侧没有空格。printf 是按格式打印。`%s` 放一个字符串，`\n` 表示换行。尖括号在单引号内只是装饰，帮你看清每个值的边界。

- `"$title"` 在双引号中取变量，得到一个完整参数，显示 `<Blue Sea>`。
- 这次故意去掉引号，空格会令它在普通的单词拆分规则下成为两个参数，因此两行分别是 `<Blue>`、`<Sea>`。还可能发生文件名展开。用文件路径时尤其应保留引号。
- `'$title'` 被单引号保护，不展开变量，显示原样的 `<$title>`。

```bash
here="$(pwd)"
printf 'folder=%s\n' "$here"
export LAB_NAME="shelf"
bash -c 'printf "from child=%s\n" "$LAB_NAME"'
```

`$(pwd)` 先运行 pwd，把它的输出作为字符串填到这一处。`export` 让后来启动的子进程也能读到变量。最后一行再启动一个 Bash，`-c` 后面给它一段命令文字。外层单引号防止当前 Bash 提前把子程序要用的变量替换掉。新开一个无关的终端不会自动继承这次的临时设置。

## 把输出写到文件，再交给另一个程序

先确认当前是空白练习目录。第一行会创建或替换名为 sample.txt 的文件。

```bash
printf 'bob\nalice\nalice\n' > sample.txt
cat sample.txt
sort < sample.txt
sort < sample.txt | uniq -c
```

`>` 把正常输出送到文件，已有同名文件时会覆盖。`>>` 才是追加。`cat` 把文件内容写回屏幕。`<` 把右侧文件作为输入交给左侧命令。`sort` 会输出排好序的行，原文件没有改变。`|` 让左边程序的输出直接成为右边程序的输入。`uniq -c` 数连续相同的行，这次得到 alice 两次，bob 一次。

正常数据、诊断错误可以分别流向不同位置。`2>` 指把标准错误流送到文件。`2>&1` 让错误流去和当时标准输出同一个地方。阅读脚本时先找日志被送去了哪里，再判断为什么屏幕上没看见错误。

## 读懂成功、失败和长命令

```bash
test -f sample.txt && printf 'present\n'
test -f missing-example.txt
printf 'status=%s\n' "$?"
printf '%s\n' \
  "one argument" \
  "another argument"
```

`test -f` 判断目标是不是普通文件。`&&` 表示左侧成功才执行右侧，`||` 表示左侧失败才执行右侧。`$?` 给出上一条命令的退出码，通常 0 表示成功，非零含义由程序约定。这里找不到第二个文件，得到 1。执行别的命令后再看就可能读到新命令的返回值。

行尾的反斜杠紧跟换行时表示下一行接着写，反斜杠后不要有多余空格。最后三行实际是一个 printf 命令，打印两行。遇到脚本头的 `set -euo pipefail`，可先记住三件事。很多未被条件处理的失败会使脚本中止，读取未设置变量可能报错，管道中有命令失败也会反映到整个管道的状态。具体仍有条件判断等例外。

## 把重复命令收进函数

```bash
show_args() {
  printf '[%s]\n' "$@"
}
show_args "Blue Sea" 17
```

函数体在大括号之间，定义时暂时不执行。调用时接收两个参数。`"$@"` 按原来各自的边界把参数交给 printf，得到 `[Blue Sea]` 和 `[17]`。后面看到给 kubectl 等程序加一层函数，也是在固定一些公共参数后把其余参数原样继续传下去。

<details>
<summary>自己检查　手头有一个路径叫 My Lab。直接写 cd $folder 出现多个参数，先查什么？</summary>

用 `printf '<%s>\n' "$folder"` 看变量里保存的完整路径，确认设置了且指向自己准备的目录。再用 `cd "$folder"`。不要把路径两边的双引号当作变量内容的一部分，也不要只靠换成没有空格的路径来掩盖错误。

</details>

[Bash 的引号](https://www.gnu.org/software/bash/manual/html_node/Quoting.html)　·　[变量展开](https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html)　·　[重定向](https://www.gnu.org/software/bash/manual/bash.html#Redirections)　·　[管道](https://www.gnu.org/software/bash/manual/bash.html#Pipelines)

---

[先猜结果，再一步步核对](../walk.md#walk-quotes)　·　[← 上一篇](java.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[去本专题的逐篇讲解](../README.md)
