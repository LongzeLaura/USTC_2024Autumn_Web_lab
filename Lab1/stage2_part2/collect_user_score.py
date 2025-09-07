import pandas as pd

# 读取 CSV 文件
df = pd.read_csv('data/book_score.csv')

# 处理标签列，填充空值为 ''
df['Tag'] = df['Tag'].fillna('')

# 按用户ID分组，并将每个用户的标签汇总到一个集合中
user_tags = df.groupby('User')['Tag'].apply(lambda tags: set(','.join(tags).split(','))).reset_index()

# 将标签集合转换为字符串格式
user_tags['Tag'] = user_tags['Tag'].apply(lambda tags: str(tags))

# 重命名列名为 User 和 Tags
user_tags.columns = ['User', 'Tags']

# 保存到新的 CSV 文件
user_tags.to_csv('data/user_tags.csv', index=False)

print("新文件已生成：data/user_tags.csv")