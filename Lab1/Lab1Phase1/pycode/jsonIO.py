import json


class jsonIO:

    def __init__(self, LDJSON=1, STJSON=2, CALLED=3):
        self.LDJSON = LDJSON  # load
        self.STJSON = STJSON  # store
        self.CALLED = CALLED  # called

    def jsonIO(self, mode=0, inputfile=None, output_file=None, outdata=None):
        if mode == self.LDJSON:
            with open(inputfile, "r", encoding="utf-8") as file:
                data = json.load(file)
            return data
        elif mode == self.STJSON:
            # 在存储之前，先遍历所有的key，将value列表长度更短的排在前面（便于后续的布尔检索）
            sorted_data = {
                k: v for k, v in sorted(outdata.items(), key=lambda item: len(item[1]))
            }
            with open(output_file, "w", encoding="utf-8") as file:
                json.dump(sorted_data, file, ensure_ascii=False, indent=4)
        elif mode == self.CALLED:
            sorted_data = {
                k: v for k, v in sorted(outdata.items(), key=lambda item: len(item[1]))
            }
            return sorted_data
