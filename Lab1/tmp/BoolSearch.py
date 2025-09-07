from BooleanMatch import BooleanMatch
from jsonIO import jsonIO

# from ..utils.jsonIO import jsonIO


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

    def search(self, expr):
        """
        @brief 执行查询表达式

        @param expr: 查询表达式
        """
        result, unknown_terms = self.boolean_retrieval.evaluate_expression(expr)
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
            for doc_id in result:
                doc_tag = self.origin_docs.get(doc_id, "未知文档ID")
                if isinstance(doc_tag, list):
                    doc_msg = "、".join(doc_tag)
                else:
                    doc_msg = doc_tag
                print(f"文档ID：{doc_id}，标签：{doc_msg}")
        if unknown_terms:
            print("您提供了预期之外的输入：", unknown_terms)


if __name__ == "__main__":
    origin_docs = r"D:\Study_Work\Electronic_data\CS\AAAUniversity\Web\Lab\L1\source\testdata\input.json"
    inverted_index = r"D:\Study_Work\Electronic_data\CS\AAAUniversity\Web\Lab\L1\source\testdata\output_with_skip_list.json"
    expr = "情感 AND 冒险"
    search(inverted_index, origin_docs).search(expr)
