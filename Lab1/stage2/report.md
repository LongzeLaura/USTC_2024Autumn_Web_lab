[TOC]

---

本部分源码参见[睿客网](https://rec.ustc.edu.cn/share/f3973350-a678-11ef-b23a-5758e0b0ae91)，密码为`979019176`（小组群群号）

## 利用Tag辅助预测

### 向book的embedding添加embedding
将每次打分附带的Tag信息（如果有），先将其中的字符按其出现的频率赋以相应权重，权重与其出现次数的倒数的对数成线性关系：
$字符权重 = log_{10}\frac{总字符数}{该字符出现次数}$
再将其映射到一个768维的向量，并存入以该次打分的序号为键值的字典tag_embedding_dict中,最后将该字典保存为二进制文件。**(注：此处的tag_embedding_dict非原所给代码中的tag_embedding_dict，原所给代码中的tag_embedding_dict其实是文件中的text_embedding_dict)**
在foward函数中与book_embedding结合辅助预测
生成字典tag_embedding_dict的部分如下
```py
# 读loaded_data取保存的 CSV 文件
loaded_data = pd.read_csv('data\\book_score.csv')

# 显示加载的数据
print(loaded_data)

tag_string = ""
for i in range(loaded_data.shape[0]):
    if pd.notna(loaded_data.iloc[i]['Tag']):
        tag_string += loaded_data.iloc[i]['Tag']
# 使用 Counter 统计每个字符的出现次数
char_counter = Counter(tag_string)

# 计算总字符数
total_chars = sum(char_counter.values())

# 创建一个字典，将每种字符映射到一个与DF值类似的值,将总字数除以每个字符的出现次数再取对数
char_to_freq = {char:  math.log(total_chars/count,10) for char, count in char_counter.items()}

# 创建一个字典，将每种字符映射到从0开始的一个整数
char_to_index = {char: idx for idx, char in enumerate(char_counter.keys())}
kind_of_tags = len(char_counter)
# 创建一个嵌入层，将每个字符映射到一个768维的向量
tag_embeddings = nn.Embedding(kind_of_tags, 768)
for i in range(loaded_data.shape[0]):
    if pd.notna(loaded_data.iloc[i]['Tag']):
        # 将字符串中的每个字符转换为对应的索引
        index_list = [char_to_index[char] for char in loaded_data.iloc[i]['Tag']]
        # 将字符串中的每个字符转换为对应的权重
        weight_list = [char_to_freq[char] for char in loaded_data.iloc[i]['Tag']]
        # 将索引列表转换为张量
        index_tensor = torch.tensor(index_list)
        # 将权重列表转换为张量
        weight_tensor = torch.tensor(weight_list)
        # 权重列表归一化
        weight_tensor = weight_tensor /weight_tensor.sum()
        # 从嵌入层中取出标签的嵌入
        tag_embedding = tag_embeddings(index_tensor)
        # 将权重张量扩展为与索引张量相同的形状
        weight_tensor = weight_tensor.unsqueeze(1).expand_as(tag_embedding)
        # 对标签的嵌入进行加权求和并压缩成一个维度
        tag_embedding = torch.sum(tag_embedding * weight_tensor, dim=0, keepdim=True).cpu()
        tag_embedding_dict[loaded_data.iloc[i].name] = tag_embedding
    if(i % 1000 == 0):
        print(i)
```

结果如下，相比所给代码有较为明显的提升
```
77it [00:41,  1.84it/s]
Epoch 0, Train loss: 41.699470594331814, Test loss:, 29.88192553334422, Average NDCG: 0.6711562529681657
77it [00:38,  2.01it/s]
Epoch 1, Train loss: 23.15174137462269, Test loss:, 22.66110913165204, Average NDCG: 0.6736408576252909
77it [00:37,  2.05it/s]
Epoch 2, Train loss: 14.895953215561905, Test loss:, 16.83478344260872, Average NDCG: 0.676066004692598
77it [00:38,  1.98it/s]
Epoch 9, Train loss: 2.706061583060723, Test loss:, 8.236392485630976, Average NDCG: 0.6937002413517466
77it [00:36,  2.10it/s]
Epoch 10, Train loss: 2.5376714111922625, Test loss:, 8.099976843053645, Average NDCG: 0.6958170701218939
77it [00:37,  2.03it/s]
Epoch 11, Train loss: 2.4275793595747515, Test loss:, 8.155000773343174, Average NDCG: 0.6983399354077469
77it [00:36,  2.08it/s]
Epoch 12, Train loss: 2.323167342644233, Test loss:, 7.814592986911922, Average NDCG: 0.6998564743304784
77it [01:08,  1.12it/s]
Epoch 13, Train loss: 2.2674615290257836, Test loss:, 7.761262367298077, Average NDCG: 0.7025074723338001
77it [01:18,  1.02s/it]
Epoch 14, Train loss: 2.1818361003677564, Test loss:, 7.77083581453794, Average NDCG: 0.7048038238255515
77it [01:19,  1.03s/it]
Epoch 15, Train loss: 2.1417519953343773, Test loss:, 7.825183509232162, Average NDCG: 0.7058942622981823
77it [01:18,  1.02s/it]
Epoch 16, Train loss: 2.0977659829251176, Test loss:, 7.642415232472605, Average NDCG: 0.70676694701798
77it [01:15,  1.02it/s]
Epoch 17, Train loss: 2.053954043945709, Test loss:, 7.7179174794779195, Average NDCG: 0.7091820296837337
77it [01:16,  1.01it/s]
Epoch 18, Train loss: 2.009918181927173, Test loss:, 7.421436656605113, Average NDCG: 0.7102184587672438
77it [01:16,  1.01it/s]
Epoch 19, Train loss: 1.9558158927149587, Test loss:, 7.715336533335896, Average NDCG: 0.711545737657304
```


### 向用户的embedding添加embedding
仿照助教所给代码，将每个用户打过的标签收集起来，交给chinese-bert进行训练，每次训练时加入user_embedding辅助预测。与原代码相比，相当于用户与书籍角色互换，字典user_tags_embedding_dict保存了每个用户打过的标签的信息，作为该用户的特征，因此可以辅助预测。
收集每个用户的标签并保存为数据文件的.py文件为collect_user_score.py，整理过的用户标签文件为user_tags.csv，其中每个用户id对应着ta打过的标签。
生成字典user_tags_embedding的过程如下。
```py
# 加载每个用户对应的标签数据
loaded_data = pd.read_csv('data\\user_tags.csv')
with torch.no_grad():
    for index, rows in tqdm(loaded_data.iterrows()):
        if len(rows.Tags) == 1 and '' in rows.Tags:
            user_tags_embedding_dict[rows.User] = torch.zeros(1, 768)
            continue
        # 将标签列表转换为字符串
        tags_str = " ".join(rows.Tags)
        # 使用BERT中文模型对标签进行编码
        inputs = tokenizer(tags_str, truncation=True, return_tensors='pt')
        outputs = model1(inputs.input_ids.cuda(), inputs.token_type_ids.cuda(), inputs.attention_mask.cuda())
        # 使用最后一层的平均隐藏状态作为标签的向量表示
        user_tags_embedding = outputs.last_hidden_state.mean(dim=1).cpu()
        user_tags_embedding_dict[rows.User] = user_tags_embedding
# 将映射表存储为二进制文件
with open('data/user_tags_embedding_dict.pkl', 'wb') as f:
    pickle.dump(user_tags_embedding_dict, f)
```
结果如下，NDCG评分稍好于所给代码，但并不明显
```
77it [00:39,  1.97it/s]
Epoch 0, Train loss: 44.056571613658555, Test loss:, 30.83858581642052, Average NDCG: 0.6693381962386942
77it [00:38,  1.99it/s]
Epoch 1, Train loss: 22.6033421305867, Test loss:, 19.50064379209048, Average NDCG: 0.6740570686475844
77it [00:38,  2.02it/s]
Epoch 2, Train loss: 13.638494491577148, Test loss:, 14.941224965182217, Average NDCG: 0.6745874532962708
77it [00:37,  2.04it/s]
Epoch 3, Train loss: 9.655854745344682, Test loss:, 12.250637549858588, Average NDCG: 0.6759626960076506
77it [00:38,  2.01it/s]
Epoch 4, Train loss: 7.3022277448084445, Test loss:, 10.628096518578467, Average NDCG: 0.677414246654154
77it [00:38,  2.00it/s]
Epoch 5, Train loss: 5.749252913834213, Test loss:, 9.593707282821853, Average NDCG: 0.6767564344263812
77it [01:03,  1.22it/s]
Epoch 6, Train loss: 4.678915333438229, Test loss:, 8.998263049435305, Average NDCG: 0.6784726595881334
77it [00:42,  1.79it/s]
Epoch 7, Train loss: 3.911713881926103, Test loss:, 8.57733527096835, Average NDCG: 0.6789304020053833
77it [00:44,  1.75it/s]
Epoch 8, Train loss: 3.353609323501587, Test loss:, 8.26856990294023, Average NDCG: 0.6812896989916165
77it [00:43,  1.78it/s]
Epoch 9, Train loss: 2.966749742433622, Test loss:, 8.114380613549963, Average NDCG: 0.6816368671236772
77it [00:42,  1.79it/s]
Epoch 10, Train loss: 2.6964769425330224, Test loss:, 8.11757757137348, Average NDCG: 0.6845246384529855
77it [00:42,  1.81it/s]
Epoch 11, Train loss: 2.514071102266188, Test loss:, 7.865104836302918, Average NDCG: 0.6850887163950651
77it [00:42,  1.80it/s]
Epoch 12, Train loss: 2.3475500670346348, Test loss:, 7.778658198071764, Average NDCG: 0.6860938244124802
77it [00:43,  1.78it/s]
Epoch 13, Train loss: 2.219371699667596, Test loss:, 7.6949178212648865, Average NDCG: 0.6861604182832495
77it [01:01,  1.25it/s]
Epoch 14, Train loss: 2.1339071323345236, Test loss:, 7.586965944859888, Average NDCG: 0.6881536321754226
77it [01:16,  1.00it/s]
Epoch 15, Train loss: 2.088608555979543, Test loss:, 7.544658345061463, Average NDCG: 0.6906379665718088
77it [01:33,  1.22s/it]
Epoch 16, Train loss: 1.9882166912029315, Test loss:, 7.461499926331755, Average NDCG: 0.6906486783252659
77it [00:43,  1.78it/s]
Epoch 17, Train loss: 1.9304328754350737, Test loss:, 7.688964893291523, Average NDCG: 0.6934113094087031
77it [00:42,  1.81it/s]
Epoch 18, Train loss: 1.9180860302665017, Test loss:, 7.470930000404259, Average NDCG: 0.6945201642964509
77it [00:42,  1.81it/s]
Epoch 19, Train loss: 1.8724647280457731, Test loss:, 7.321504308031751, Average NDCG: 0.6946093555019168
```
### 将以上两种方式结合
在forward中将以上两种方式得到的embedding与原来代码中的embedding结合为combined_embedding并压缩，辅助预测
```py
    def forward(self, user, book, text_embedding, tag_embedding, user_tags_embedding):
        user_embedding = self.user_embeddings(user)
        book_embedding = self.book_embeddings(book)
        text_embedding_proj = self.linear_embedding(text_embedding)
        tag_embedding_proj = self.linear_embedding(tag_embedding)
        user_tags_embedding_proj = self.linear_embedding(user_tags_embedding)
        # 将书籍id、书籍的tag与用户的tag嵌入相加
        combined_embedding = torch.cat([user_embedding, book_embedding, tag_embedding_proj, text_embedding_proj, user_tags_embedding_proj], dim=1)
        return self.output(combined_embedding).squeeze()    
```
结果如下，其NDCG评分相比单独使用两种方式有明显提升
```
77it [00:40,  1.88it/s]
Epoch 0, Train loss: 3.8705180310583733, Test loss:, 6.192724395107914, Average NDCG: 0.7204500478412454
77it [00:39,  1.95it/s]
Epoch 1, Train loss: 2.6083175826382328, Test loss:, 6.2952136002577745, Average NDCG: 0.7407321422951509
77it [00:39,  1.95it/s]
Epoch 2, Train loss: 2.5505213737487793, Test loss:, 6.353371948390812, Average NDCG: 0.7422457779785332
77it [00:39,  1.95it/s]
Epoch 3, Train loss: 2.5219568339261142, Test loss:, 6.406032871890377, Average NDCG: 0.7437018184535228
77it [00:40,  1.88it/s]
Epoch 4, Train loss: 2.4940869839160476, Test loss:, 6.458676598288796, Average NDCG: 0.7427915898406058
77it [00:40,  1.88it/s]
Epoch 5, Train loss: 2.472858506363708, Test loss:, 6.434306249990092, Average NDCG: 0.7429327737571308
77it [00:40,  1.89it/s]
Epoch 6, Train loss: 2.4535725581181516, Test loss:, 6.317644577521782, Average NDCG: 0.744351291053987
77it [00:40,  1.88it/s]
Epoch 7, Train loss: 2.433346327249106, Test loss:, 6.3642720123390095, Average NDCG: 0.7429802256058821
77it [00:40,  1.89it/s]
Epoch 8, Train loss: 2.4156477141689945, Test loss:, 6.365312669184301, Average NDCG: 0.7431354921026692
77it [00:48,  1.59it/s]
Epoch 9, Train loss: 2.3984006844557726, Test loss:, 6.3934065831172004, Average NDCG: 0.743232791975244
77it [00:41,  1.87it/s]
Epoch 10, Train loss: 2.3827711483100793, Test loss:, 6.451676263437642, Average NDCG: 0.7433828116275067
77it [00:41,  1.87it/s]
Epoch 11, Train loss: 2.369729085402055, Test loss:, 6.314189291619635, Average NDCG: 0.7442873588612576
77it [00:40,  1.89it/s]
Epoch 12, Train loss: 2.3561659447558516, Test loss:, 6.390174395078189, Average NDCG: 0.7433302218377139
77it [00:40,  1.89it/s]
Epoch 13, Train loss: 2.3444056882486715, Test loss:, 6.510615125879065, Average NDCG: 0.7427237935835529
77it [00:40,  1.89it/s]
Epoch 14, Train loss: 2.335239100765872, Test loss:, 6.428336793726141, Average NDCG: 0.7434363896062572
77it [00:40,  1.90it/s]
Epoch 15, Train loss: 2.324468572418411, Test loss:, 6.356361581133558, Average NDCG: 0.7432359463498978
77it [00:40,  1.91it/s]
Epoch 16, Train loss: 2.318106672980569, Test loss:, 6.339476511075899, Average NDCG: 0.7431774348533031
77it [00:40,  1.92it/s]
Epoch 17, Train loss: 2.3053151043978604, Test loss:, 6.301974761021602, Average NDCG: 0.7433991282408898
77it [00:40,  1.92it/s]
Epoch 18, Train loss: 2.298002698204734, Test loss:, 6.440629054973652, Average NDCG: 0.7431567280146195
77it [00:39,  1.95it/s]
Epoch 19, Train loss: 2.2891604157237264, Test loss:, 6.342399411387258, Average NDCG: 0.7435818783817983
```
### forward函数改动
根据不同辅助方式，所使用的forward代码各不相同
```py
    def forward(self, user, book, text_embedding, tag_embedding, user_tags_embedding):
        user_embedding = self.user_embeddings(user)
        book_embedding = self.book_embeddings(book)
        text_embedding_proj = self.linear_embedding(text_embedding)
        tag_embedding_proj = self.linear_embedding(tag_embedding)
        user_tags_embedding_proj = self.linear_embedding(user_tags_embedding)
        # # 向book的embedding添加embedding
        # book_embedding = book_embedding + text_embedding_proj + tag_embedding_proj
        # return (user_embedding * book_embedding).sum(dim = 1)
        # 向用户的embedding添加embedding
        book_intergrate = book_embedding 
        user_intergrate = user_embedding + user_tags_embedding_proj
        return (user_intergrate * book_intergrate).sum(dim = 1)
        # # 结合两种方式，将所有的embedding连接在一起
        # combined_embedding = torch.cat([user_embedding, book_embedding, tag_embedding_proj, text_embedding_proj, user_tags_embedding_proj], dim=1)
        # return self.output(combined_embedding).squeeze()     
```
### 所给原代码运行结果，作为对比
```
77it [00:09,  7.88it/s]
Epoch 0, Train loss: 42.74010249546596, Test loss:, 29.669838967261377, Average NDCG: 0.6695696167525342
77it [00:09,  8.22it/s]
Epoch 1, Train loss: 23.511842083621335, Test loss:, 21.60219536818467, Average NDCG: 0.6700344276308461
77it [00:09,  8.55it/s]
Epoch 2, Train loss: 13.449051175798688, Test loss:, 14.649141893758403, Average NDCG: 0.6715226861391659
77it [00:08,  8.82it/s]
Epoch 3, Train loss: 7.62410933011538, Test loss:, 12.00189429444152, Average NDCG: 0.6730369704637269
77it [00:08,  8.89it/s]
Epoch 4, Train loss: 5.5072800772530695, Test loss:, 10.265704254051307, Average NDCG: 0.674577243195766
77it [00:09,  8.51it/s]
Epoch 5, Train loss: 4.405535728900464, Test loss:, 9.280667763251763, Average NDCG: 0.6759846979263489
77it [00:08,  8.79it/s]
Epoch 6, Train loss: 3.752963063004729, Test loss:, 8.945940314949333, Average NDCG: 0.6776599680317801
77it [00:08,  9.02it/s]
Epoch 7, Train loss: 3.249779580475448, Test loss:, 8.204396545112907, Average NDCG: 0.679531545625886
77it [00:20,  3.72it/s]
Epoch 8, Train loss: 2.945983276738749, Test loss:, 7.839593652006868, Average NDCG: 0.6813362923816392
77it [00:25,  2.99it/s]
Epoch 9, Train loss: 2.7490140431887142, Test loss:, 7.794774934842989, Average NDCG: 0.6831437123406068
77it [00:12,  5.97it/s]
Epoch 10, Train loss: 2.598943026034863, Test loss:, 7.681990059939298, Average NDCG: 0.6846705611989566
77it [00:09,  8.45it/s]
Epoch 11, Train loss: 2.4811830427739525, Test loss:, 7.485586246886811, Average NDCG: 0.6861381471622818
77it [00:18,  4.23it/s]
Epoch 12, Train loss: 2.403388788173725, Test loss:, 7.397741986559583, Average NDCG: 0.6872693596980683
77it [00:08,  8.93it/s]
Epoch 13, Train loss: 2.3461393690728523, Test loss:, 7.350444372598227, Average NDCG: 0.6882861577221835
77it [00:08,  8.95it/s]
Epoch 14, Train loss: 2.3074677857485684, Test loss:, 7.1871883528573175, Average NDCG: 0.6888695520714057
77it [00:08,  8.97it/s]
Epoch 15, Train loss: 2.266264547001232, Test loss:, 7.269078873968744, Average NDCG: 0.6900121333105295
77it [00:08,  8.88it/s]
Epoch 16, Train loss: 2.1932110229095856, Test loss:, 7.168200703410359, Average NDCG: 0.6912235323703936
77it [00:08,  8.69it/s]
Epoch 17, Train loss: 2.194216403094205, Test loss:, 7.367492799635057, Average NDCG: 0.692033706657101
77it [00:09,  8.18it/s]
Epoch 18, Train loss: 2.1786244085856845, Test loss:, 7.11408248505035, Average NDCG: 0.6930616731879645
77it [00:08,  8.63it/s]
Epoch 19, Train loss: 2.1556930402656653, Test loss:, 7.258172654486322, Average NDCG: 0.694098012621574

```