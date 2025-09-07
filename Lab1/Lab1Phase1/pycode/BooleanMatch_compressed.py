# 词项的倒排索引表格式为 "词项": [文档ID]，其中的文档ID已经排好升序，字典中文档ID列表短的排在前面。

# 在检索时，应该先处理字典中排在前面的词项（文档ID列表短）再处理排在后面的词项（文档ID列表长）
#       保守估计出每个OR操作后的结果大小（考虑x+y的最坏情况），最后按结果从小到大的顺序执行AND（因为OR操作只需要一边为真结果就为真）

# 注意结合倒排索引表的跳表指针来加速对比


from expr_pre import expr_pre


class BooleanMatch_compressed:
    def __init__(self, inverted_index, id_list):
        """
        @brief 初始化布尔检索类
        @param inverted_index: 倒排索引表，格式为 {"词项": [[文档ID], [跳表索引]]}
        @param id_list: 所有文档的ID列表
        """
        self.inverted_index = {}
        # 若为False，则表示该词项的文档ID列表未压缩，将其转化为集合；否则为True，表示已压缩，待查到此项时再解压
        for term in inverted_index.items():
            i = iter(term[1])
            if False == term[1][next(i)]:
                self.inverted_index[term[0]] = (False,set(term[1][next(i)]))
            else:
                self.inverted_index[term[0]] = (True, term[1][next(i)])
        # 将所有的doc_list转换为集合，，便于后续的NOT操作
        self.id_list_str = [str(i) for i in id_list]
        self.all_docs = set(
            self.id_list_str
        )
        # print(self.inverted_index.get("0000"))
        # i = iter(self.inverted_index.get("0000"))
        # print(self.inverted_index.get("0000")[next(i)])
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

    def check_unknown_terms(self, tokens):
        """
        @brief 检查tokens列表中是否有不存在于文档中的词项（AND、OR、NOT除外）
        @param tokens: 表达式的词项列表
        @return: 不存在于文档中的词项列表
        """
        unknown_terms = []
        for token in tokens:
            if isinstance(token, list):
                unknown_terms.extend(self.check_unknown_terms(token))
            elif token not in self.inverted_index and token not in {
                "AND",
                "OR",
                "NOT",
                "(",
                ")",
            }:
                unknown_terms.append(token)
        return unknown_terms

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
            # tokens是词项，直接返回文档ID集合
            item = self.inverted_index.get(tokens, set())
            # 若item是set类型，说明是存放的前项计算结果，直接返回
            if isinstance(item, set):
                return item
            # 若item是元组类型，继续判断该倒排表项是否压缩
            else:
                # 若item[0]为False，说明未压缩，直接返回
                if item[0] == False:
                    return item[1]
                # 若item[0]为True，说明已压缩，解压后返回
                else:
                    return self.binarystr2idstr(item[1])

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
    def binarystr2idstr(self, binary_str):
        """
        @brief 解压，将二进制字符串转换为文档ID字符串数组，并转化为集合
        @param binary_str: 二进制字符串
        @return: 集合类型的文档ID字符串
        """
        id_str_arr = []
        for i in range(0, len(binary_str)):
            abyte = binary_str[i]
            for j in range(0, 8):
                if abyte%2 == 1:
                    id_str_arr.append(self.id_list_str[i*8+7-j])
                abyte = abyte >> 1
        return set(id_str_arr)

 

if "__main__" == __name__:

    origin_index = {
        "tonylist": [
            [
                "1",
                "2",
                "3",
                "4",
                "5",
                "6",
                "7",
                "8",
            ],
            [4, 7],
        ],
        "科幻": [
            [
                "2",
                "4",
                "6",
                "8",
                "10",
                "12",
                "14",
                "16",
            ],
            [5],
        ],
    }

    # 创建布尔检索实例
    boolean_retrieval = BooleanMatch_compressed(origin_index)

    # 示例表达式
    expression = "bcd AND NOT 科幻 OR NOT 科幻 OR jhj OR iji"  # [['科幻', 'AND', ['NOT', '传记']], 'OR', [['NOT', '情感'], 'AND', ['NOT', '传说中的村上']]]
    from time import time

    time1 = time()
    ret = boolean_retrieval.evaluate_expression(expression)
    time2 = (time() - time1) * 1000_000_000
    print(f"{time2:.0f} ms")
    print(ret)
