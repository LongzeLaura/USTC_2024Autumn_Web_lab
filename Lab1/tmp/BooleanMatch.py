# 所有的输入表达式都经过了预处理，确保运算符周围包含完整的括号（最大的表达式外面也有），例如((((bcd AND (NOT efg)) OR (NOT kkk)) OR jhj) OR iji)
# 词项的倒排索引表格式为 "词项": [文档ID]，其中的文档ID已经排好升序，字典中文档ID列表短的排在前面。

# 在检索时，应该先处理字典中排在前面的词项（文档ID列表短）再处理排在后面的词项（文档ID列表长）
#       保守估计出每个OR操作后的结果大小（考虑x+y的最坏情况），最后按结果从小到大的顺序执行AND（因为OR操作只需要一边为真结果就为真）

# 注意结合倒排索引表的跳表指针来加速对比

from expr_pre import expr_pre


class BooleanMatch:
    def __init__(self, inverted_index):
        """
        @brief 初始化布尔检索类
        @param inverted_index: 倒排索引表，格式为 {"词项": [[文档ID], [跳表索引]]}
        """
        self.inverted_index = inverted_index
        # 初始化时直接存储所有文档的ID，便于后续的NOT操作
        self.all_docs = set(
            doc_id
            for doc_list in self.inverted_index.values()
            for doc_id in doc_list[0]
        )

    def evaluate_expression(self, expression):
        """
        @brief 评估布尔表达式
        @param expression: 布尔表达式字符串
        @return: 评估结果列表，包括满足表达式的文档ID列表和不存在于文档中的词项列表
        """
        expr = expr_pre()
        ret = []
        formatted_expr = expr.expr_preprocessing(expression)
        ret.append(self.evaluate_nested_expression(formatted_expr))

        # 额外检查
        tokens = expr.get_tokens(expression)
        ret.append(self.check_unknown_terms(tokens))

        return ret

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
        @return: 满足表达式的文档ID列表
        """
        if isinstance(tokens, list):  # 是列表才处理
            if len(tokens) == 1:  # 只有一个元素，这是第一步解析
                return self.evaluate_nested_expression(tokens[0])
            elif "NOT" in tokens:
                idx = tokens.index("NOT")
                tokens[idx] = self.not_operation(
                    self.evaluate_nested_expression(tokens[idx + 1])
                )
                del tokens[idx + 1]
            while "AND" in tokens or "OR" in tokens:
                if "AND" in tokens:
                    idx = tokens.index("AND")
                    tokens[idx - 1] = self.and_operation(
                        self.evaluate_nested_expression(tokens[idx - 1]),
                        self.evaluate_nested_expression(tokens[idx + 1]),
                    )
                    del tokens[idx : idx + 2]
                elif "OR" in tokens:
                    idx = tokens.index("OR")
                    tokens[idx - 1] = self.or_operation(
                        self.evaluate_nested_expression(tokens[idx - 1]),
                        self.evaluate_nested_expression(tokens[idx + 1]),
                    )
                    del tokens[idx : idx + 2]
            return tokens[0]
        else:
            return self.inverted_index.get(tokens, [[]])[0]

    def and_operation(self, list1, list2):
        """
        @brief 处理 AND 运算符
        @param list1: 文档ID列表1
        @param list2: 文档ID列表2
        @return: AND 运算后的文档ID列表
        """
        return sorted(set(list1) & set(list2))

    def or_operation(self, list1, list2):
        """
        @brief 处理 OR 运算符
        @param list1: 文档ID列表1
        @param list2: 文档ID列表2
        @return: OR 运算后的文档ID列表
        """
        return sorted(set(list1) | set(list2))

    def not_operation(self, list1):
        """
        @brief 处理 NOT 运算符
        @param list1: 文档ID列表
        @return: NOT 运算后的文档ID列表
        """
        return sorted(self.all_docs - set(list1))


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
    boolean_retrieval = BooleanMatch(origin_index)

    # 示例表达式
    expression = "((((bcd AND (NOT 科幻)) OR (NOT 科幻)) OR jhj) OR iji)"  # [['科幻', 'AND', ['NOT', '传记']], 'OR', [['NOT', '情感'], 'AND', ['NOT', '传说中的村上']]]
    ret = boolean_retrieval.evaluate_expression(expression)

    print(ret)
