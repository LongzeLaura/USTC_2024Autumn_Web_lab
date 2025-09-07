import os


def generate_tree(root_dir, prefix=""):
    tree = []
    items = sorted(os.listdir(root_dir))
    for index, item in enumerate(items):
        path = os.path.join(root_dir, item)
        connector = "├── " if index < len(items) - 1 else "└── "
        tree.append(f"{prefix}{connector}{item}")
        if os.path.isdir(path):
            extension = "│   " if index < len(items) - 1 else "    "
            tree.extend(generate_tree(path, prefix + extension))
    return tree


def main():
    root_dir = r"D:\Code\WebLab\Lab3_task234\Lab3_task234"  # 替换为你要生成树状结构的目录路径
    tree = generate_tree(root_dir)
    print(".")
    for line in tree:
        print(line)


if __name__ == "__main__":
    main()
