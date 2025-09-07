import gzip
import pandas as pd
from typing import Dict, List, Tuple
from tqdm import tqdm
from collections import defaultdict

class Extract:
    
    def ExtractId_Entity(entity_path: str) -> set:
        """从文件中提取实体 ID"""
        entities_set = set()
        with open(entity_path, 'r') as f:
            for line in f.readlines():
                entity = line.strip()
                entities_set.add(format(entity))
        return entities_set

    
    def ExtractFreebase(freebase_path: str, kg_path: str, entities_set: set):
        """从 Freebase 数据中提取相关三元组"""
        print(f"Starting to process Freebase data from {freebase_path}...")
        prefix = '<http://rdf.freebase.com/ns/'

        with gzip.open(freebase_path, 'rb') as f:
            with gzip.open(kg_path, 'wb') as f_out:
                print("Processing lines...")
                with tqdm(desc="Processing Freebase", unit="line") as pbar:
                    for idx, line in enumerate(f):
                        line = line.strip()
                        triplet = line.decode().split('\t')[:3]
                        if (triplet[0] in entities_set or triplet[2] in entities_set) and \
                           triplet[0].startswith(prefix) and triplet[2].startswith(prefix):
                            f_out.write(('\t'.join(triplet) + '\n').encode('UTF-8'))
                        pbar.update(1)
                        if (idx + 1) % 5000000 == 0:
                            print(f"Processed {idx + 1} lines...")
        print("Finished processing Freebase data.")


class Filter:
    def __init__(self, kg_path: str, entities_min: int, relation_min: int):
        self.entities_min = entities_min
        self.relation_min = relation_min
        self.kg_path = kg_path

    def count_and_filter(self, save_path: str) -> None:
        """统计实体和关系计数，并过滤三元组"""
        entities_count = defaultdict(int)
        relation_count = defaultdict(int)
        filtered_entities_count = defaultdict(int)
        filtered_relation_count = defaultdict(int)
        filtered_triplets = 0
        total_triplets = 0

        with tqdm(desc="Counting and Filtering", unit="line") as pbar:
            with gzip.open(self.kg_path, 'rb') as f:
                with gzip.open(save_path, 'wb') as f_out:
                    for idx, line in enumerate(f):
                        triplet = line.strip().decode().strip().split('\t')
                        total_triplets += 1

                        # 更新计数
                        entities_count[triplet[0]] += 1
                        entities_count[triplet[2]] += 1
                        relation_count[triplet[1]] += 1

                        # 过滤条件
                        if (entities_count[triplet[0]] >= self.entities_min and
                            entities_count[triplet[2]] >= self.entities_min and
                            relation_count[triplet[1]] >= self.relation_min):
                       # 使用二进制格式写入
                            f_out.write(('\t'.join(triplet) + '\n').encode('utf-8'))
                            filtered_triplets += 1
                            filtered_entities_count[triplet[0]] += 1
                            filtered_entities_count[triplet[2]] += 1
                            filtered_relation_count[triplet[1]] += 1
    
                        # 更新进度条
                        pbar.update(1)
                        if (idx + 1) % 5000000 == 0:
                            print(f"Processed {idx + 1} lines...")

        # 打印统计信息
        print("过滤前总三元组数:", total_triplets) 
        print("过滤前实体计数:", len(entities_count))
        print("过滤前关系计数:", len(relation_count))
        print("过滤后三元组数:", filtered_triplets)
        print("过滤后实体计数:", len(filtered_entities_count))
        print("过滤后关系计数:", len(filtered_relation_count))
        
        return entities_count, relation_count

if __name__ == "__main__":
    freebase_path = '../freebase_douban.gz'
    entity_path_1 = 'filtered_entities_set_1.txt'
    kg_path_1 = 'KG_path_test.txt.gz'
    kg_filter_path_2 = 'KG_filter_path_test.txt.gz'
    
    entities_set_1 = Extract.ExtractId_Entity(entity_path_1)
    Extract.ExtractFreebase(freebase_path, kg_path_1, entities_set_1)
    print("第二跳子图构建完成。")
    
    
    filter_1 = Filter(kg_path_1, 10, 50)
     
    # 获取实体和关系计数并过滤三元组
    entities_count, relation_count = filter_1.count_and_filter(kg_filter_path_2)
    
    print("过滤完成，数据已保存。")
    