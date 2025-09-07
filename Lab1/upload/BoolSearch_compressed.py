from BooleanMatch_compressed import BooleanMatch_compressed
from jsonIO import jsonIO
from expr_pre import expr_pre
from time import time

# from ..utils.jsonIO import jsonIO


class search_compressed:
    """
    @brief 搜索类
            根据给定的倒排索引表数据和原始文档数据，执行查询表达式并返回结果
    """

    def __init__(self, inverted_index_name, inverted_index_ids_name, id_list_name, origin_docs_name):
        """
        @brief 初始化 search 类

        @param inverted_index_name: 全部词典与部分未经过压缩的倒排索引表文件的路径
        @param origin_docs_name: 原始预处理后文档文件的路径
        @param inverted_index_ids_name: 其他压缩后的倒排索引表文件的路径
        @param id_list_name: 所有文档的ID文件的路径
        """
        self.LDJSON = 1
        self.STJSON = 2
        self.CALLED = 3
        self.jsonIO = jsonIO(self.LDJSON, self.STJSON, self.CALLED).jsonIO
        self.inverted_index = self.jsonIO(self.LDJSON, inverted_index_name)
        # 从文件中读入压缩后的倒排索引表
        with open(inverted_index_ids_name, 'rb') as file:
            binary_data = file.read()
        m = 0
        # 将压缩后的倒排索引表还原为原始的倒排索引表
        for term in self.inverted_index.items():
            i = iter(term[1])
            # True表示已压缩，将binary_data中的数据移入该词项，查询时再作解压处理
            if(term[1][next(i)] == True):
                term[1][next(i)] = binary_data[m:m+300]
                m += 300
        with open(id_list_name, 'r') as file:
            id_list = [int(line.strip()) for line in file]     
        self.boolean_retrieval = BooleanMatch_compressed(self.inverted_index, id_list)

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
    origin_docs = r"D:\Code\WebLab\upload\dataset\filtered_movie_synonym.json"
    inverted_index = r"D:\Code\WebLab\upload\dataset\index_output.json" # 存储词典与未进行压缩的倒排索引表
    inverted_index_ids = r"D:\Code\WebLab\upload\dataset\index_ids_output.txt" # 存储压缩后的倒排索引表
    id_list = r"D:\Code\WebLab\upload\dataset\id_list" # 存储所有文档的ID
    # expr = "不是哥们 OR (自由 AND 情感) OR (电视剧 AND NOT 短片) OR (爱情片 AND 动作片) AND (十分 OR 无聊) AND (香港 OR 珍藏) AND (经典 AND 中文) AND (国语 OR 付费) AND (朣朦 OR 影像志) AND (内涵 AND NOT 俚语) AND (无厘 OR 椎名林檎) AND (西雅图 OR 感情剧) AND (考古学 AND 陈小春) AND (消费主义 OR 巨人) AND (飞鸟集)"
    # expr = "00"
    # search(inverted_index, origin_docs).search(expr, True)
    expr = "爱情片 OR 动作片"
    # expr = "(自由 OR 情感) AND (电视剧 OR 短片) AND 爱情片 AND (NOT 十分 AND  NOT 无聊) AND 香港 AND (珍藏 AND 经典) AND (中文 OR 国语)"
    # expr = "NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们 AND NOT 不是哥们 OR NOT 不是哥们"
    search_compressed(inverted_index, inverted_index_ids, id_list, origin_docs).search(expr, True)
