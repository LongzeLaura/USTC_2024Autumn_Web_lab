# Web 信息处理与应用 Lab2

## 小组成员
- PB22071400 杨建民 `<------Task1&2&3`
- PB22151796 莫环欣 `<------Task4&5&6`
- PB22051081 刘龙章 `<------Task6&FinalReport`

详细项目结构参见根目录下的`README`文件，也可以在[睿课网](https://rec.ustc.edu.cn/share/aa832470-bd2e-11ef-a89e-75d7bd50ce29)下载到本实验的全部源码及生成文件的压缩包（密码为`1958`）
## 目录

[TOC]


## Task1&2&3	从578个电影实体开始生成两跳可达的三元组

### 第一跳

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

![image-20241210120242089](./asset/image-20241210120242089.png)



### 第二跳

生成过程大致与第一跳相同，不再赘述。最终生成的匹配三元组在`KG_filter_path_test.txt.gz`里。

运行结果：

![baa1f281c8d8087863d171cf9b91c45](./asset/baa1f281c8d8087863d171cf9b91c45.png)



### 文件属性

|            |       第一跳       |     第一跳（filtered)     |       第二跳        |     第二跳（filtered)      |
| :--------: | :----------------: | :-----------------------: | :-----------------: | :------------------------: |
|  三元组数  |       240073       |           39408           |      318504998      |          25419839          |
|   实体数   |       96017        |           1352            |      50782676       |          7069564           |
|   关系数   |        237         |            61             |        1905         |            289             |
| 生成文件名 | KG_path_1_1.txt.gz | KG_filter_path_1_1.txt.gz | KG_path_test.txt.gz | KG_filter_path_test.txt.gz |
|  文件大小  |       1.95Mb       |           232kb           |       1.38Gb        |           122Mb            |



### 生成索引三元组，保存在kg_final.txt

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

![8b198c3420452e10025676dbcc89e6f](./asset/8b198c3420452e10025676dbcc89e6f.png)

![90876419054fef382f3d1346e75e2cf](./asset/90876419054fef382f3d1346e75e2cf.png)

|                    |      第一跳       |      第二跳       |
| :----------------: | :---------------: | :---------------: |
| 文件名（三元索引） | kg_final_1.txt.gz | kg_final_2.txt.gz |
|      文件大小      |       117kb       |       97Mb        |

解压后：

|                    |     第一跳     |     第二跳     |
| :----------------: | :------------: | :------------: |
| 文件名（三元索引） | kg_final_1.txt | kg_final_2.txt |
|      文件大小      |     467kb      |     490Mb      |



## Task 4&5

### 代码阅读与实现
#### 数据加载器（./data_loader）

  - 数据加载器负责加载和处理训练、测试数据以及知识图谱数据（各自存于一个`txt`文件中）。
  - `DataLoaderBase` 类提供了基本的数据加载功能，包括加载协同过滤数据（`load_cf` 方法）、统计数据（`statistic_cf` 方法）和加载知识图谱数据（`load_kg` 方法），此外还有一些采样与生成方法
  - 两个`DataLoader` 类均继承自 `DataLoaderBase`，在其基础上增加与模型适配的个性化处理接口
    - 基础代码`loader_KG_free`的实现较为简单，仅需调用父类接口并接收数据、打印信息即可
    - 嵌入代码`loader_Embedding_based`则多了一个数据结构化方法`construct_data`
      - 其需要为`KG`添加逆向三元组，将正逆两个三元组拼接为一个整体
        - `inverse_kg_data=swap(t, h) `， `kg_data=concat([kg_data, inverse_kg_data]`
        - `r -> r+n_relations`
      - 随后逐行遍历新得到的整体构建字典`key: [value...]`
        - `self.kg_dict[h].append((t, r))  # h: (t, r)`
        - `self.relation_dict[r].append((h, t))  # r : (h, t)`

#### 模型（./model）

  - 模型部分包括 `KG_free` 和 `Embedding_based` 两个类，结构上亦多有相似之处
  - `KG_free` 是一个纯协同过滤模型，只包含用户嵌入和物品嵌入，`Embedding_based` 结合了知识图谱和协同过滤，包含用户嵌入、物品嵌入、实体嵌入和关系嵌入
  - 对于`KG_free`，其提供了损失计算与评分矩阵计算方法与外层调用接口
    - 损失计算部分首先通过将`用户-项目`嵌入相乘的方式计算`BPR loss`，接着再将其与`self.l2loss_lambda * l2_loss`相加作为最终损失
    - 评分矩阵则直接将`用户-项目`相关数据制为矩阵并返回
  - `Embedding_based` 在上面`KG_free`的基础上引入了对`TransE` 和 `TransR`两种知识图谱嵌入方法的支持
    - 在损失计算方面，先分别计算两种嵌入方法的损失，再将嵌入方法的损失与引入增加了内容的协同过滤方法的损失相加作为最终损失
      - 由于引入了实体，在计算`BPR Loss`之前首先将实体嵌入的语义信息注入到物品嵌入中
        - 此处使用的注入方法应与下方评分矩阵计算之前的注入方式相同，否则曲线会翻转
      - 对于`TransE`方法，首先读取所需各值
        - 接着对关系嵌入，头实体嵌入，尾实体嵌入，负采样的尾实体嵌入进行 L2 范数归一化
          - `F.normalize(xxxx_embed, p=2, dim=1)`
        - 再分别计算正负样本三元组，此处为使差距更明显（以期加速收敛速率），对结果进行了平方处理
          - `torch.sum(torch.pow(h_embed + r_embed - xxx_t_embed, 2), dim=1)`
        - 对于`BPR Loss`的计算，换用了`softplus`函数
          - `torch.mean(F.softplus(pos_score - neg_score))`
          - $\text{softplus}(x) = \log(1 + e^x)$
          - $\text{logsigmoid}(x) = \log\left(\frac{1}{1 + e^{-x}}\right) = -\log(1 + e^{-x})$
        - 最后计算总`loss`的方法也与基础方法相同
      - 对于`TransR`方法，由于其为每个关系引入独立的空间，则其相较于`TransE`多出了一个投影嵌入的计算工作，其余部分无差异
        - `torch.bmm(xxx_embed.unsqueeze(1), W_r).squeeze(1)`
    - 而对于评分矩阵的计算，由于引入了实体嵌入，则只要将其与物品嵌入结合作为一项属性再与用户嵌入构成矩阵即可

#### 训练、评估与预测（./）

  - 根目录下的`main_KG_free.py` 和 `main_Embedding_based.py` 文件分别用于训练和评估 `KG_free` 和 `Embedding_based` 模型
  - 两个文件的结构相似，主要区别在于模型的选择和数据加载器的使用
  - 训练过程中，模型通过 `train` 方法进行训练，并在每个 `epoch` 结束后通过 `evaluate` 方法评估 `Precision`、`Iter`、`Recall` 和 `NDCG` 等指标
  - 训练结束后，评估结果会保存到文件中，并调用绘图方法生成`NDCG`与`Recall`的折线图
  - 训练过后，只保留结果最好的一组模型（若后续效果下降则不再单独保存）
  - 另外，代码中还配置了模型相关的应用方法（用于预测）
    - 各配置的默认值均可以在`parse_args`中找到，例如
      ```
      parser.add_argument(
          "--KG_embedding_type",
          type=str,
          default="TransE",
          help="Specify the type of the KG embedding from {TransE, TransR}.",
      )
      ```

## Task 6

### 运行结果及分析


#### 评估指标绘图（./eval_gh.py）
  - 为了直观地观察训练过程中两项指标的变化，额外编写了`eval_gh.py` 文件用于读取评估指标数据并在模型保存位置生成`NDCG@k_min && NDCG@k_max`与`Recall@k_min && Recall@k_max`折线图
    - 这里`k_min, k_max = 5, 10`为`parse_args`里配置的默认值

- 嵌入方式：相加
<div style="display: flex; justify-content: space-between;">
  <img src="./asset/ndcg_over_epochs.png" alt="NDCG over epochs" style="width: 32%;">
  <img src="./asset/ndcg_over_epochs-1.png" alt="NDCG over epochs" style="width: 32%;">
  <img src="./asset/ndcg_over_epochs-2.png" alt="NDCG over epochs" style="width: 32%;">
</div>

<div style="display: flex; justify-content: space-between; margin-top: 20px;">
  <img src="./asset/recall_over_epochs.png" alt="Recall over epochs" style="width: 32%;">
  <img src="./asset/recall_over_epochs-1.png" alt="Recall over epochs" style="width: 32%;">
  <img src="./asset/recall_over_epochs-2.png" alt="Recall over epochs" style="width: 32%;">
</div>

自左向右分别为`TransE`、`TransR`、`KG_free`，其中`TransE`、`TransR`的嵌入方式为相加，可以看到在当前参数配置下，`TransR`方式略优于`TransE`方式，较`KG_free`NDCG评分和召回率有一定提升

  - 嵌入方式：逐元素相乘
<div style="display: flex;">
  <img src="./asset/ndcg_multi_TransR.png" alt="Best NDCG [0.2949, 0.2697]" style="width: 32%;">
  <img src="./asset/ndcg_multi_TransE.png" alt="Best NDCG [0.2966, 0.2753]" style="width: 32%;">
</div>

<div style="display: flex; margin-top: 20px;">
  <img src="./asset/recall_multi_TransE.png" alt="Best Recall [0.0623, 0.1071]," style="width: 32%;">
  <img src="./asset/recall_multi_TransR.png" alt="Best Recall [0.0646, 0.1134]" style="width: 32%;">
</div>

左图右图分别为`TransE`、`TransR`，其中`TransE`、`TransR`的嵌入方式为逐元素相乘，与相加的嵌入方式对比，召回率与NDCG评分有所下降。

  - 2跳子图(选做)
<div style="display: flex;">
  <img src="./asset/ndcg_multi_TransR_2jump.png" alt="Best NDCG [0.2949, 0.2697]" style="width: 32%;">
  <img src="./asset/recall_multi_TransR_2jump.png" alt="Best Recall [0.0623, 0.1071]," style="width: 32%;">
</div>

上图为使用2跳子图作为知识图谱、`TransR`模型、逐元素相乘的嵌入方式训练得到的数据，将其与1跳子图对比，其NDCG得分与召回率有小幅提升。

#### 结果分析
  - 图谱嵌入方式对比
  由以上图表可以看出，以相加作为嵌入方式的NDCG评分与召回率都优于逐元素乘积方式。
  分析可能的原因有：
    - 1. 逐元素乘积能够捕捉到更复杂的交互关系，但如果模型本身或数据集不需要这种复杂性，反而会引入噪声，导致效果下降。
      2. 逐元素乘积可能需要更长的训练时间和更大的数据量来充分学习复杂的交互关系。训练时间不足或数据量不够可能导致逐元素乘积的效果不如相加。
      3. 逐元素乘积增强了非线性表达能力，但如果模型的其他部分已经提供了足够的非线性表达能力，逐元素乘积的额外复杂性可能是多余的。

  - 嵌入模型对比
  `TransE`模型与`TransR`模型的区别在于实体与关系是否在同一个嵌入空间之中，根据结果来看，`TransR`在`Recall@10`和`NDCG@10`的表现上要优于`TransE`；二者在`Recall@5`和`NDCG@5`上的表现相近。说明`TransR`模型在排名靠后的预测（6~10）上要优于`TransE`模型。
  分析可能的原因有：
    - 1. 是电影与标签为“多对多”的复杂关系，`TransR`模型的每个关系都有一个单独的投影矩阵，能更好地捕获复杂关系的特性，因此体现出的预测性能较好。
      2. 关系之间语义差异较大。`TransR`模型将实体从实体空间映射到关系空间，使得每种关系都能在其专属空间中建模。这种机制更适合捕捉复杂的关系特性。

  - 数据量大小对比(选做)
  使用2跳子图辅助预测，预测结果相较于使用1跳子图，只有小幅度上升，数据量的大幅增加（三元组数从39409增加至25419839）只贡献了小幅的预测效果提升。
  分析可能的原因有：
    - 1. 核心信息在1跳内已经涵盖，大量有用的信息已经被1跳子图捕获，出现边际收益递减。
      2. 预测对于实体的直接关系（如1跳信息）依赖程度较高，2跳信息很难显著提高性能。
      3. 二跳子图引入了更多潜在的不准确或不相关的信息，导致模型难以提取有效特征，导致噪声增加。

