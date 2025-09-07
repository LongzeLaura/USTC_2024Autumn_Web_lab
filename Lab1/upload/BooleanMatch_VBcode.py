# 词项的倒排索引表格式为 "词项": [文档ID]，其中的文档ID已经排好升序，字典中文档ID列表短的排在前面。

# 在检索时，应该先处理字典中排在前面的词项（文档ID列表短）再处理排在后面的词项（文档ID列表长）
#       保守估计出每个OR操作后的结果大小（考虑x+y的最坏情况），最后按结果从小到大的顺序执行AND（因为OR操作只需要一边为真结果就为真）

# 注意结合倒排索引表的跳表指针来加速对比


from expr_pre import expr_pre


class BooleanMatch_VBcode:
    def __init__(self, inverted_index, id_list):
        """
        @brief 初始化布尔检索类
        @param inverted_index: 倒排索引表，格式为 {"词项": [[文档ID], [跳表索引]]}
        """
        # 将所有的doc_list转换为集合
        self.inverted_index = inverted_index
        # 初始化时直接存储所有文档的ID，便于后续的NOT操作
        self.id_list_str = [str(i) for i in id_list]
        self.all_docs = set(
            self.id_list_str
        )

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
            item = self.inverted_index.get(tokens, set())
            # tokens是集合类型，说明是之前的计算结果，直接返回
            if isinstance(item, set):
                return item
            # tokens是倒排索引表项，进行解压后返回
            else:
                return self.VBcode2idstr(item)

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
    
    def VBcode2idstr(self, VBcode):
        """
        @brief 将VBcode转换为文档ID字符串，并返回集合形式的文档ID字符串数组
        @param VBcode: VBcode字符串
        @return: 文档ID字符串
        """
        idstr = []
        i = 0
        num = 0
        base = 0
        while i < len(VBcode):
            if(VBcode[i] & 0x80):
                num = num * 128 + (VBcode[i] & 0x7F)
                i += 1
                break
            num = num * 128 + (VBcode[i] & 0x7F)
            i += 1
        idstr.append(str(num))
        base = num
        while i < len(VBcode):
            num = 0
            while i < len(VBcode):
                if(VBcode[i] & 0x80):
                    num = num * 128 + (VBcode[i] & 0x7F)
                    i += 1
                    break
                num = num * 128 + (VBcode[i] & 0x7F)
                i += 1
            base += num
            idstr.append(str(base))
        return set(idstr)
        
    # def and_operation(self, list1, list2):
    #    """
    #    @brief 处理 AND 运算符
    #    @param list1: 嵌套的文档ID列表1
    #    @param list2: 嵌套的文档ID列表2
    #    @return: AND 运算后的嵌套文档ID列表
    #             继续返回嵌套是为了保持与输入格式的一致性，
    #             后面的运算符处理的时候也可以直接使用这个结果，
    #             只有最底层运算符处理的时候才会用到跳表指针，
    #             上层运算符检测到空指针列表就不会用到跳表指针，
    #             实际上也用不了，
    #             并且重新建跳表指针引入的开销很没有必要
    #    """
    #    res = []  # 存储 AND 运算后的文档ID结果


#
#    # 解包输入的嵌套列表
#    values1, skip_list1 = list1
#    values2, skip_list2 = list2
#
#    i, j = 0, 0  # 初始化两个列表的索引
#    while i < len(values1) and j < len(values2):  # 遍历两个列表
#        if values1[i] == values2[j]:  # 如果两个列表的当前元素相等
#            res.append(values1[i])  # 将该元素添加到结果列表中
#            i += 1  # 移动第一个列表的索引
#            j += 1  # 移动第二个列表的索引
#        elif (
#            values1[i] < values2[j]
#        ):  # 如果第一个列表的当前元素小于第二个列表的当前元素
#            if i in skip_list1:  # 检查当前索引是否在第一个列表的跳表索引中
#                # 循环跳动索引直到当前值大于等于另一个列表的当前值
#                while i in skip_list1 and values1[i] < values2[j]:
#                    prev_i = i  # 记录上一个跳表索引的位置
#                    next_index = skip_list1.index(i) + 1
#                    if next_index < len(skip_list1):
#                        i = skip_list1[next_index]  # 使用跳表索引加速移动
#                    else:
#                        break
#                i = prev_i  # 恢复到上一个跳表索引的位置
#            else:
#                i += 1  # 否则，正常移动索引
#        else:  # 如果第一个列表的当前元素大于第二个列表的当前元素
#            if j in skip_list2:  # 检查当前索引是否在第二个列表的跳表索引中
#                # 循环跳动索引直到当前值大于等于另一个列表的当前值
#                while j in skip_list2 and values2[j] < values1[i]:
#                    prev_j = j  # 记录上一个跳表索引的位置
#                    next_index = skip_list2.index(j) + 1
#                    if next_index < len(skip_list2):
#                        j = skip_list2[next_index]  # 使用跳表索引加速移动
#                    else:
#                        break
#                j = prev_j  # 恢复到上一个跳表索引的位置
#            else:
#                j += 1  # 否则，正常移动索引
#
#    return [res, []]  # 返回 AND 运算后的结果
#
# def or_operation(self, list1, list2):
#    """
#    @brief 处理 OR 运算符
#    @param list1: 嵌套的文档ID列表1
#    @param list2: 嵌套的文档ID列表2
#    @return: OR 运算后的嵌套文档ID列表
#    """
#    result_values = []  # 存储 OR 运算后的文档ID结果
#
#    # 解包输入的嵌套列表
#    values1, _ = list1
#    values2, _ = list2
#
#    i, j = 0, 0  # 初始化两个列表的索引
#    while i < len(values1) and j < len(values2):  # 遍历两个列表
#        if values1[i] == values2[j]:  # 如果两个列表的当前元素相等
#            result_values.append(values1[i])  # 将该元素添加到结果列表中
#            i += 1  # 移动第一个列表的索引
#            j += 1  # 移动第二个列表的索引
#        elif (
#            values1[i] < values2[j]
#        ):  # 如果第一个列表的当前元素小于第二个列表的当前元素
#            result_values.append(
#                values1[i]
#            )  # 将第一个列表的当前元素添加到结果列表中
#            i += 1  # 移动第一个列表的索引
#        else:  # 如果第一个列表的当前元素大于第二个列表的当前元素
#            result_values.append(
#                values2[j]
#            )  # 将第二个列表的当前元素添加到结果列表中
#            j += 1  # 移动第二个列表的索引
#
#    while i < len(values1):  # 将第一个列表剩余的元素添加到结果列表中
#        result_values.append(values1[i])
#        i += 1
#
#    while j < len(values2):  # 将第二个列表剩余的元素添加到结果列表中
#        result_values.append(values2[j])
#        j += 1
#
#    return [result_values, []]  # 返回 OR 运算后的结果
#
# def not_operation(self, list1):
#    """
#    @brief 处理 NOT 运算符
#    @param list1: 嵌套的文档ID列表
#    @return: NOT 运算后的嵌套文档ID列表
#    """
#    result_values = []  # 存储 NOT 运算后的文档ID结果
#    values1 = list1[0]  # 获取输入列表中的文档ID列表
#
#    # 遍历 self.all_docs 中的每个值
#    for doc in self.all_docs:
#        if doc not in values1:  # 如果 doc 不在 values1 中
#            result_values.append(doc)  # 将 doc 添加到结果列表中
#
#    result_values.sort()  # 对结果列表进行排序
#    return [result_values, []]  # 返回 NOT 运算后的结果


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
    boolean_retrieval = BooleanMatch_VBcode(origin_index)

    # 示例表达式
    expression = "bcd AND NOT 科幻 OR NOT 科幻 OR jhj OR iji"  # [['科幻', 'AND', ['NOT', '传记']], 'OR', [['NOT', '情感'], 'AND', ['NOT', '传说中的村上']]]
    from time import time

    time1 = time()
    ret = boolean_retrieval.evaluate_expression(expression)
    time2 = (time() - time1) * 1000_000_000
    print(f"{time2:.0f} ms")
    print(ret)
