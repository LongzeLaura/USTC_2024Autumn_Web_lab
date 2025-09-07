# 首先对表达式进行预处理，检查每个应该有括号的地方是否都有括号，没有则加上
#         例如  bcd AND NOT efg OR NOT kkk OR jhj OR iji 应该变为 ((((bcd AND (NOT efg)) OR (NOT kkk)) OR jhj) OR iji)
# 如果已经有括号，则按照括号给定的次序进行处理，但如果括号没有包含全部的情况，仍应该补全括号
#         例如 (bcd AND ghj OR ok) AND (NOT NOT efg OR jhj) 应该变为 (((bcd AND ghj) OR ok) AND (NOT((NOT efg)) OR jhj))
# 首先将字符串按空格拆分（拆分后检查每一项中是否包含括号，如果有，将该项继续拆分（即拆成两项））
#     接着从头开始扫描，如果扫描到NOT，检查NOT这一项的上一项是否有括号，如果有，则将NOT这一项、上一项、后两项合并为一个列表，将原列表中的这四项删除并以这个新列表替代
#                      如果扫描到AND或OR，检查AND或OR这一项的上一项的上一项是否有括号，如果有，则将AND或OR这一项、前两项、后两项合并为一个列表，将原列表中的这五项删除并以这个新列表替代
# 最后返回嵌套列表


import re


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


if __name__ == "__main__":
    expr = expr_pre()
    # 示例
    expr1 = "bcd AND NOT efg OR NOT kkk OR jhj OR iji"
    formatted_expr1 = expr.expr_preprocessing(expr1)
    print(
        formatted_expr1
    )  # 成功输出: '[[[['bcd', 'AND', ['NOT', 'efg']], 'OR', ['NOT', 'kkk']], 'OR', 'jhj'], 'OR', 'iji']'

    expr2 = "(bcd OR ghj AND ok) AND (NOT efg OR jhj)"
    formatted_expr2 = expr.expr_preprocessing(expr2)
    print(
        formatted_expr2
    )  # 成功输出: '[['bcd', 'OR', ['ghj', 'AND', 'ok']], 'AND', [['NOT', 'efg'], 'OR', 'jhj']]'
