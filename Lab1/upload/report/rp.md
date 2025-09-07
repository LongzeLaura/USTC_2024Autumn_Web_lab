[TOC]

---




## 倒排索引表构建

由于我们小组将数据预处理与本部分分开分工，故此部分写了一个自动构建方法

`jsonIO`是自定义类，其同名方法允许读取预处理数据`json`文件与存储生成好的倒排索引表为`json`文件（格式为以文档 ID 列表和跳表指针列表组成的嵌套列表为值的字典`{"词项": [[文档ID], [跳表指针]]}`），同时还提供了`CALLED`模式允许直接返回与`STJON`内容相同的数据（而不必再进行文件 `IO`）

```py
def __init__(self, LDJSON=1, STJSON=2, CALLED=3):
    self.LDJSON = LDJSON  # load
    self.STJSON = STJSON  # store
    self.CALLED = CALLED  # called
def jsonIO(self, mode=0, inputfile=None, output_file=None, outdata=None)
```

### 构建方法

主要就是遍历所有的文档 id 与其词项列表，构建以词项为`key`的字典，随后对这个字典中的`value`（即文档`id`列表）构建跳表索引，最后存储回`json`文件中

在类被实例化时，首先配置基本的属性。
此外，由于一个词项可能同时在多个文档中同时出现，且一个文档中也可能存在多个相同的词项（这是假设），为方便处理，这里采用了集合作为数据结构来辅助去重

```py
class IITGen:
    """
    @brief IITGen 类用于构建和管理倒排索引表
    """
    def __init__(self):
        """
        @brief 初始化 IITGen 类
        """
        self.inverted_index = defaultdict(set)  # 使用 set 以避免重复
        self.LDJSON = 1
        self.STJSON = 2
        self.CALLED = 3
        self.jsonIO = jsonIO(self.LDJSON, self.STJSON, self.CALLED).jsonIO
```

之后，为了提高代码的可移植性等性质（虽然说不太有必要），这里为几个方法都增加了调用模式，处在调用模式时会尽量减少`file IO`，下同

这个方法实际上是一个封装方法，其先调用`build_idx`暴力构建倒排索引表，接着再借助一个外部方法针对上一步返回的倒排索引表构建对应的跳表指针

```py
    def build_idx_with_skip_list(
        self, input_file, output_file, final_output_file, exists_mode=False
    ):
        """
        @brief 构建带跳表的倒排索引表
        @param input_file: 输入文件路径
        @param output_file: 中间输出文件路径
        @param final_output_file: 最终输出文件路径
        @param exists_mode: 是否已存在无跳表的倒排索引表
        """
        if not exists_mode:
            # 构建初始倒排索引表
            inverted_idx_list = self.build_idx(input_file, output_file, True)
        else:
            # 读取构造好的倒排索引表文件
            inverted_idx_list = self.jsonIO(self.LDJSON, output_file)

        # 构建跳表
        clu_obj = Cluster()
        for key, value in inverted_idx_list.items():
            inverted_idx_list[key] = [
                value,
                clu_obj.cluster_and_build_skip_list(list(map(int, value))),
            ]

        # 将结果存储回 JSON 文件
        self.jsonIO(self.STJSON, None, final_output_file, inverted_idx_list)
```

这是实际工作的方法，由于必须访问所有的数据才能构建好它们的索引表，于是这里就直接暴力搜索了，最后再排序并返回/存储

同时由于采用的数据结构是集合，所以不需要在构建的时候手动去重

```py
    def build_idx(self, input_file, output_file, called_mode=False):
        """
        @brief 构建倒排索引表
        @param input_file: 输入文件路径
        @param output_file: 输出文件路径
        @param called_mode: 是否返回构建的倒排索引表
        """
        input_file, output_file = os.path.abspath(input_file), os.path.abspath(
            output_file
        )
        data = self.jsonIO(self.LDJSON, input_file)

        # 遍历数据并构建倒排索引表
        for doc_id, terms in data.items():
            for term in terms:
                self.inverted_index[term].add(doc_id)  # 添加文章 ID

        # 将 set 转换为 list 并对文章 ID 排升序
        inverted_idx_list = {
            term: sorted(list(doc_ids)) for term, doc_ids in self.inverted_index.items()
        }

        if not called_mode:
            # 将结果存储回 JSON 文件
            self.jsonIO(self.STJSON, None, output_file, inverted_idx_list)
        else:
            return self.jsonIO(self.CALLED, None, None, inverted_idx_list)
```

### 跳表指针构建方法

这里考虑过定长索引和随机索引，但两者都有点太随缘了

经过好多好多次迭代之后，确定为以下的形式：

- 首先对数据规模进行判断
  - 长度太短（定为`30`）的直接返回空列表
  - 合适的（定为`60`以上）进行正常划分
  - 不上不下的进行特殊处理
- 正常情况下，首先根据最高三位进行初步划分，完全相同的作为一个“类”
  - 在以每个类的起始位置作为整个类的索引
    - 之所以采用三位，是本次的数据集在只采用前两位进行划分的时候效果非常不好
    - 印象中索引的值能从`19`跳到`400`
    - 由于这次没有做多层跳表，所以还是尽量保持均匀一些
  - 其实可以循环调用、不断降低`mod`值来多次划分过大类的，原先也写了这样的方法，但是直接取最高`3`位的效果也不错
- 合并跳表
  - 经过上一步的划分，会得到非常多的零碎指针，此时就需要将其进行合并
  - 这里就会把步长过短的类合并起来，免得指针设置过于频繁

---

这里的思想主要出自于之前上操作系统课做实验时搓的那个由两个维护的动态内存分配器，思路有很多相通之处
![alt text](c3230d150d2582fd2287f6aadad76b77.png)
![alt text](c146ff667162b0c53f61aad290550d44.png)

---

这里首先对数据的规模进行判断，并根据不同规模进行不同的传参

```py
class Cluster:
    def __init__(self):
        """
        @brief 初始化 Cluster 类
        """
        self.LENGTH_THRESHOLD = 40  # 长类再划分列表阈值

    def cluster_and_build_skip_list(self, values):
        """
        @brief 根据输入的值列表进行聚类，并构建跳表指针
        @param values: 输入的值列表
        @return: 跳表指针列表
        """
        if len(values) < 30:
            return []
        elif len(values) > 60:
            skip_list = self.initial_partition(values)
            skip_list = self.merge_short_clusters(skip_list)
        else:
            skip_list = self.initial_partition(values, 100_000)
            skip_list = self.merge_short_clusters(skip_list, 5, True)
        return skip_list
```

初步划分还是比较简单的，遍历+判断即可

```py
def initial_partition(self, values, mod=1_000):
    """
    @brief 根据最高位进行初步划分
    @param values: 输入的值列表
    @return: 初步划分后的跳表指针列表
    """
    skip_list = []
    prev_highest_digit = -1  # 初始化前一个元素的最高位
    for idx, value in enumerate(values):  # 遍历所有值，同时使用enumerate获取索引
        current_highest_digit = value // mod  # 根据ID的分布取最高X位
        # 避免在刚开始就设置跳转点
        if prev_highest_digit == -1:
            prev_highest_digit = current_highest_digit

        if current_highest_digit != prev_highest_digit:
            skip_list.append(idx)  # 记录当前位置的索引
            prev_highest_digit = current_highest_digit
    return skip_list
```

对于合并算法，由于之前的划分可能导致出现非常小的类，从而使相邻两个极小类无法在一次合并中达到最小长度要求。于是这里在外层实现了一个封装方法，其会借助返回值循环调用工作方法，从而确保所有类都达到最小的长度要求

```py
    def merge_short_clusters(self, skip_list, short_threshold=20, mode=False):
        """
        @brief 合并短类的封装
        @param skip_list: 再划分后的跳表指针列表
        @param short_threshold: 短类的阈值
        @param mode: 当前数据规模是否过小
        @return: 修改后的跳表指针列表
        """
        if not skip_list:
            return skip_list

        remain = True
        while remain:
            skip_list, remain = self.merge_work(skip_list, short_threshold, mode)

        return skip_list
```

方便起见对`remain`采用了现在的实现方式，这样可以在尽量不改动代码结构的情况下实现上层的需求（而后果仅是上层多一次调用）

这里的逻辑也相对简单，对于每个类，首先计算其长度，如果过小则与其左右更小的类进行合并。

此外，如果数据规模本身就很小，则默认合并到左边，否则可能会出现以下情况

```
输入：  [34, 35, 37]      输出： [37]
```

这显然是不合适的，这种情况下输出`[34]`会比`[37]`更合适

```py
    def merge_work(self, skip_list, short_threshold=20, mode=False):
        """
        @brief 合并短类
        @param skip_list: 再划分后的跳表指针列表
        @param short_threshold: 短类的阈值
        @param mode: 当前数据规模是否过小
        @return: 修改后的跳表指针列表， 是否进行了合并操作
        """
        # 计算每个元素的长度
        lengths = [skip_list[0]] + [
            skip_list[i] - skip_list[i - 1] for i in range(1, len(skip_list))
        ]
        remain = False
        i = 1
        while i < len(lengths):
            if lengths[i] < short_threshold:
                if mode:
                    # 合并到左边，删除右边
                    skip_list.pop(i)
                    tmp = lengths.pop(i)
                    try:
                        lengths[i] += tmp
                    except:
                        pass
                elif i == len(lengths) - 1 or (
                    i > 0 and lengths[i - 1] <= lengths[i + 1]
                ):
                    # 合并到左边
                    skip_list.pop(i - 1)
                    lengths[i - 1] += lengths.pop(i)
                else:
                    # 合并到右边
                    skip_list.pop(i)
                    lengths[i] += lengths.pop(i)  # 先弹再加
                # 这里由于合并了，所以不需要i+1
                remain = True
            else:
                i += 1

        return skip_list, remain
```

## 布尔检索

### 表达式预处理

这一部分负责对输入的表达式进行预处理，使其规范化为嵌套列表的形式，简化后续检索处理的逻辑

**目标：**

- 首先对表达式进行预处理，检查每个应该有括号的地方是否都有括号，没有则加上
  - 例如 `bcd AND NOT efg OR NOT kkk OR jhj OR iji`
  - 应该变为 `((((bcd AND (NOT efg)) OR (NOT kkk)) OR jhj) OR iji)`
  - 最后返回`[[[['bcd', 'AND', ['NOT', 'efg']], 'OR', ['NOT', 'kkk']], 'OR', 'jhj'], 'OR', 'iji']`
- 如果已经有括号，则按照括号给定的次序进行处理，但如果括号没有包含全部的情况，仍应该补全括号
  - 例如 `(bcd AND ghj OR ok) AND (NOT NOT efg OR jhj)`
  - 应该变为 `(((bcd AND ghj) OR ok) AND (NOT((NOT efg)) OR jhj))`
  - 最后返回`[['bcd', 'OR', ['ghj', 'AND', 'ok']], 'AND', [['NOT', 'efg'], 'OR', 'jhj']]`

**算法思路：**

- 首先将字符串按正则表达式`\(|\)|\w+|AND|OR|NOT`拆分出所有的`token`
  - 拆分后首先检查拆分出的`tokens`中是否已经包含括号
  - 如果有，将每一对括号都作为一个独立的列表，括号中的内容作为新列表的值，可能出现嵌套列表
    - 毕竟用户至上，用户已经给出的条件还是需要优先满足的

```py
class expr_pre:

    def expr_preprocessing(self, expr, msg_mode=False):
        """
        @brief 处理布尔表达式，添加必要的括号以确保运算顺序正确。

        @param expr 布尔表达式字符串。
        @param msg_mode 是否为生成消息时调用.
        @return 格式化后的布尔表达式字符串。
        """
        # 拆分表达式并处理括号
        tokens = self.get_tokens(expr)
        nested_tokens = self.process_tokens(tokens)
        formatted_expr = self.format_expression(nested_tokens, msg_mode)
        return formatted_expr

    def get_tokens(self, expr):
        return re.findall(r"\(|\)|\w+|AND|OR|NOT", expr)

    def process_tokens(self, tokens):
        """
        @brief 处理表达式中的括号，生成嵌套列表结构。
        @param tokens 拆分后的表达式列表。
        @return 嵌套的表达式列表。
        """
        stack = []  # 用于存储当前的输出列表
        output = []  # 当前的输出列表
        for token in tokens:
            if token == "(":  # 遇到左括号时，保存当前的输出列表，并开始一个新的输出列表
                stack.append(output)
                output = []
            elif (
                token == ")"
            ):  # 遇到右括号时，将当前的输出列表作为一个整体添加到上一个输出列表中
                if stack:
                    last = stack.pop()
                    last.append(output)
                    output = last
            else:  # 其他情况直接添加到当前的输出列表中
                output.append(token)
        while stack:  # 处理未闭合的括号
            last = stack.pop()
            last.append(output)
            output = last
        return output
```

- 接着对经过预处理的嵌套列表从头开始扫描，代码按优先级顺序进行排布
  - 将每个列表里所有操作符的左右都变为两个操作数，每一层只允许保留一个操作符
  - 如果扫描到 `NOT`，检查 `NOT` 这一项的上一项是否有括号
    - 如果有，则将 `NOT` 这一项、上一项、后两项合并为一个列表
      - `(NOT xxx)`
      - 由于操作数可能仍旧为嵌套列表，所以这里将递归返回值作为嵌套列表的新值之一，下同
      - `tokens[idx] = ["NOT", self.format_expression(tokens[idx + 1])]`
    - 接着将原列表中的这四项删除并以这个新列表替代
    - 这里`NOT`必须放在前面处理，否则优先级顺序会出错
  - 如果扫描到 `AND` 或 `OR`，检查 `AND` 或 `OR` 这一项的上一项的上一项是否有括号
    - 如果有，则将 `AND` 或 `OR` 这一项、前两项、后两项合并为一个列表
    - 将原列表中的这五项删除并以这个新列表替代
- 这里的`msg_node`参数仅用于获取包含完整括号的字符串形式的查询条件，不属于数据预处理环节

```py
    def format_expression(self, tokens, msg_mode=False):
        """
        @brief 格式化嵌套列表结构的表达式，添加必要的括号。
        @param tokens 嵌套的表达式列表。
        @param msg_mode 是否为生成消息时调用。
        @return 格式化后的表达式字符串。
        """
        if isinstance(tokens, list):
            if len(tokens) == 1:
                return self.format_expression(tokens[0], msg_mode)
            # 处理 NOT 运算符
            while "NOT" in tokens:
                idx = tokens.index("NOT")
                # NOT 的位置用新的列表填充
                if msg_mode:
                    tokens[idx] = (
                        f"(NOT {self.format_expression(tokens[idx + 1], msg_mode)})"
                    )
                else:
                    tokens[idx] = ["NOT", self.format_expression(tokens[idx + 1])]
                # 删除多余的项
                del tokens[idx + 1]
            # 处理 AND 和 OR 运算符
            while "AND" in tokens or "OR" in tokens:
                for op in ["AND", "OR"]:
                    if op in tokens:
                        # 同理
                        idx = tokens.index(op)
                        left = self.format_expression(tokens[idx - 1], msg_mode)
                        right = self.format_expression(tokens[idx + 1], msg_mode)
                        tokens[idx - 1] = (
                            f"({left} {op} {right})" if msg_mode else [left, op, right]
                        )
                        del tokens[idx : idx + 2]
                        break
            return tokens[0]
        else:
            return tokens
```

### 布尔检索

这里同样采用集合操作（因此没有用上前面做好的跳表指针，主要是用起来跟集合实现相比感觉速度也一般，而且`C`风格的代码逻辑真不想多写了）

![alt text](<BooleanMatch.py - L1 - Visual Studio Code 2024_11_7 20_51_21.png>)

---

为了减少后续操作的次数，在启动时就首先将文档`ID`列表全部转化为集合，同时将所有的文档`ID`都加入同一个集合中（这样后续进行`NOT`操作时就很方便）

```py
class BooleanMatch:
    def __init__(self, inverted_index):
        """
        @brief 初始化布尔检索类
        @param inverted_index: 倒排索引表，格式为 {"词项": [[文档ID], [跳表索引]]}
        """
        # 将所有的doc_list转换为集合
        self.inverted_index = {
            term: set(doc_list[0]) for term, doc_list in inverted_index.items()
        }
        # 初始化时直接存储所有文档的ID，便于后续的NOT操作
        self.all_docs = set(
            doc_id for doc_list in self.inverted_index.values() for doc_id in doc_list
        )
    def and_op(self, set1, set2):
        """
        @brief 处理 AND 运算符
        @param set1: 嵌套的文档ID集合1
        @param set2: 嵌套的文档ID集合2
        @return: AND 运算后的文档ID集合
        """
        return set1 & set2

    def or_op(self, set1, set2):
        """
        @brief 处理 OR 运算符
        @param set1: 嵌套的文档ID集合1
        @param set2: 嵌套的文档ID集合2
        @return: OR 运算后的文档ID集合
        """
        return set1 | set2

    def not_op(self, set1):
        """
        @brief 处理 NOT 运算符
        @param set1: 嵌套的文档ID集合
        @return: NOT 运算后的嵌套文档ID集合
        """
        return self.all_docs - set1
```

操作简洁得一看就很舒爽.jpg

当有查询表达式传入时，本类的封装方法会首先对表达式进行预处理，随后对其进行递归评估，最后检查表达式中是否有数据库中不存在的词项（这一步非必要，仅构造消息使用，所以写的很暴力），并将结果返回给调用者

```py
    def evaluate_expression(self, expression):
        """
        @brief 评估布尔表达式
        @param expression: 布尔表达式字符串
        @return: 评估结果列表，包括满足表达式的文档ID列表和不存在于文档中的词项列表
        """
        expr = expr_pre()
        formatted_expr = expr.expr_preprocessing(expression)
        nested_result = self.evaluate_nested_expression(formatted_expr)

        # 提取文档ID集合
        doc_ids = nested_result

        # 获取不存在于文档中的词项列表
        tokens = expr.get_tokens(expression)
        unknown_terms = self.check_unknown_terms(tokens)

        return [doc_ids, unknown_terms]
```

这部分的代码实际上与预处理部分的递归逻辑非常类似，并且表达式经过预处理之后已经形成了嵌套列表的结构（确保每一个列表中只包含一个运算符与一个或两个操作数），于是每一层检测到运算符之后，只需要调用对应运算符的处理方法，并在传参里递归就好了，递归的过程中会自动处理更下一层

```py
    def evaluate_nested_expression(self, tokens):
        """
        @brief 递归地处理嵌套的表达式
        @param tokens: 嵌套的表达式列表
        @return: 满足表达式的文档ID集合
        """
        if isinstance(tokens, list):  # 是列表才处理
            if len(tokens) == 1:
                return self.evaluate_nested_expression(tokens[0])
            # 优先处理所有的NOT
            elif "NOT" in tokens:
                idx = tokens.index("NOT")
                # NOT的位置用计算结果填充
                tokens[idx] = self.not_op(
                    self.evaluate_nested_expression(tokens[idx + 1])
                )
                # 删除NOT后的词项
                del tokens[idx + 1]
            while "AND" in tokens or "OR" in tokens:
                if "AND" in tokens:
                    idx = tokens.index("AND")
                    # 第一个位置用计算结果填充
                    tokens[idx - 1] = self.and_op(
                        self.evaluate_nested_expression(tokens[idx - 1]),
                        self.evaluate_nested_expression(tokens[idx + 1]),
                    )
                    # 同样删除AND和后面的词项
                    del tokens[idx : idx + 2]
                elif "OR" in tokens:
                    idx = tokens.index("OR")
                    tokens[idx - 1] = self.or_op(
                        self.evaluate_nested_expression(tokens[idx - 1]),
                        self.evaluate_nested_expression(tokens[idx + 1]),
                    )
                    del tokens[idx : idx + 2]
            # 处理完所有AND和OR后，tokens中只剩下处理结果
            return tokens[0]
        else:
            return self.inverted_index.get(tokens, set())
```

最上面那个判断列表的逻辑和判断长度是否为一的逻辑是还没改`expr_pre`之前写的，当时预处理得到的嵌套列表结构类似`[[A AND B]]`，最外面会多一层，后来修正了，但是这里还能跑，就没改（改代码什么的不要啊，万一报错可能要修一个晚上）

### 其余可能优化

- 首先是“先估算每个`OR`的最坏情况，然后从小到大依次执行`AND`”，这个可以通过在预处理环节往每一层嵌套列表里增加一个元素来实现，同样可以递归。
  - 例如递归到最底层之后，将预估长度（`x+y`）填写到列表的第一个位置，`NOT`也一样
  - 随着递归的不断返回，更上一层的第一个位置也会被下一层的最坏情况填充
  - `[67, [7, [5, xx], AND, xx], AND, [60, [10, xx], OR, [50, NOT, xx]]]`
    - 检查到左右都是列表（不是列表的时候直接读`len(xx)`），读取各自第一位元素，对较小的一边优先进行递归
- 采用`AST`树的方式
  - 每一个操作数都是叶子结点、每一个运算符都是分支
  - 首先建树，接着每次遍历都估算并比较估算各个叶子节点的最坏情况，然后从小到大依次处理
    - 采用记忆，于是只有第一次遍历才需要遍历所有叶子，之后每一次只需要修改本次处理的叶子的最坏情况即可
  - 这种方法的实现应该也较为简单，不过一开始没想到，下意识就想到了最经常用到的栈式解决方案，直到编译原理的新实验发布了才想起来（这学期搓的编译器里面就经常用到这个）

### 性能测试

!!! Note

    实际检索可能更快一些，因为检索的计时包含了一部分消息构造的代码

对于查询条件

```
不是哥们 OR (自由 AND 情感) OR (电视剧 AND NOT 短片) OR (爱情片 AND 动作片)
AND (十分 OR 无聊) AND (香港 OR 珍藏) AND (经典 AND 中文) AND (国语 OR 付费)
AND (朣朦 OR 影像志) AND (内涵 AND NOT 俚语) AND (无厘 OR 椎名林檎)
AND (西雅图 OR 感情剧) AND (考古学 AND 陈小春) AND (消费主义 OR 巨人) AND (飞鸟集)
```

，连续进行`10000`次查询的总耗时基本稳定在`3.7`到`3.9`秒之间，并且能够检出非法输入

![alt text](c7763ae8996009847df1e5eb3e8e1676.png)

对条件

```
(自由 OR 情感) AND (电视剧 OR 短片) AND 爱情片 AND (NOT 十分 AND  NOT 无聊)
AND 香港 AND (珍藏 AND 经典) AND (中文 OR 国语)
```

连续进行`10000`次查询的总耗时也能稳定在`4.5`秒左右

![alt text](a41ce714eb303d6438c5d4e7b60be192.png)

对于全集运算的处理也尚能接受，例如对条件

```
NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们
 OR NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 OR NOT 不是哥们 AND
 NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 AND NOT 不是哥们 OR
 NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们
```

连续进行`10000`次查询的总耗时可以稳定在`19`秒（因为这个词项不存在于数据集中，执行`NOT`操作就相当于拿到文档 ID 的全集，上面的所有`AND`和`OR`都是在拿全集做运算）

![alt text](844e43461d2e34420db75ed2aaeb1b9f.png)

对于简单查询请求的处理情况也比较不错（这里都是连续查询`10000`次的总耗时）

<div style="display: flex; justify-content: space-around;">
  <div style="text-align: center;">
    <img src="9ba7bb021acf141f0a948a0053357d1b.png" alt="alt text">
    <h5>爱情片 AND 动作片</h5>
  </div>
  <div style="text-align: center;">
    <img src="0af9eaf1810469fe4400416366ea984d.png" alt="alt text">
    <h5>爱情片 OR 动作片</h5>
  </div>
</div>

### 词项处理顺序的影响

- 对于多重 `AND` 运算的查询，可以优先处理那些文档数较少的词项

  - 少量的文档会显著减少后续操作中需要处理的文档数量，从而降低整体计算复杂度
  - 例如`A AND B AND C`，如果`C`文档数最少，先处理`B AND C`的最坏情况为`2c`，而顺序处理的最坏情况为`b+c`

- 对于多重 `OR` 运算的查询，可以优先处理那些文档数较多的词项

  - 由于不同词项对应的文档很可能出现重叠，当存在大量重叠时，先从含文档数最大的词项开始处理可以显著减少其它诸如合并之类的操作（遍历是少不了的）

- 在包含 `NOT` 运算的查询中，可以先观察其外层，如果有`AND`运算则`NOT` 延后处理

  - 例如，查询 `A AND NOT B`，一种方法是先从全集中排除`B`（即先执行`NOT B`），再将庞大的集合与`A`执行`AND`；另一种方法是直接在`A`中减去`B`
    - 显然后者的运算量更小
  - 不过查询`A OR NOT B`时还是要用到`All - B`的，运算顺序影响不大

- 在预处理中，各词项按照文档列表的长度从短到长升序排列，同时各自的文档列表内部也按升序排列，这样在`C`风格的检索中就可以先从文档少的（顺序）或文档多的（逆序）词项开始查找，对检索效率也有一定提升

### 查询示例

这里提供一个检索封装参考，只需在实例化时传入倒排索引表路径，之后调用检索方法并传入表达式即可

```py
class search:
    """
    @brief 搜索类
            根据给定的倒排索引表数据和原始文档数据，执行查询表达式并返回结果
    """

    def __init__(self, inverted_index_name, origin_docs_name):
        """
        @brief 初始化 search 类

        @param inverted_index_name: 倒排索引文件的路径
        @param origin_docs_name: 原始预处理后文档文件的路径
        """
        self.LDJSON = 1
        self.STJSON = 2
        self.CALLED = 3
        self.jsonIO = jsonIO(self.LDJSON, self.STJSON, self.CALLED).jsonIO

        self.inverted_index = self.jsonIO(self.LDJSON, inverted_index_name)
        self.boolean_retrieval = BooleanMatch(self.inverted_index)
        self.origin_docs = self.jsonIO(self.LDJSON, origin_docs_name)

        self.cost = 0

    def search(self, expr, test_mode=False):
        """
        @brief 执行查询表达式

        @param expr: 查询表达式
        """
        if test_mode:
            for i in range(10000):
                cost = time()
                result, unknown_terms = self.boolean_retrieval.evaluate_expression(expr)
                self.cost += time() - cost
        else:
            self.cost = time()
            result, unknown_terms = self.boolean_retrieval.evaluate_expression(expr)
            self.cost = time() - self.cost
        expr_msg = expr_pre()
        print(f"对于您的查询请求：{expr_msg.expr_preprocessing(expr, True)}")
        self.msgGen(result, unknown_terms)

    def msgGen(self, result, unknown_terms):
        """
        @brief 生成并打印查询结果的消息

        @param result: 查询结果的文档ID列表
        @param unknown_terms: 查询表达式中预期之外的词项列表
        """
        if not result:
            print("未匹配到结果")
        else:
            result_list = sorted(list(result))
            for i in range(0, len(result_list), 5):
                print(" ".join(str(doc_id) for doc_id in result_list[i : i + 5]))
            print(f"共匹配到{len(result_list)}个结果，耗时{self.cost:.3f}秒")
        if unknown_terms:
            print("您提供了预期之外的输入：", unknown_terms)


if __name__ == "__main__":
    origin_docs = r"D:\Study_Work\Electronic_data\CS\AAAUniversity\Web\Lab\L1\dataset\filtered_movie_synonym.json"
    inverted_index = r"D:\Study_Work\Electronic_data\CS\AAAUniversity\Web\Lab\L1\dataset\movie_IIT.json"
    # expr = "不是哥们 OR (自由 AND 情感) OR (电视剧 AND NOT 短片) OR (爱情片 AND 动作片)
    #  AND (十分 OR 无聊) AND (香港 OR 珍藏) AND (经典 AND 中文) AND (国语 OR 付费) AND
    #  (朣朦 OR 影像志) AND (内涵 AND NOT 俚语) AND (无厘 OR 椎名林檎) AND (西雅图 OR 感情剧)
    #  AND (考古学 AND 陈小春) AND (消费主义 OR 巨人) AND (飞鸟集)"

    # search(inverted_index, origin_docs).search(expr, True)

    # expr = "爱情片 OR 动作片"
    # expr = "(自由 OR 情感) AND (电视剧 OR 短片) AND 爱情片 AND (NOT 十分 AND  NOT 无聊)
    #  AND 香港 AND (珍藏 AND 经典) AND (中文 OR 国语)"
    #expr = "NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们
    #  OR NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 OR NOT 不是哥们 AND
    #  NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 AND
    #  NOT 不是哥们 OR NOT 不是哥们"
    #search(inverted_index, origin_docs).search(expr, True)
```
