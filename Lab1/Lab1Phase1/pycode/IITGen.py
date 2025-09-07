import os
from jsonIO import jsonIO
from collections import defaultdict
from Cluster import Cluster  # 跳表指针构建类

# TODO: 合并跳表指针构建和倒排索引表构建，不再同时保留两个输出
#           给 build_idx增加mode参数，接收不同的值，以区分是否需要构建跳表指针
# TODO: 考虑给两个相关类中的进入方法更名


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

    def insert_docs(
        self, idx_file, new_data_file, mode=0, origin_data=None, update_data=None
    ):
        """
        @brief 插入新文档到倒排索引表
        @param idx_file: 倒排索引表文件路径
        @param new_data_file: 新数据文件路径
        @param mode: 模式标志
        @param origin_data: 原始数据（可选）
        @param update_data: 更新数据（可选）
        """
        if mode != self.CALLED:
            data1 = self.jsonIO(self.LDJSON, idx_file)
            data2 = self.jsonIO(self.LDJSON, new_data_file)
        else:
            data1 = origin_data
            data2 = update_data

        # 将新字典合并到旧字典里
        for NewID, NewWordsList in data2.items():
            for NewWord in NewWordsList:
                found = False
                for OldWord, OldIDList in data1.items():
                    if OldWord == NewWord:  # 词项已存在
                        found = True
                        if NewID not in OldIDList:
                            OldIDList.append(NewID)
                        break  # 词项已找到，不再继续查找
                if not found:  # 词项不存在，新建一条
                    if NewWord not in data1:
                        data1[NewWord] = []
                    data1[NewWord].append(NewID)

        # 将data1字典中各个key的values列表分别排序
        for key in data1:
            data1[key].sort()

        # 将更新后的倒排索引表保存回原文件
        self.jsonIO(self.STJSON, None, idx_file, data1)

    def delete_doc(self, idx_file, delID, mode=0, updata_data=None):
        """
        @brief 从倒排索引表中删除文档
        @param idx_file: 倒排索引表文件路径
        @param delID: 要删除的文档ID
        @param mode: 选择是否使用updata_data
        @param updata_data: 待更新数据（可选）
        """
        data = (
            self.jsonIO(self.LDJSON, idx_file) if mode != self.CALLED else updata_data
        )

        # 遍历并删除旧字典中的内容
        for key1, values1 in data.items():
            if delID in values1:
                values1.remove(delID)
            if not values1:
                del data[key1]

        # 将更新后的倒排索引表保存回原文件
        if mode != self.CALLED:
            self.jsonIO(self.STJSON, None, idx_file, data)

    def update_doc(self, existing_idx_file, new_data_file):
        """
        @brief 更新倒排索引表中的文档
        @param existing_idx_file: 现有倒排索引表文件路径
        @param new_data_file: 新数据文件路径
        """
        data1 = self.jsonIO(self.LDJSON, existing_idx_file)
        data2 = self.jsonIO(self.LDJSON, new_data_file)

        # 遍历新字典的key2，对每个key2都调用delete_doc方法
        for key2 in data2.keys():
            self.delete_doc(existing_idx_file, key2, self.CALLED, data1)

        # 调用insert_docs方法
        self.insert_docs(existing_idx_file, new_data_file, self.CALLED, data1, data2)


# 使用示例
if __name__ == "__main__":
    iit_gen = IITGen()
    root = "D:/Study_Work/Electronic_data/CS/AAAUniversity/Web/Lab/L1/dataset/"
    # iit_gen.build_idx(
    #     root + "filtered_movie_synonym.json", root + "movie_IIT_withoutPTR.json"
    # )
    # iit_gen.build_idx(
    #     root + "filtered_book_synonym.json", root + "book_IIT_withoutPTR.json"
    # )
    # 构建带跳表指针的倒排索引表       会同时构建不带跳表指针的倒排索引表
    iit_gen.build_idx_with_skip_list(
        root + "filtered_book_synonym.json",
        root + "book_IIT_withoutPTR.json",
        root + "book_IIT.json",
    )
    # iit_gen.build_idx_with_skip_list(
    #     root + "filtered_movie_synonym.json",
    #     root + "movie_IIT_withoutPTR.json",
    #     root + "movie_IIT.json",
    # )

    # 插入新文档
    # iit_gen.insert_docs(root + "testdata/output.json", root + "testdata/new_data.json")

    # 删除特定文档
    # iit_gen.delete_doc(root + "testdata/output.json", "8885559")  # 假设要删除的文档 ID

    # 更新文档倒排索引表
    # iit_gen.update_doc(root + "testdata/output.json", root + "testdata/new_data.json")


"""
构造倒排索引表的时候，先使用集合，方便对每个词项的文档列表进行添加操作


之后读取倒排索引表时应该采用字典的形式，方便查找
"""


"""
比较两种构建方法的性能差距：

    先对词项排序再遍历构建
    
    直接构建
"""


"""
这里通过使用特殊的数据结构set(python内置)和字典扩展方法defaultdict，避免了PPT里的预排序操作，同时保持了构造的高效，还简化了代码逻辑

defaultdict:
    当访问一个不存在的键时，它会自动为这个键创建一个默认值，而不会引发 KeyError 异常
    当需要频繁地添加元素到列表或集合时，defaultdict 可以减少代码的复杂性，因为不需要在每次添加前检查键是否存在

set:
    表示一个无序的、唯一的元素集合。set 不允许重复元素，常用于去重和集合操作
    引入这个之后，就可以逐个ID逐个词项地读取，不需要担心重复问题
    
    对于同一文章内的相同词项，其调用add方法时往集合里添加的元素是相同的（文章ID），因此不会重复添加

使用 set 避免了在每次插入时的查找操作，使得添加操作的平均复杂度保持在 O(1)
整体代码结构简化，更易于扩展和维护。对于大型数据集，这种方式在性能上会比暴力算法更高效

不过JSON不支持直接序列化 set，因此在保存倒排索引表时，需要将 set 转换为 list之后再存储
"""


"""
其实不使用跳表指针也可以达到很快的效果，例如使用集合
def common_elements_set(list1, list2):
    set1 = set(list1)
    set2 = set(list2)
    return list(set1 & set2)

list1 = ["2547510", "3883170", "6777235", "6946571", "7109523", "7497115", "7695941", "9533900"]
list2 = ["1780888", "3450302", "4839249", "6777235", "6946571", "8467547", "8971620", "9448310"]

common_elements = common_elements_set(list1, list2)
print(common_elements)  # 输出: ['6777235', '6946571']

或使用哈希表
def common_elements_hash(list1, list2):
    hash_table = {}
    for item in list1:
        hash_table[item] = True
    common_elements = [item for item in list2 if item in hash_table]
    return common_elements

list1 = ["2547510", "3883170", "6777235", "6946571", "7109523", "7497115", "7695941", "9533900"]
list2 = ["1780888", "3450302", "4839249", "6777235", "6946571", "8467547", "8971620", "9448310"]

common_elements = common_elements_hash(list1, list2)
print(common_elements)  # 输出: ['6777235', '6946571']
"""
