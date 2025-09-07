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


# 示例用法
if __name__ == "__main__":
    values = [
        1406328,
        2645893,
        5493899,
        6825865,
        8538783,  # 情感
        1406328,
        5493899,
        6825865,
        8497569,
        8538783,
        9413605,  # 科幻
        1406328,
        6204890,
        6825865,
        8497569,
        8538783,
        9413605,  # 传说中的村上
        1406328,
        2645893,
        5493899,
        6825865,
        8497569,
        8538783,
        9413605,  # 传记
        5493899,
        5566794,
        6204890,
        6825865,
        8497569,
        8538783,
        9413605,  # 黑色幽默
        1406328,
        2645893,
        5493899,
        6825865,
        8497569,
        8538783,
        9413605,  # 冒险
        1406328,
        2645893,
        5566794,
        6204890,
        6825865,
        8497569,
        8538783,
        8885559,  # 剧情
        1406328,
        2645893,
        6204890,
        6825865,
        8497569,
        8538783,
        8885559,
        9413605,  # 大学读的
        1406328,
        2645893,
        5566794,
        6825865,
        8497569,
        8538783,
        8885559,
        9413605,  # 历史
        1406328,
        2645893,
        5493899,
        5566794,
        6204890,
        6825865,
        8538783,
        8885559,
        9413605,  # tonylist
    ]

    values = list(map(int, values))  # 将所有元素转换为整型
    values.sort()  # 先排序
    print(values)
    cluster_instance = Cluster()
    skip_list = cluster_instance.cluster_and_build_skip_list(values)
    for idx in skip_list:
        print(f"{idx}: {values[idx]}")  # 输出跳表指针的值
