## Task 4&5

- **数据加载器（./data_loader）**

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

- **模型（./model）**

  - 模型部分包括 `KG_free` 和 `Embedding_based` 两个类，结构上亦多有相似之处
  - `KG_free` 是一个纯协同过滤模型，只包含用户嵌入和物品嵌入，`Embedding_based` 结合了知识图谱和协同过滤，包含用户嵌入、物品嵌入、实体嵌入和关系嵌入
  - 对于`KG_free`，其提供了损失计算与评分矩阵计算方法与外层调用接口
    - 损失计算部分首先通过将`用户-项目`嵌入相乘的方式计算`BPR loss`，接着再将其与`self.l2loss_lambda * l2_loss`相加作为最终损失
    - 评分矩阵则直接将`用户-项目`相关数据制为矩阵并返回
  - `Embedding_based` 在上面`KG_free`的基础上引入了对`TransE` 和 `TransR`两种知识图谱嵌入方法的支持
    - 在损失计算方面，先分别计算两种嵌入方法的损失，再将嵌入方法的损失与引入增加了内容的协同过滤方法的损失相加作为最终损失
      - 由于引入了实体，在计算`BPR Loss`之前首先将实体嵌入的语义信息注入到物品嵌入中
        - 此处使用的注入方法应与下方评分矩阵计算之前的注入方式相同，否则曲线会翻转
        - TODO: 测试发现在一跳情况下使用简单相加的方式注入比逐元素相乘的注入效果更好一些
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

- **训练、评估与预测（./）**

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

- **评估指标绘图（./）**
  - 为了直观地观察训练过程中两项指标的变化，额外编写了`eval_gh.py` 文件用于读取评估指标数据并在模型保存位置生成`NDCG@k_min && NDCG@k_max`与`Recall@k_min && Recall@k_max`折线图
    - 这里`k_min, k_max = 5, 10`为`parse_args`里配置的默认值

这里首先初步测试了代码正确性与当前参数设置下的图像绘制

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

自左向右分别为`TransE`、`TransR`、`KG_free`，可以看到在当前参数配置下，三者在一跳数据的情况下结果较为相似
