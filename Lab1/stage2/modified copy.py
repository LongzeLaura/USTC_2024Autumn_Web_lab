import torch
import numpy as np
import pandas as pd
from torch import nn
from tqdm import tqdm
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.metrics import ndcg_score

# 设置设备（GPU 或 CPU）
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# 数据预处理部分
class DataPreprocessor:
    def __init__(self, file_path, min_ratings_per_user=5, min_ratings_per_book=5):
        self.file_path = file_path
        self.min_ratings_per_user = min_ratings_per_user
        self.min_ratings_per_book = min_ratings_per_book
        self.loaded_data = self.load_data()

    def load_data(self):
        # 加载书籍评分数据
        data = pd.read_csv(self.file_path)
        print(data)
        data['Hour'] = pd.to_datetime(data['Time']).dt.hour
        print(data)
        data['DayOfWeek'] = pd.to_datetime(data['Time']).dt.dayofweek
        print(data)
        return data

    def remove_low_rating_users_books(self, data):
        user_rating_counts = data['User'].value_counts()
        book_rating_counts = data['Book'].value_counts()
        valid_users = user_rating_counts[user_rating_counts >= self.min_ratings_per_user].index
        valid_books = book_rating_counts[book_rating_counts >= self.min_ratings_per_book].index
        return data[data['User'].isin(valid_users) & data['Book'].isin(valid_books)]

    def remove_high_low_avg_users(self, data, low_threshold=1, high_threshold=4):
        user_avg_ratings = data.groupby('User')['Rate'].mean()
        extreme_users = user_avg_ratings[(user_avg_ratings < low_threshold) | (user_avg_ratings > high_threshold)].index
        return data[~data['User'].isin(extreme_users)]

    def preprocess(self):
        train_data, test_data = train_test_split(self.loaded_data, test_size=0.5, random_state=42)
        train_data = self.remove_high_low_avg_users(train_data)
        train_data = self.remove_low_rating_users_books(train_data)
        return train_data, test_data
    
    def create_id_mapping(self, data):
        # 对整个数据集（而不是仅仅是训练集）进行 ID 映射
        user_ids = data['User'].unique()
        book_ids = data['Book'].unique()
        user_to_idx = {user: idx for idx, user in enumerate(sorted(user_ids))}
        book_to_idx = {book: idx for idx, book in enumerate(sorted(book_ids))}
        idx_to_user = {idx: user for user, idx in user_to_idx.items()}
        idx_to_book = {idx: book for book, idx in book_to_idx.items()}
        return user_to_idx, idx_to_user, book_to_idx, idx_to_book

# 数据集类
class BookRatingDataset(Dataset):
    def __init__(self, data, user_to_idx, book_to_idx):
        self.data = data
        self.user_to_idx = user_to_idx
        self.book_to_idx = book_to_idx

    def __len__(self):
        return len(self.data)

    def __getitem__(self, index):
        row = self.data.iloc[index]
        user = self.user_to_idx[row['User']]
        book = self.book_to_idx[row['Book']]
        rating = row['Rate'].astype('float32')
        hour = row['Hour'].astype('int64')  # 将小时转换为整数类型
        day_of_week = row['DayOfWeek'].astype('int64')  # 将星期几转换为整数类型
        return user, book, rating, hour, day_of_week


# 矩阵分解模型
class MatrixFactorization(nn.Module):
    def __init__(self, num_users, num_books, embedding_dim):
        super(MatrixFactorization, self).__init__()
        self.user_embeddings = nn.Embedding(num_users, embedding_dim)
        self.book_embeddings = nn.Embedding(num_books, embedding_dim)
        self.hour_embedding = nn.Embedding(24, embedding_dim)  # 24小时嵌入
        self.dayofweek_embedding = nn.Embedding(7, embedding_dim)  # 7天的星期几嵌入
        self.output = nn.Linear(embedding_dim * 4, 1)  # 输出层，考虑用户、书籍、时间特征

    def forward(self, user, book, hour, day_of_week):
        user_embedding = self.user_embeddings(user)
        book_embedding = self.book_embeddings(book)
        hour_embedding = self.hour_embedding(hour)
        day_of_week_embedding = self.dayofweek_embedding(day_of_week)
        # 合并用户、书籍、时间相关特征的嵌入向量
        combined_embedding = torch.cat([user_embedding, book_embedding, hour_embedding, day_of_week_embedding ], dim=1)
        return self.output(combined_embedding).squeeze()


# 训练和评估封装
class ModelTrainer:
    def __init__(self, model, train_dataloader, test_dataloader, criterion, optimizer):#, scheduler):
        self.model = model
        self.train_dataloader = train_dataloader
        self.test_dataloader = test_dataloader
        self.criterion = criterion
        self.optimizer = optimizer
        #self.scheduler = scheduler 

    def train_epoch(self):
        self.model.train()
        total_loss_train = 0.0
        for idx, (user_ids, book_ids, ratings, hour, day_of_week) in tqdm(enumerate(self.train_dataloader)):
            self.optimizer.zero_grad()
            predictions = self.model(user_ids.to(device), book_ids.to(device), hour.to(device), day_of_week.to(device))
            loss = self.criterion(predictions, ratings.to(device))
            loss.backward()
            self.optimizer.step()
            total_loss_train += loss.item()
        return total_loss_train

    def evaluate(self):
        self.model.eval()
        total_loss_test = 0.0
        results = []
        with torch.no_grad():
            for idx, (user_ids, item_ids, true_ratings, hour, day_of_week) in enumerate(self.test_dataloader):
                pred_ratings = self.model(user_ids.to(device), item_ids.to(device), hour.to(device), day_of_week.to(device))
                loss = self.criterion(pred_ratings, true_ratings.to(device))
                total_loss_test += loss.item()

                user_ids_np = user_ids.long().cpu().numpy().reshape(-1, 1)
                pred_ratings_np = pred_ratings.cpu().numpy().reshape(-1, 1)
                true_ratings_np = true_ratings.numpy().reshape(-1, 1)
                batch_results = np.column_stack((user_ids_np, pred_ratings_np, true_ratings_np))
                results.append(batch_results)

        results = np.vstack(results)
        results_df = pd.DataFrame(results, columns=['user', 'pred', 'true'])
        results_df = results_df[['user', 'pred', 'true']]

        ndcg_scores = results_df.groupby('user')[['pred', 'true']].apply(self.compute_ndcg)
        avg_ndcg = ndcg_scores.mean()

        return total_loss_test, avg_ndcg

    def compute_ndcg(self, group):
        true_ratings = group['true'].tolist()
        pred_ratings = group['pred'].tolist()
        return ndcg_score([true_ratings], [pred_ratings], k=50)

    def train(self, num_epochs):
        for epoch in range(num_epochs):
            total_loss_train = self.train_epoch()
            total_loss_test, avg_ndcg = self.evaluate()

            print(f'Epoch {epoch+1}, Train loss: {total_loss_train / len(self.train_dataloader)}, '
                  f'Test loss: {total_loss_test / len(self.test_dataloader)}, Average NDCG: {avg_ndcg}')

            #self.scheduler.step(total_loss_test)  # 调用学习率调度器


# 主函数
def main():
    # 数据预处理
    data_processor = DataPreprocessor('data\\book_score.csv')
    train_data, test_data = data_processor.preprocess()

    # ID 映射：对整个数据集进行 ID 映射
    user_to_idx, idx_to_user, book_to_idx, idx_to_book = data_processor.create_id_mapping(data_processor.loaded_data)   # idx_to_book,idx_to_tag  实际上没有用到

    # 创建数据集
    train_dataset = BookRatingDataset(train_data, user_to_idx, book_to_idx)
    test_dataset = BookRatingDataset(test_data, user_to_idx, book_to_idx)

    # 数据加载器
    train_dataloader = DataLoader(train_dataset, batch_size=4096, shuffle=True, drop_last=True)
    test_dataloader = DataLoader(test_dataset, batch_size=4096, shuffle=False, drop_last=True)

    # 创建模型
    num_users = len(user_to_idx)
    num_books = len(book_to_idx)
    embedding_dim = 32
    model = MatrixFactorization(num_users, num_books, embedding_dim).to(device)

    # 损失函数和优化器
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

    # 训练与评估
    trainer = ModelTrainer(model, train_dataloader, test_dataloader, criterion, optimizer)
    trainer.train(num_epochs=20)

if __name__ == "__main__":
    main()