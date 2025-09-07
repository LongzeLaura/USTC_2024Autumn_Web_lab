import os
import sys
import random
from time import time

import pandas as pd
from tqdm import tqdm
import torch.nn as nn
import torch.optim as optim


from model.Embedding_based import Embedding_based
from my_parser.parser_Embedding_based import *
from utils.log_helper import *
from utils.metrics import *
from utils.model_helper import *
from data_loader.loader_Embedding_based import DataLoader


def evaluate(model, dataloader, Ks, device):
    """
    评估模型在测试集上的表现。

    参数:
    - model: 要评估的模型
    - dataloader: 数据加载器，包含训练和测试数据
    - Ks: 评估的K值列表
    - device: 设备（CPU或GPU）

    返回:
    - cf_scores: 评分矩阵
    - metrics_dict: 评估指标字典
    """
    test_batch_size = dataloader.test_batch_size
    train_user_dict = dataloader.train_user_dict
    test_user_dict = dataloader.test_user_dict

    model.eval()

    user_ids = list(test_user_dict.keys())
    user_ids_batches = [
        user_ids[i : i + test_batch_size]
        for i in range(0, len(user_ids), test_batch_size)
    ]
    user_ids_batches = [torch.LongTensor(d) for d in user_ids_batches]

    n_items = dataloader.n_items
    item_ids = torch.arange(n_items, dtype=torch.long).to(device)

    cf_scores = []
    metric_names = ["precision", "recall", "ndcg"]
    metrics_dict = {k: {m: [] for m in metric_names} for k in Ks}

    with tqdm(total=len(user_ids_batches), desc="Evaluating Iteration") as pbar:
        for batch_user_ids in user_ids_batches:
            batch_user_ids = batch_user_ids.to(device)

            with torch.no_grad():
                batch_scores = model(
                    batch_user_ids, item_ids, is_train=False
                )  # (n_batch_users, n_items)

            batch_scores = batch_scores.cpu()
            batch_metrics = calc_metrics_at_k(
                batch_scores,
                train_user_dict,
                test_user_dict,
                batch_user_ids.cpu().numpy(),
                item_ids.cpu().numpy(),
                Ks,
                device,
            )

            cf_scores.append(batch_scores.numpy())
            for k in Ks:
                for m in metric_names:
                    metrics_dict[k][m].append(batch_metrics[k][m])
            pbar.update(1)

    cf_scores = np.concatenate(cf_scores, axis=0)
    for k in Ks:
        for m in metric_names:
            metrics_dict[k][m] = np.concatenate(metrics_dict[k][m]).mean()
    return cf_scores, metrics_dict


def train(args):
    # seed
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)

    log_save_id = create_log_id(args.save_dir)
    logging_config(
        folder=args.save_dir, name="log{:d}".format(log_save_id), no_console=False
    )
    logging.info(args)

    # GPU / CPU
    device = (
        torch.device("cuda:" + str(args.gpu_id)) if args.cuda else torch.device("cpu")
    )

    # load data
    data = DataLoader(args, logging)

    # construct model & optimizer   构建模型和优化器
    model = Embedding_based(
        args, data.n_users, data.n_items, data.n_entities, data.n_relations
    )
    if args.use_pretrain == 1:
        model = load_model(model, args.pretrain_model_path)

    model.to(device)
    logging.info(model)

    optimizer = optim.Adam(model.parameters(), lr=args.lr)

    # initialize metrics   初始化评估指标
    best_epoch = -1
    best_recall = 0

    Ks = eval(args.Ks)
    k_min = min(Ks)
    k_max = max(Ks)

    epoch_list = []
    metrics_list = {k: {"precision": [], "recall": [], "ndcg": []} for k in Ks}

    # train model
    for epoch in range(1, args.n_epoch + 1):
        model.train()

        # train kg & cf    训练知识图谱和协同过滤模型
        time1 = time()
        total_loss = 0
        n_batch = data.n_cf_train // data.cf_batch_size + 1

        for iter in range(1, n_batch + 1):
            time2 = time()
            cf_batch_user, cf_batch_pos_item, cf_batch_neg_item = (
                data.generate_cf_batch(data.train_user_dict, data.cf_batch_size)
            )
            kg_batch_head, kg_batch_relation, kg_batch_pos_tail, kg_batch_neg_tail = (
                data.generate_kg_batch(
                    data.kg_dict, data.kg_batch_size, data.n_entities
                )
            )

            cf_batch_user = cf_batch_user.to(device)
            cf_batch_pos_item = cf_batch_pos_item.to(device)
            cf_batch_neg_item = cf_batch_neg_item.to(device)

            kg_batch_head = kg_batch_head.to(device)
            kg_batch_relation = kg_batch_relation.to(device)
            kg_batch_pos_tail = kg_batch_pos_tail.to(device)
            kg_batch_neg_tail = kg_batch_neg_tail.to(device)

            batch_loss = model(
                cf_batch_user,
                cf_batch_pos_item,
                cf_batch_neg_item,
                kg_batch_head,
                kg_batch_relation,
                kg_batch_pos_tail,
                kg_batch_neg_tail,
                is_train=True,
            )

            if np.isnan(batch_loss.cpu().detach().numpy()):
                logging.info(
                    "ERROR: Epoch {:04d} Iter {:04d} / {:04d} Loss is nan.".format(
                        epoch, iter, n_batch
                    )
                )
                sys.exit()

            batch_loss.backward()
            optimizer.step()
            optimizer.zero_grad()
            total_loss += batch_loss.item()

            # if (iter % args.print_every) == 0:
            #    logging.info(
            #        "KG & CF Training: Epoch {:04d} Iter {:04d} / {:04d} | Time {:.1f}s | Iter Loss {:.4f} | Iter Mean Loss {:.4f}".format(
            #            epoch,
            #            iter,
            #            n_batch,
            #            time() - time2,
            #            batch_loss.item(),
            #            total_loss / iter,
            #        )
            #    )
        logging.info(
            "KG & CF Training: Epoch {:04d} Total Iter {:04d} | Total Time {:.1f}s | Iter Mean Loss {:.4f}".format(
                epoch, n_batch, time() - time1, total_loss / n_batch
            )
        )

        # evaluate cf
        if (epoch % args.evaluate_every) == 0 or epoch == args.n_epoch:
            time3 = time()
            _, metrics_dict = evaluate(model, data, Ks, device)
            logging.info(
                "CF Evaluation: Epoch {:04d} | Total Time {:.1f}s | Precision [{:.4f}, {:.4f}], Recall [{:.4f}, {:.4f}], NDCG [{:.4f}, {:.4f}]".format(
                    epoch,
                    time() - time3,
                    metrics_dict[k_min]["precision"],
                    metrics_dict[k_max]["precision"],
                    metrics_dict[k_min]["recall"],
                    metrics_dict[k_max]["recall"],
                    metrics_dict[k_min]["ndcg"],
                    metrics_dict[k_max]["ndcg"],
                )
            )

            epoch_list.append(epoch)
            for k in Ks:
                for m in ["precision", "recall", "ndcg"]:
                    metrics_list[k][m].append(metrics_dict[k][m])
            best_recall, should_stop = early_stopping(
                metrics_list[k_min]["recall"], args.stopping_steps
            )

            if should_stop:
                break

            if metrics_list[k_min]["recall"].index(best_recall) == len(epoch_list) - 1:
                save_model(model, args.save_dir, log_save_id, epoch, best_epoch)
                logging.info("Save model on epoch {:04d}!".format(epoch))
                best_epoch = epoch

    # save metrics
    metrics_df = [epoch_list]
    metrics_cols = ["epoch_idx"]
    for k in Ks:
        for m in ["precision", "recall", "ndcg"]:
            metrics_df.append(metrics_list[k][m])
            metrics_cols.append("{}@{}".format(m, k))
    metrics_df = pd.DataFrame(metrics_df).transpose()
    metrics_df.columns = metrics_cols
    metrics_df.to_csv(args.save_dir + "/metrics.tsv", sep="\t", index=False)

    # print best metrics
    best_metrics = (
        metrics_df.loc[metrics_df["epoch_idx"] == best_epoch].iloc[0].to_dict()
    )
    logging.info(
        "Best CF Evaluation: Epoch {:04d} | Precision [{:.4f}, {:.4f}], Recall [{:.4f}, {:.4f}], NDCG [{:.4f}, {:.4f}]".format(
            int(best_metrics["epoch_idx"]),
            best_metrics["precision@{}".format(k_min)],
            best_metrics["precision@{}".format(k_max)],
            best_metrics["recall@{}".format(k_min)],
            best_metrics["recall@{}".format(k_max)],
            best_metrics["ndcg@{}".format(k_min)],
            best_metrics["ndcg@{}".format(k_max)],
        )
    )

    # NOTE: 新增，自动绘图
    # 调用 eval_gh.py 生成折线图
    metrics_file = args.save_dir + "/metrics.tsv"
    os.system(f"python eval_gh.py {metrics_file} {args.save_dir}")


def predict(args):  # 使用训练好的模型进行预测
    # GPU / CPU
    device = (
        torch.device("cuda:" + str(args.gpu_id)) if args.cuda else torch.device("cpu")
    )

    # load data
    data = DataLoader(args, logging)

    # load model
    model = Embedding_based(
        args, data.n_users, data.n_items, data.n_entities, data.n_relations
    )
    model = load_model(model, args.pretrain_model_path)
    model.to(device)

    # predict
    """
    parser.add_argument('--Ks', nargs='?', default='[5, 10]',
                        help='Calculate metric@K when evaluating.')
    """
    # NOTE: 默认值已经设置好了，可以直接运行来评估 NDCG@k_min 和 NDCG@k_max Recall@k_min 和 Recall@k_max
    Ks = eval(args.Ks)
    k_min = min(Ks)
    k_max = max(Ks)

    cf_scores, metrics_dict = evaluate(model, data, Ks, device)
    np.save(args.save_dir + "cf_scores.npy", cf_scores)
    print(
        "CF Evaluation: Precision [{:.4f}, {:.4f}], Recall [{:.4f}, {:.4f}], NDCG [{:.4f}, {:.4f}]".format(
            metrics_dict[k_min]["precision"],
            metrics_dict[k_max]["precision"],
            metrics_dict[k_min]["recall"],
            metrics_dict[k_max]["recall"],
            metrics_dict[k_min]["ndcg"],
            metrics_dict[k_max]["ndcg"],
        )
    )


"""
@note: 这个代码使用Embedding_based模型，同路径下另一个使用KG_free模型
       两段代码结构上区别不大，主要是模型实现不同（后者是基础方法，前者是知识2感知推荐方法，为完成必做6需要分别跑一遍）
       详见model/Embedding_based.py里的注释
       如果有其它需求，参数可以点进parse_args()里修改（看default参数）
@note: 实际上只需要看根目录下的两个文件和model文件夹下的两个文件，其他的影响不大

@note: 如果本代码运行出错，最大可能是在./model/Embedding_based.py中（最可能出错的地方已经标注）

@note: “多任务方式更新” 已经在model/Embedding_based.py里 的calc_loss()方法里实现了 <-- loss = kg_loss + cf_loss


@note: 默认文件配置在./data_loader/loader_base.py里(数据文件夹路径依然去parse_args()里改（可以不改直接用默认））

@note: 在Embedding_based的代码中，使用了相加进行注入，更换二跳之后可以测试一下相乘（记得同时修改下面calc_score的计算方式）

@note: TransE与TransR可以在parse_args里修改默认值
    parser.add_argument(
        "--KG_embedding_type",
        type=str,
        default="TransE",
        help="Specify the type of the KG embedding from {TransE, TransR}.",
    )

"""
if __name__ == "__main__":
    # FIXME: 运行前先检查 baseline\data\Douban\kg_final.txt 文件是否存在，同时逐个文件点开，看库是否都成功import
    args = parse_args()  # 传参，默认参数都配置好了，直接运行就行
    train(args)  # 训练（已综合了评估与绘图，无需再运行下面的评估）
    # predict(args) # 评估 
