### part 1	从578个电影实体开始生成两跳可达的三元组



#### 第一跳

1. 从`../douban2fb.txt`里提取匹配的实体集合：

```py
def ExtractId_Entity(entity_path: str) -> set:  #entity_path: ../douban2fb.txt
        """从文件中提取实体 ID"""
        entities_set = set()
        with open(entity_path, 'r') as f:
            for line in f.readlines():
                _id, entity = line.strip().split()
                entities_set.add("<http://rdf.freebase.com/ns/{}>".format(entity))
        return entities_set
```



2. 在`../freebase_douban.gz`的三元组中匹配`entities_set`集合中的实体，匹配条件：

```py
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
```

> triple[0]或triple[2]在`entities_set`里并且关系前缀为`'<http://rdf.freebase.com/ns/'`的三元组满足匹配条件。写入第一跳成功匹配的`kg_path`.



3. 进行过滤操作（筛掉涉及三元组少于 10 个的实体，保留至少在 50个三元组中出现的关系）

```py
 # 更新计数
                        entities_count[triplet[0]] += 1
                        entities_count[triplet[2]] += 1
                        relation_count[triplet[1]] += 1

                        # 过滤条件
                        if (entities_count[triplet[0]] >= self.entities_min and
                            entities_count[triplet[2]] >= self.entities_min and
                            relation_count[triplet[1]] >= self.relation_min):
```

> 逐行读取数据并计数，最后按条件筛选即可



4. 生成第一跳并过滤后的实体集合（第二跳用，相当于第二跳的`../douban2fb.txt`）

```py
 
# 保存过滤后的实体集合到文件
def save_entities(entities_set: set, save_path: str):
    """保存实体集合到文件"""
    with open(save_path, "w", encoding='utf-8') as f:
        with tqdm(total=len(entities_set), desc="Saving entities", unit="entity") as pbar:
            for entity in entities_set:
                f.write(entity + '\n')
                pbar.update(1)
 ...             
 # 保存过滤后的实体集合到文件
entities_save_path = 'filtered_entities_set_1_1.txt'
save_entities(entities_set_filter_1, entities_save_path)
print(f"过滤后的实体集合已保存到 {entities_save_path}。")
```

5. 第一跳的结果数据和`kg_filter_path_1` 在过滤阶段写入（匹配到的三元组）

运行结果：

![image-20241210120242089](part1.assets/image-20241210120242089.png)



#### 第二跳

生成过程大致与第一跳相同，不再赘述。最终生成的匹配三元组在`KG_filter_path_test.txt.gz`里。

运行结果：

![baa1f281c8d8087863d171cf9b91c45](part1.assets/baa1f281c8d8087863d171cf9b91c45.png)



#### 文件属性

|            |       第一跳       |     第一跳（filtered)     |       第二跳        |     第二跳（filtered)      |
| :--------: | :----------------: | :-----------------------: | :-----------------: | :------------------------: |
|  三元组数  |       240073       |           39408           |      318504998      |          25419839          |
|   实体数   |       96017        |           1352            |      50782676       |          7069564           |
|   关系数   |        237         |            61             |        1905         |            289             |
| 生成文件名 | KG_path_1_1.txt.gz | KG_filter_path_1_1.txt.gz | KG_path_test.txt.gz | KG_filter_path_test.txt.gz |
|  文件大小  |       1.95Mb       |           232kb           |       1.38Gb        |           122Mb            |



#### 生成索引三元组，保存在kg_final.txt

根据前两跳生成的三元组文件，提取实体集合，关系集合，关系集合直接按序分配索引即可：

```py
print("构建关系到索引的映射...")
num_of_relations = 0
relations = {}
for relation in tqdm(relations_set, desc="Mapping relations", unit="relation"):  # 显示关系映射进度
    relations[relation] = str(num_of_relations)
    num_of_relations += 1

```



​    关系集合注意保证`douban2fb.txt`里的`578`个电影实体索引在前面，其余实体从后面开始写：

```py

entity_init = {}  # 实体到索引的映射(578个实体)
for douban_id, fb_id in douban2fb.items():  # douban_id 为电影id, fb_id 为 实体
    _id = movie_id_map[douban_id]  # _id 为索引值
    entity = "<http://rdf.freebase.com/ns/{}>".format(fb_id)  # entity 为补全的实体
    entity_init[entity] = _id
```

`578`个电影实体索引集合；

```py

entities_set = set()
relations_set = set()
triplet_num = 0

# 使用gzip读取kg_path文件，并显示进度条
with gzip.open(kg_path, 'rt', encoding='utf-8') as f:
    for line in tqdm(f, desc="Processing KG data", unit="line"):
        triplet_num += 1
        triplet = line.strip().split('\t')
        entities_set.add(triplet[0])
        entities_set.add(triplet[2])
        relations_set.add(triplet[1])

print("实体数:", len(entities_set))
print("关系数:", len(relations_set))
print("三元组数:", triplet_num)

print("构建实体到索引的映射...")
entities = {}
num_of_entities = 578
for entity in tqdm(entities_set, desc="Mapping entities", unit="entity"):  # 显示实体映射进度
    if entity in entity_init.keys():
        entities[entity] = entity_init[entity]
    else:
        entities[entity] = str(num_of_entities)
        num_of_entities += 1

```

> 在`entity_init.keys()`里直接存入索引表`entities `的前`578`位置,否则按序分配索引.

最后遍历`kg_path`每一行，将三元组关系转为三元索引。

```py
with gzip.open(kg_final_path_gz, 'wt', encoding='utf-8') as fout:
        with gzip.open(kg_path, 'rt', encoding='utf-8') as fin:
        # 获取总行数来设置进度条的总数
            total_lines = sum(1 for _ in gzip.open(kg_path, 'rt', encoding='utf-8')) 
            with tqdm(total=total_lines, desc="Writing final triples", unit="line") as pbar:
                for line in fin:
                    triplet = line.strip().split('\t')
                    triplet[0] = entities[triplet[0]]
                    triplet[1] = relations[triplet[1]]
                    triplet[2] = entities[triplet[2]]
                    fout.write('\t'.join(triplet) + '\n')
                    pbar.update(1)

```

为方便后续操作，把`实体-索引`和`关系-索引`也分别保存下来

```py
entities_path = 'entities_1.txt'
relations_path = 'relations_1.txt'
```



这里对两跳的数据都做了三元索引表，以备后续选取，

![8b198c3420452e10025676dbcc89e6f](part1.assets/8b198c3420452e10025676dbcc89e6f.png)

![90876419054fef382f3d1346e75e2cf](part1.assets/90876419054fef382f3d1346e75e2cf.png)

|                    |      第一跳       |      第二跳       |
| :----------------: | :---------------: | :---------------: |
| 文件名（三元索引） | kg_final_1.txt.gz | kg_final_2.txt.gz |
|      文件大小      |       117kb       |       97Mb        |

解压后：

|                    |     第一跳     |     第二跳     |
| :----------------: | :------------: | :------------: |
| 文件名（三元索引） | kg_final_1.txt | kg_final_2.txt |
|      文件大小      |     467kb      |     490Mb      |

#### 整体文件结构：

```asm
D:.
│   filtered_entities_set_1_1.txt       # 存储过滤后的实体集合（1跳）
│   gen1_1.py                            # 第1跳生成脚本
│   gen_2.py                              # 第2跳生成脚本
│   KG_filter_path_1_1.txt.gz            # 第1跳过滤后的KG文件（压缩版）
│   KG_filter_path_test.txt.gz           # 第2跳过滤后的KG文件（压缩版）
│   KG_path_1_1.txt.gz                   # 第1跳KG文件（压缩版）
│   KG_path_test.txt.gz                  # 第2跳的KG文件（压缩版）
│   part1.md                             # Markdown文件，包含说明文档或实验描述
│   tree.txt                             # 当前目录的树状文件列表
│
├───final_1
│       entities_1.txt                   # 第1跳的实体映射文件
│       gen_kg_final_1.py                # 第1跳的KG生成脚本
│       kg_final_1.txt                   # 第1跳的KG最终文件
│       kg_final_1.txt.gz                # 第1跳的KG最终文件（压缩版）
│       relations_1.txt                  # 第1跳的关系映射文件
│
├───final_2
│       entities_2.txt                   # 第2跳的实体映射文件
│       gen_kg_final_2.py                # 第2跳的KG生成脚本
│       kg_final_2.txt                   # 第2跳的KG最终文件
│       kg_final_2.txt.gz                # 第2跳的KG最终文件（压缩版）
│       relations_2.txt                  # 第2跳的关系映射文件
│
├───part1.assets
│       8b198c3420452e10025676dbcc89e6f.png  
│       90876419054fef382f3d1346e75e2cf.png  
│       baa1f281c8d8087863d171cf9b91c45.png  
│       image-20241210120242089.png          


```



数据链接：（注意要把part1文件夹放在包含`freebase_douba.gz`,`movie_id_map.txt`,`douban2fb.txt`的同级目录下）