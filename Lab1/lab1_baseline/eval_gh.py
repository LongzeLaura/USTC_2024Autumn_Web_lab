import pandas as pd
import matplotlib.pyplot as plt
import sys
import os


def plot_metrics(metrics_file, output_dir):
    """
    如果折线太过相近，可以注释掉部分代码，一次只画一条线
    """
    # 读取评估指标数据
    metrics_df = pd.read_csv(metrics_file, sep="\t")

    # 提取指标数据
    epochs = metrics_df["epoch_idx"]
    recall_5 = metrics_df["recall@5"]
    ndcg_5 = metrics_df["ndcg@5"]
    recall_10 = metrics_df["recall@10"]
    ndcg_10 = metrics_df["ndcg@10"]

    # 绘制 Recall 折线图
    plt.figure()
    plt.plot(epochs, recall_5, label="Recall@5", color="blue")
    plt.plot(epochs, recall_10, label="Recall@10", color="green")
    plt.xlabel("Epoch")
    plt.ylabel("Recall")
    plt.title("Recall over Epochs")
    plt.legend()
    plt.savefig(f"{output_dir}/recall_over_epochs.png")

    # 绘制 NDCG 折线图
    plt.figure()
    plt.plot(epochs, ndcg_5, label="NDCG@5", color="blue")
    plt.plot(epochs, ndcg_10, label="NDCG@10", color="green")
    plt.xlabel("Epoch")
    plt.ylabel("NDCG")
    plt.title("NDCG over Epochs")
    plt.legend()
    plt.savefig(f"{output_dir}/ndcg_over_epochs.png")


if __name__ == "__main__":
    test = False
    if test:
        # 使用提供的测试数据进行测试
        test_data = """epoch_idx\trecall@5\tndcg@5\trecall@10\tndcg@10
1\t0.1\t0.15\t0.2\t0.25
2\t0.12\t0.18\t0.22\t0.28
3\t0.14\t0.2\t0.24\t0.3
4\t0.16\t0.22\t0.26\t0.32
5\t0.18\t0.24\t0.28\t0.34
6\t0.2\t0.26\t0.3\t0.36
7\t0.22\t0.28\t0.32\t0.38
8\t0.24\t0.3\t0.34\t0.4
9\t0.26\t0.32\t0.36\t0.42
10\t0.28\t0.34\t0.38\t0.44"""

        # 将测试数据写入临时文件
        metrics_file = "test_metrics.tsv"
        with open(metrics_file, "w") as f:
            f.write(test_data)

        # 设置输出目录
        output_dir = "."

        # 调用绘图函数
        plot_metrics(metrics_file, output_dir)

        # 删除临时文件
        os.remove(metrics_file)
    else:
        metrics_file = sys.argv[1]
        output_dir = sys.argv[2]
        plot_metrics(metrics_file, output_dir)
