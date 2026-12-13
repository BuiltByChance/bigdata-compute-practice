# Google 文件系统 GFS，读 7 个字节为什么可能访问两个块

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-models/README.md)　·　[独立练习](../practice/01-models/README.md#try-d0701)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[Python 按行读日志、拆列和求和](basics/py-table.md)　·　[单位、百分比、速率与分位数](basics/numbers.md)

分析网站一天的访问日志。文件很大，一台机器的硬盘装不下，大量任务还想同时读不同片段。程序希望继续说「从文件第几个位置开始读多少」，而不用自己记住每一段在哪台机器。Google 的原始 GFS 论文描述了针对这类大文件、顺序访问和追加工作负载设计的一套分布式文件系统。

本篇依据公开论文做缩小的计算实验。可以运行下面的 Python 模型验证区间计算。模型没有执行 Google 内部系统，也没有模拟网络、选主或真正的副本恢复。

## 第一件事，把偏移量翻译成块号

偏移量表示从文件开头跳过的字节数。偏移 0 对应第一个字节。一个字节可以装一个示例里的 ASCII 英文字母。中文使用 UTF-8 时，一个汉字可能占多个字节，请勿直接用肉眼看到的字符数代替字节偏移。

原论文写的块大小是 64 MB。配套模型按 `64 * 1024 * 1024` 字节，即 64 MiB 设置默认值。先把练习缩成每块 8 字节。假设文件内容为 `ABCDEFGHIJKLMNOP`。

| 块号 | 文件偏移 | 内容 | 块内偏移从哪到哪 |
| --- | --- | --- | --- |
| 0 | 0 到 7 | ABCDEFGH | 0 到 7 |
| 1 | 8 到 15 | IJKLMNOP | 0 到 7 |

要从偏移 6 读 7 个字节，就是区间 `[6,13)`。先读块 0 里的 G、H，再从块 1 开头读 I、J、K、L、M。合起来是 GHIJKLM。

## 自己写出每一段请求

建立 `read_parts.py`，在本目录运行 `python read_parts.py`。

```python
data = b"ABCDEFGHIJKLMNOP"
blocks = [data[:8], data[8:]]
offset = 6
left = 7
result = b""
while left > 0:
    number, inner = divmod(offset, 8)
    count = min(left, 8 - inner)
    piece = blocks[number][inner:inner + count]
    print(number, inner, count, piece)
    result += piece
    offset += count
    left -= count
print(result)
```

`b"..."` 表示字节串。前两段切片以位置 8 为界把文件分开。`left` 表示还有多少字节没读。while 每轮开始先看是否仍然大于 0。

- `divmod(6,8)` 同时算整数商与余数，得到块号 0 和块内位置 6。`min(7, 8 - 6)` 从还想读的长度和本块剩余空间里选较小值，所以第一段只读 2。
- `blocks[number]` 先找哪一块，再用第二对方括号切出从 inner 开始、到 inner + count 之前的字节。`result += piece` 把新内容拼到后面，offset 前进 2，left 减少 2。
- 第二轮 offset 为 8，商 1、余数 0。剩 5 字节，一次取完，结果是 `b'GHIJKLM'`。这个最小例子只处理已知位于样本以内的区间。

配套 models.py 将这套计算写成函数。遇到 `yield slot, pos, n` 时先交出一个三元组，再取下一项时从函数暂停之处继续。`list(blocks(...))` 把各次产生的三元组收集起来，正是 `[(0,6,2), (1,0,5)]`。

## 第二件事，谁告诉你哪台机器有这个块

在原始 GFS 中，客户端先用文件名与块号向 master 查询。master 管理文件名、文件对应哪些块以及副本位置等元信息。客户端得到块句柄和可用副本的位置。句柄是一段能识别这个块的编号。真正装着内容的机器称为 chunkserver。客户端向合适的 chunkserver 请求块内那段数据，常用的位置还可以暂时缓存。

如果副本失效，可能要改读其他有效副本并刷新位置。多个副本让一个块有多份拷贝，不意味着一个读取任务要把同一段重复拼好几次。写入还需要协调先后和版本，原设计通过租约指定一段时间内负责安排修改顺序的主副本。一次记录追加若结果不明而重试，可能出现重复数据，因此读取方也要考虑如何识别业务记录。

<details>
<summary>手算后验证　分别从偏移 7 读 1 字节、从偏移 7 读 2 字节、从偏移 8 读 0 字节。</summary>

第一个只读块 0 的 H。第二个要取块 0 里的 H 和块 1 里的 I。第三个初始 left 就为 0，循环一次都不进入。再想一想，若样本只有 16 字节却要求读到第 20 字节，应该另行处理文件末尾。文件系统要把真实可用范围也考虑进去。

</details>

[Google Research 论文入口](https://research.google/pubs/the-google-file-system/)　·　[原论文第 2、3 节](https://storage.googleapis.com/gweb-research2023-media/pubtools/4446.pdf)

## 换个情况，自己判断

按缩小模型每块 8 字节，块号从 0 起。从文件偏移 7 读取 4 个字节，文件足够长。要读哪几块？

- **A**　全在块 1，因为偏移 7 是下一块的起点
- **B**　块 0 末尾 1 字节，块 1 开头 3 字节
- **C**　全在块 0，因为只读 4 字节，小于块大小

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 要读偏移 7、8、9、10。第一块只覆盖 0 到 7，所以跨过一次边界。

**如果你选了 A**　按零起算时，第 8 个字节的偏移是 7，下一块从偏移 8 开始。

**如果你选了 C**　读取长度小也可能跨块。还要看起点离当前块末尾多远。

</details>

---

**继续动手**　[读日志文件和查某个人的历史，各需要什么索引](../practice/01-models/README.md)　·　[独立完成一道变式](../practice/01-models/README.md#try-d0701)

**原始资料**　[Google Research](https://research.google/pubs/the-google-file-system/)

[专题目录](README.md)　·　[Google Bigtable →](bigtable.md)
