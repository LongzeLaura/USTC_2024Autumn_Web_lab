import torch
import pickle
import numpy as np
import pandas as pd
from torch import nn
from tqdm import tqdm
from torch.utils.data import Dataset
from torch.utils.data import DataLoader
from sklearn.model_selection import train_test_split
from sklearn.metrics import ndcg_score
from collections import Counter
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
from transformers import BertTokenizer, BertModel
import math
tokenizer = BertTokenizer.from_pretrained('bert-base-chinese')
model1 = BertModel.from_pretrained('bert-base-chinese').cuda()
# 读loaded_data取保存的 CSV 文件
loaded_data = pd.read_csv('data\selected_book_top_1200_data_tag.csv')

text_embedding_dict = {}
tag_embedding_dict = {}
user_tags_embedding_dict = {}
with torch.no_grad():
    for index, rows in tqdm(loaded_data.iterrows()):
        # 将标签列表转换为字符串
        tags_str = " ".join(rows.Tags)
        # 使用BERT中文模型对标签进行编码
        inputs = tokenizer(tags_str, truncation=True, return_tensors='pt')
        outputs = model1(inputs.input_ids.cuda(), inputs.token_type_ids.cuda(), inputs.attention_mask.cuda())
        # 使用最后一层的平均隐藏状态作为标签的向量表示
        tag_embedding = outputs.last_hidden_state.mean(dim=1).cpu()
        text_embedding_dict[rows.Book] = tag_embedding
# 将映射表存储为二进制文件
with open('data/text_embedding_dict.pkl', 'wb') as f:
    pickle.dump(text_embedding_dict, f)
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
    # 将映射表存储为二进制文件
with open('data/tag_embedding_dict.pkl', 'wb') as f:
    pickle.dump(tag_embedding_dict, f)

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

# 从二进制文件中读取映射表
with open('data/user_tags_embedding_dict.pkl', 'rb') as f:
    user_tags_embedding_dict = pickle.load(f)
with open('data/tag_embedding_dict.pkl', 'rb') as f:
    tag_embedding_dict = pickle.load(f)
with open('data/text_embedding_dict.pkl', 'rb') as f:
    text_embedding_dict = pickle.load(f)
loaded_data = pd.read_csv('data\\book_score.csv')
class BookRatingDataset(Dataset):
    def __init__(self, data, user_to_idx, book_to_idx, text_embedding_dict, tag_embedding_dict, user_tags_embedding_dict):
        self.data = data
        self.user_to_idx = user_to_idx
        self.book_to_idx = book_to_idx
        self.text_embedding_dict = text_embedding_dict
        self.user_tags_embedding_dict = user_tags_embedding_dict
        self.tag_embedding_dict = tag_embedding_dict

    def __len__(self):
        return len(self.data)

    def __getitem__(self, index):
        row = self.data.iloc[index]
        user = self.user_to_idx[row['User']]
        book = self.book_to_idx[row['Book']]
        rating = row['Rate'].astype('float32')
        text_embedding = self.text_embedding_dict.get(row['Book'])
        if pd.isna(row['Tag']):
            tag_embedding = torch.zeros(1, 768)
        else:
            tag_embedding = self.tag_embedding_dict.get(row.name)
        user_tags_embedding = self.user_tags_embedding_dict.get(row['User'])
        return user, book, rating, text_embedding, tag_embedding, user_tags_embedding

class MatrixFactorization(nn.Module):
    def __init__(self, num_users, num_books, embedding_dim, hidden_state):
        super(MatrixFactorization, self).__init__()
        self.user_embeddings = nn.Embedding(num_users, embedding_dim)
        self.book_embeddings = nn.Embedding(num_books, embedding_dim)
        self.linear_embedding = nn.Linear(hidden_state, embedding_dim)
        self.output = nn.Linear(embedding_dim * 5, 1)  # 输出层，考虑各类特征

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
        
def create_id_mapping(id_list):
    # 从ID列表中删除重复项并创建一个排序的列表
    unique_ids = sorted(set(id_list))
    
    # 创建将原始ID映射到连续索引的字典
    id_to_idx = {id: idx for idx, id in enumerate(unique_ids)}
    
    # 创建将连续索引映射回原始ID的字典
    idx_to_id = {idx: id for id, idx in id_to_idx.items()}
    
    return id_to_idx, idx_to_id

# 按用户分组计算NDCG
def compute_ndcg(group):
    true_ratings = group['true'].tolist()
    pred_ratings = group['pred'].tolist()
    return ndcg_score([true_ratings], [pred_ratings], k = 50)
user_ids = loaded_data['User'].unique()
book_ids = loaded_data['Book'].unique()

user_to_idx, idx_to_user = create_id_mapping(user_ids)
book_to_idx, idx_to_book = create_id_mapping(book_ids)

# 划分训练集和测试集
train_data, test_data = train_test_split(loaded_data, test_size=0.5, random_state=42)

# 创建训练集和测试集的数据集对象
train_dataset = BookRatingDataset(train_data, user_to_idx, book_to_idx, text_embedding_dict, tag_embedding_dict, user_tags_embedding_dict)
test_dataset = BookRatingDataset(test_data, user_to_idx, book_to_idx, text_embedding_dict, tag_embedding_dict, user_tags_embedding_dict)

# 创建训练集和测试集的数据加载器
train_dataloader = DataLoader(train_dataset, batch_size=4096, shuffle=True, drop_last = True)
test_dataloader = DataLoader(test_dataset, batch_size=4096, shuffle=False, drop_last = True)

num_users = loaded_data['User'].nunique()  
num_books = loaded_data['Book'].nunique() 
embedding_dim, hidden_state = 32, 768

model = MatrixFactorization(num_users, num_books, embedding_dim, hidden_state).to(device)
criterion = nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
# 设置训练的轮数和正则化参数
num_epochs = 20
lambda_u, lambda_b = 0.001, 0.001

# 训练循环
for epoch in range(num_epochs):
    model.train()  # 设置模型为训练模式
    total_loss_train, total_loss_test = 0.0, 0.0  # 初始化训练和测试的总损失

    # 遍历训练数据加载器
    for idx, (user_ids, book_ids, ratings, text_embedding, tag_embedding, user_tags_embedding) in tqdm(enumerate(train_dataloader)):
        # 使用user_ids, book_ids, ratings进行训练

        optimizer.zero_grad()  # 清零优化器的梯度
        # print(user_ids, book_ids, text_embedding, tag_embedding)
        # 模型预测
        predictions = model(user_ids.to(device), book_ids.to(device), text_embedding.squeeze(1).to(device), tag_embedding.squeeze(1).to(device), user_tags_embedding.squeeze(1).to(device))
        # 计算损失，包括预测评分与实际评分的均方误差，以及用户和书籍嵌入的L2正则化项
        loss = criterion(predictions, ratings.to(device)) + lambda_u * model.user_embeddings.weight.norm(2) + lambda_b * model.book_embeddings.weight.norm(2)
        
        loss.backward()  # 反向传播
        optimizer.step()  # 更新模型参数

        total_loss_train += loss.item()  # 累加当前批次的损失
        
        # if idx % 100 == 0:
        #     print(f'Step {idx}, Loss: {loss.item()}')

    output_loss_train = total_loss_train / (idx + 1)  # 计算平均训练损失

    results = []
    model.eval()  # 设置模型为评估模式

    with torch.no_grad():  # 在不计算梯度的上下文中进行预测
        # 遍历测试数据加载器
        for idx, (user_ids, item_ids, true_ratings, text_embedding, tag_embedding, user_tags_embedding) in enumerate(test_dataloader):
            # 模型预测
            pred_ratings = model(user_ids.to(device), item_ids.to(device), text_embedding.squeeze(1).to(device), tag_embedding.squeeze(1).to(device), user_tags_embedding.squeeze(1).to(device))

            # 计算测试损失
            loss = criterion(pred_ratings, ratings.to(device))
            total_loss_test += loss.item()
                    
            # 将结果转换为 numpy arrays
            user_ids_np = user_ids.long().cpu().numpy().reshape(-1, 1)
            pred_ratings_np = pred_ratings.cpu().numpy().reshape(-1, 1)
            true_ratings_np = true_ratings.numpy().reshape(-1, 1)

            # 将这三个 arrays 合并成一个 2D array
            batch_results = np.column_stack((user_ids_np, pred_ratings_np, true_ratings_np))

            # 将这个 2D array 添加到 results
            results.append(batch_results)

        # 将结果的 list 转换为一个大的 numpy array
        results = np.vstack(results)

        # 将结果转换为DataFrame
        results_df = pd.DataFrame(results, columns=['user', 'pred', 'true'])
        results_df['user'] = results_df['user'].astype(int)

        # 计算每个用户的NDCG评分
        # 计算每个用户的NDCG评分
        ndcg_scores = results_df.groupby('user', group_keys=False).apply(lambda group: compute_ndcg(group[['pred', 'true']]), include_groups=False)

        # 计算平均NDCG
        avg_ndcg = ndcg_scores.mean()
        print(f'Epoch {epoch}, Train loss: {output_loss_train}, Test loss:, {total_loss_test / (idx + 1)}, Average NDCG: {avg_ndcg}')