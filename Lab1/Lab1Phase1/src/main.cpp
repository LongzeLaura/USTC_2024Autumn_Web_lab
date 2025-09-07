#include "index_compression.hpp"
using json = nlohmann::json;

int main()
{
        // 打开CSV文件
    std::ifstream file("./DataBase/selected_book_top_1200_data_tag.csv");
    if (!file.is_open()) {
        std::cerr << "无法打开文件" << std::endl;
        return 1;
    }

    std::string line;
    std::regex number_regex(R"(\d+)"); // 正则表达式匹配整数
    int* id_list = new int[2400];
    int count = 0;
    // 读取每一行
    while (std::getline(file, line)) {
        std::istringstream line_stream(line);
        std::string cell;

        // 读取行头部分
        if (std::getline(line_stream, cell, ',')) {
            std::smatch match;
            if (std::regex_search(cell, match, number_regex)) {
                int number = std::stoi(match.str());
                id_list[count] = number;
                count++;
            } 
        }
        
    }

    file.close();
    std::ifstream file1("./DataBase/selected_movie_top_1200_data_tag.csv");
    if (!file1.is_open()) {
        std::cerr << "无法打开文件" << std::endl;
        return 1;
    }


    // 读取每一行
    while (std::getline(file1, line)) {
        std::istringstream line_stream(line);
        std::string cell;

        // 读取行头部分
        if (std::getline(line_stream, cell, ',')) {
            std::smatch match;
            if (std::regex_search(cell, match, number_regex)) {
                int number = std::stoi(match.str());
                id_list[count] = number;
                count++;
            } 
        }
        
    }

    file.close();
    std::sort(id_list, id_list + count);
    // 使用两种压缩办法分别压缩倒排索引
    std::map<std::string, compressed_item>   index = index_compression("./DataBase/movie_IIT.json",id_list,count);
    std::map<std::string, std::string> VBCode_index = VBCode_compression("./DataBase/movie_IIT.json");

    // 将index转换为json对象
    std::string index_ids;
    json index_json;
    for (const auto& pair : index) {
        index_json[pair.first] = {
            {"is_compressed", pair.second.is_compressed},
            {"uncompressed_id", pair.second.uncompressed_id}
        };
        if(pair.second.uncompressed_id.size() == 0)
        {
            index_ids += pair.second.compressed_id;
        }
    }
    // 将VBCode_index转换为json对象
    std::string VBCode_index_ids;
    json VBCode_index_json;
    int sum = 0;
    for (const auto& pair : VBCode_index) {
        VBCode_index_json[pair.first] = pair.second.size();
        sum += pair.second.size();
        VBCode_index_ids += pair.second;
    }
    // 将json对象写入到文件
    std::ofstream index_file("./DataBase/index_output.json");
    if (index_file.is_open()) {
        index_file << index_json.dump(4); // 格式化输出，缩进4个空格
        index_file.close();
    } else {
        std::cerr << "无法打开文件index_output.json" << std::endl;
    }
    std::ofstream index_ids_file("./DataBase/index_ids_output.txt", std::ios::binary);
    if (index_ids_file.is_open()) {
        index_ids_file << index_ids;
        index_ids_file.close();
    } else {
        std::cerr << "无法打开文件index_ids_output.txt" << std::endl;
    }

    std::ofstream VBCode_index_file("./DataBase/vbcode_index_output.json");
    if (VBCode_index_file.is_open()) {
        VBCode_index_file << VBCode_index_json.dump(4); // 格式化输出，缩进4个空格
        VBCode_index_file.close();
    } else {
        std::cerr << "无法打开文件vbcode_index_output.json" << std::endl;
    }

    std::ofstream VBCode_index_ids_file("./DataBase/vbcode_index_ids_output.txt",std::ios::binary);
    if (VBCode_index_ids_file.is_open()) {
        VBCode_index_ids_file << VBCode_index_ids;
        VBCode_index_ids_file.close();
    } else {
        std::cerr << "无法打开文件vbcode_index_ids_output.txt" << std::endl;
    }
    // 将id_list写入到文件
    std::ofstream id_list_file("./DataBase/id_list");
    if(id_list_file.is_open())
    {
        for(int i = 0; i < count; i++)
        {
            id_list_file << id_list[i] << std::endl;
        }
        id_list_file.close();
    }
    else
    {
        std::cerr << "无法打开文件id_list.txt" << std::endl;
    }
    return 0;
}