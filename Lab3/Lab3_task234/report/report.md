## Web 信息处理与应用 Lab3

### 小组成员

- PB22071400 杨建民 `<------Task1`
- PB22151796 莫环欣 `<------Task2&3&4`
- PB22051081 刘龙章 `<------Task4&FinalReport`

### 文件结构
可以在[睿课网](https://rec.ustc.edu.cn/share/58cc1e10-d47d-11ef-bf6b-af8a4905f5f5)下载到本实验的全部源码及生成文件的压缩包
lab3_1文件夹中为向量化处理后的数据，m3e-base文件夹中为嵌入模型m3e，report文件夹中为实验报告部分；Ask.py为基于dashscope库实现问答功能部分的源代码，Ask2.py为基于Langchain实现问答功能部分的源代码，dataload.py为数据提取部分的源代码，Search.py为数据检索部分的源代码

### 目录

[TOC]

### Task 1

#### 1.数据load

根据实验文档说明，使用 `langchain.document_loaders` 中的 `CSVLoader` 来加载的数据

```py
from langchain_community.document_loaders import CSVLoader

# Load CSV data
file_path = "law_data_3k.csv"
loader = CSVLoader(file_path=file_path)
data = loader.load()
```

load之后观察data的数据情况

<img src="lab3_assets/image-20250112173635869.png" alt="image-20250112173635869" style="zoom:33%;" />

共计3013组数据，而观察law_data_3k.csv实际共有近6000行，这是因为load操作把2400余条问答的问题和回答两项记在一起了，：

![74b201c7c3d57039b7dde98cab4b7f5](lab3_assets/74b201c7c3d57039b7dde98cab4b7f5.png)

如上图，一个data块里包括了问题和解答，而在csv里他们属于不同的行。

#### 2.数据分割

数据分割参考`langchain.text_splitter` 中的 `CharacterTextSplitter`,其中分割参数有下面这些选项：

```py
# Initialize text splitter
text_splitter = CharacterTextSplitter(
    separator="\n\n",        # Use paragraph separator
    chunk_size=1000,         # Set chunk size 
    chunk_overlap=100,      # Set overlap between chunks to 100 characters
    length_function=len,    # Use len to calculate text length
    is_separator_regex=False,
)
```

测试发现当分割符选择`\n\n`时，数据块分割后数量不变，说明文本里并没有`\n\n`,这个不能起到好的分割作用，而选择`\n`,的情况下块的数量会有所增长。

关于块大小的问题，选择不同`chunk size`的块进行测试，所得分块数量如下:

> chunk = 1000

<img src="lab3_assets/image-20250112174520689.png" alt="image-20250112174520689" style="zoom:50%;" />

> chunk = 500

<img src="lab3_assets/0dda3631e0b7c277539009532006bb7.png" alt="0dda3631e0b7c277539009532006bb7" style="zoom: 50%;" />

> chunk = 300 

<img src="lab3_assets/07c3d7522a6292f4616d2f2aab686e8.png" alt="07c3d7522a6292f4616d2f2aab686e8" style="zoom:50%;" />

> chunk = 200

<img src="lab3_assets/366559ac8746dae715bef5935cec37e.png" alt="366559ac8746dae715bef5935cec37e" style="zoom:50%;" />

> chunk = 150 

<img src="lab3_assets/64cbeacecf351b83883ace688fc1ff7.png" alt="64cbeacecf351b83883ace688fc1ff7" style="zoom:50%;" />

分块100时会有提示分块太小，根据`csv`数据分布，个人觉得选则`200`块大小比较合适.

#### 3. 向量化处理与入库

选取实验文档里的`m3e-base`嵌入模型构建向量，把这个模型部署在本地后封装在`MyEmbeddingFunction`里作为参数传给`chroma`，`chroma`将`document`里的数据向量化后存放在建立的数据库里：
```py

class MyEmbeddingFunction(EmbeddingFunction):
     def embed_documents(self, texts: Documents) -> Embeddings:
        # 使用 tqdm 显示嵌入进度条
        embeddings = [
            model.encode(text, convert_to_numpy=True) for text in tqdm(texts, desc="Embedding Texts", unit="text")
        ]
        # 返回嵌入结果
        return [embedding.tolist() for embedding in embeddings]

# Load pre-trained SentenceTransformer model
model = SentenceTransformer('D:/2024 fall/web/lab/实验三/m3e-base')

```

```py
try:
    # Chroma expects an embedding function, passing MyEmbeddingFunction as the embedding function
    persist_directory = "./chroma_data_200"
    db = Chroma.from_documents(
        documents, 
        MyEmbeddingFunction(),
        persist_directory=persist_directory  
    )
    print("Chroma database saved")
except Exception as e:
    print(f"Error saving Chroma database: {e}")

```

最后运行结果

![b7afc1a8ca966a809284ff691e07561](lab3_assets/b7afc1a8ca966a809284ff691e07561.png)

![image-20250112175629586](lab3_assets/image-20250112175629586.png)

### Task 2

基于任务一中入库后的数据，实现了一个简单的检索方法。

如果直接调用`m3e-base`模型进行相似性搜索，得到的效果并不太好，这里通过观察数据的基本格式，发现响应中可能包含`问题-回答`、`回答`、`问题`三种情况，基于此新增两条筛选规则试图筛选掉仅包含`问题`的无效信息：

- 总字数不少于`35`
- 响应中包含换行符

两条规则满足其一即可。

<div style="display: flex; justify-content: space-between; width: 100%;">
    <img src="./lab3_assets/1.png" style="width: 49%;" />
    <img src="./lab3_assets/111.png" style="width: 49%;" />
</div>

左边是筛选前，右边是筛选后。这里可能还不太明显，让我们来看看另一个问题

<div style="display: flex; justify-content: space-between; width: 100%;">
    <img src="./lab3_assets/2.png" style="width: 49%;" />
    <img src="./lab3_assets/22.png" style="width: 49%;" />
</div>

可以看到成功过滤掉了几条无用提问

```py
    def get_docs(self, query):
        embedding_function = MyEmbeddingFunction()
        # 数据库
        persist_directory = "lab3_1\chroma_data_300"
        # 加载 Chroma 数据库
        db = Chroma(
            persist_directory=persist_directory,
            embedding_function=embedding_function,
        )

        def fetch_docs(query, num_results):
            try:
                docs = db.similarity_search(query, num_results)
                res = ""
                j = 0
                if docs:
                    for i, doc in enumerate(docs):
                        # 筛选输出的结果
                        if len(doc.page_content) >= 35 or ("\n" in doc.page_content):
                            doc_content = (
                                doc.page_content
                                if doc.page_content[:5] != "data:"
                                else doc.page_content[6:]
                            )
                            res = res + f"Doc_{j + 1}:" + doc_content + "\n"
                            j += 1
                return res, j
            except Exception as e:
                print(f"Error during similarity search: {e}")
                return "", 0

        # 首先尝试获取前10个相似文档
        res, count = fetch_docs(query, 10)

        # 如果结果少于5个，再尝试获取前20个相似文档
        if count < 5:
            res, count = fetch_docs(query, 20)

        return res
```

之后可以直接调用该方法获取问题的相似检索数据

```py
print(MyEmbeddingFunction().get_docs("没有赡养老人就无法继承财产吗？"))
```

### Task 3

经过试验，初步确定了以下`Prompt`

```py
identity = "你是专业的法律知识问答助手，必须严谨地按要求回答用户的提问。\
用户会向你提供参考文档（以Doc_{{i}}命名，包含问题与回答，请直接忽略仅包含问题的片段。），\
如果回答时你需要引用文档请直接叙述其中内容，\
不允许在回答中包含文档编号或提到用户提供了文档（这对用户不可见）。"
template = """请结合Context中文档的上下文片段来回答问题，禁止根据常识或其它已知信息回答问题。\
如果你不知道答案，直接简明扼要地回答“未找到相关答案”。
Question: {question}
Context: {context}
Answer:
"""
```

在阅读通义千问的官方手册时，发现可以仅使用其提供的`dashscope`库完成我们该部分的任务，对于问题`谁可以申请撤销监护人的监护资格？`的回答效果也还不错（`Qwen-plus`）
![alt text](./lab3_assets/11.png)

而由于本次实验要求基于`Langchain`实现，于是又阅读了`Langchain`的手册，写了第二版代码（`Qwen-turbo`），并要求其回答`借款人去世，继承人是否应履行偿还义务？`
![alt text](./lab3_assets/12.png)

上面两个问题依照的检索数据可以参考上一小节（`Task 2`），而对于问题`没有赡养老人就无法继承财产吗？`，虽然检索得到的数据中并没有直接相关的答案，大模型也能正确地进行回答（第二版），并且没有透露出我们在中间层为用户提供了文档

![alt text](./lab3_assets/33.png)
![alt text](./lab3_assets/333-1.png)

两个库的使用方法其实差别不大，区别在于构建消息与模型传参的接口。对于`dashscope`，可以这样使用

```py
from dashscope import Generation
# 构建消息
messages = [
    {"role": "system", "content": identity},
    {"role": "user", "content": template.format(question=question, context=knowledges)},
]

# 调用大模型
response = Generation.call(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    model="qwen-plus",
    messages=messages,
    result_format="message",
)
# 处理响应
if response.status_code == 200:
    answer = response.output.choices[0].message.content
    # 处理文件名，去除特殊字符
    file_name = re.sub(r'[\\/*?:"<>|]', "", question) + ".txt"
    print(answer)
    answer = messages + "\n\n" + answer
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(answer)
else:
    print(f"HTTP返回码：{response.status_code}")
    print(f"错误码：{response.code}")
    print(f"错误信息：{response.message}")
    print(
        "请参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/error-code"
    )
```

而对于`Langchain`，可以这样使用

```py
from langchain_community.chat_models.tongyi import ChatTongyi
from langchain_core.messages import HumanMessage, SystemMessage
# 构建消息
messages = [
    SystemMessage(content=identity),
    HumanMessage(content=template.format(question=question, context=knowledges)),
]

chatLLM = ChatTongyi(streaming=True, dashscope_api_key=DASHSCOPE_API_KEY)
response = chatLLM.invoke(messages)

# 处理响应
answer = response.content
file_name = re.sub(r'[\\/*?:"<>|]', "", question) + "_v2.txt"
with open(file_name, "w", encoding="utf-8") as file:
    for message in messages:
        if isinstance(message, SystemMessage):
            role = "System"
        elif isinstance(message, HumanMessage):
            role = "Human"
        else:
            role = "Unknown"
        file.write(f"{role}: {message.content}\n")
    file.write("\n\n")
    file.write(answer)
```
### Task 4

在原有Prompt上加上“文档中只要有具体的法律名称、法条、法律条款等信息，直接引用法律原文作为依据，但不允许在回答中包含文档编号或提到用户提供了文档。请确保回答准确、详细，并且完全基于提供的文档内容。”后，大模型给出的回答有所完善。
以下是同样的三个问题使用两种不同的Prompt的对比（上图为原Prompt，下图为改进后的Prompt）：
- 问题1（借款人去世，继承人是否应履行偿还义务？）
<div style="display: block; width: 100%;">
    <img src="./lab3_assets/q1l.png" style="width: 100%; margin-bottom: 10px;" />
    <img src="./lab3_assets/q1r.png" style="width: 100%;" />
</div>
- 问题2（如何通过法律手段应对民间借贷纠纷？）
<div style="display: block; width: 100%;">
    <img src="./lab3_assets/q2l.png" style="width: 100%; margin-bottom: 10px;" />
    <img src="./lab3_assets/q2r.png" style="width: 100%;" />
</div>
- 问题5（你现在是一个精通中国法律的法官，请对以下案件做出分析...）
<div style="display: block; width: 100%;">
    <img src="./lab3_assets/q5l.png" style="width: 100%; margin-bottom: 10px;" />
    <img src="./lab3_assets/q5r.png" style="width: 100%;" />
</div>
可以看出，优化后的 Prompt 使得回答内容更加丰富，引用的法律原文也使得回答更具说服力和权威性。

