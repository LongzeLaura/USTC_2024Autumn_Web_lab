#include "index_compression.hpp"
using json = nlohmann::json;
/**
 * @brief 倒排索引压缩
 * 
 * @param file_path 倒排索引文件路径
 * @param id_list 升序排列的2400个id的列表
 * @param count id数量
 * 
 * @return std::map<std::string, compressed_item> 压缩后的倒排索引
 */
std::map<std::string, compressed_item> index_compression(std::string file_path,int id_list[], int count)
{
    // 从文件中读取倒排索引
    std::ifstream file2(file_path);
    if (!file2.is_open()) {
        std::cerr << "can't open file" << file_path << std::endl;
        exit(1);
    }

    json index;
    file2 >> index;
    file2.close();
    // 将id_list中的id映射到新的idx
    std::map<unsigned, unsigned> id_map;
    // 压缩后的倒排索引
    std::map<std::string, compressed_item> compessed_index;
    for (int i = 0; i < count; i++)
    {
        id_map[id_list[i]] = i;
    }
    // 遍历倒排索引所有词项
    for(auto item = index.begin(); item != index.end(); item++)
    {
        compressed_item citem;
        // 如果倒排索引中的id数量大于300，则进行压缩
        if(index[item.key()][0].size() >= 300)
        {
            
            citem.is_compressed = true;
            // 遍历该词项的所有id，将id先从string转换为int，然后映射到新的idx
            std::vector<unsigned> id_list_int;
            for(int i = 0; i < index[item.key()][0].size(); i++)
            {
                // 将id从string转换为int
                std::string id = index[item.key()][0][i];
                // 再将int类型的id映射到新的idx
                id_list_int.push_back(id_map[std::stoi(id)]);
            }
            // 将int数组转换为01字符串
            citem.compressed_id = int_array_to_string(id_list_int);
            // 跳表指针不做压缩
            // citem.skip_list = index[item.key()][1].get<std::vector<int>>();
        }
        else{ // 如果倒排索引中的id数量小于300，则不进行压缩
            
            citem.is_compressed = false;
            // 遍历该词项的所有id，将id从string转换为int
            for(int i = 0; i < index[item.key()][0].size(); i++)
            {
                std::string id = index[item.key()][0][i];
                citem.uncompressed_id.push_back(id);
            }
            // 跳表指针不做压缩
            // citem.skip_list = index[item.key()][1].get<std::vector<int>>();
        }
        // 将词项和对应的压缩信息存入map
        compessed_index[item.key()] = citem;
    }
    return compessed_index;
}
/**
 * @brief 将int数组转换为01字符串,将数组中的数字对应的比特位置置1
 * 
 * @param id_list int数组
 * @return std::string 01字符串
 */
std::string int_array_to_string(std::vector<unsigned> id_list)
{
    std::string result(300,'\0');
    int offset = 0;
    for(int i = 0; i < id_list.size(); i++)
    {
        int addr = id_list[i];
        offset = 7 - addr % 8;
        result[addr / 8] = result[addr / 8] | (1 << offset);
        int temp = (int)result[addr / 8];
    }
    return result;
}
/**
 * @brief VBCode压缩
 * 
 * @param file_path VBCode文件路径
 * @return std::map<std::string, std::string> 压缩后的VBCode
 */
std::map<std::string, std::string> VBCode_compression(std::string file_path)
{
    // 从json文件中读取待压缩的索引
    std::ifstream file2(file_path);
    if (!file2.is_open()) {
        std::cerr << "can't open file" << file_path << std::endl;
        exit(1);
    }
    json index;
    file2 >> index;
    file2.close();
    // 将索引中的倒排表压缩为VBCode
    std::map<std::string, std::string> compessed_VBCode;
    for(auto item = index.begin(); item != index.end(); item++)
    {
        std::string citem;
        std::vector<unsigned> id_list_int;
        // 遍历该词项的所有id，将id从string转换为int
        for(int i = 0; i < index[item.key()][0].size(); i++)
        {
            std::string id = index[item.key()][0][i];
            id_list_int.push_back(std::stoi(id));
        }
        // 将int数组转换为VBCode
        citem = int_array_to_vbcode(id_list_int);
        // 跳表指针不做压缩
        // citem.skip_list = index[item.key()][1].get<std::vector<int>>();
        // 将词项和对应的压缩信息存入map
        compessed_VBCode[item.key()] = citem;
    }
    return compessed_VBCode;
}
/**
 * @brief 将int数组转换为VBCode
 * 
 * @param id_list int数组
 * @return std::string VBCode字符串，VBcode字符串格式为：每个数的高位为1，低7位为数值，数值从高位到低位存储，详见课件4可变长度编码
 * 
 */
std::string int_array_to_vbcode(std::vector<unsigned> id_list)
{
    std::string result;
    std::stack<char> stack;
    if(id_list.size() == 0)
    {
        return result;
    }
    else
    {
        int num = id_list[0];
        char c = (char)((num & 0x7f) | 1 << 7);
        stack.push(c);
        num = num >> 7;
        while(num > 0)
        {
            c = (char)(num & 0x7f);
            stack.push(c);
            num = num >> 7;
        }
        while(!stack.empty())
        {
            result += stack.top();
            stack.pop();
        }
    }
    for(int i = 1; i < id_list.size(); i++)
    {
        int num = id_list[i] - id_list[i - 1];
        char c = (char)((num & 0x7f) | 1 << 7);
        stack.push(c);
        num = num >> 7;
        while(num > 0)
        {
            c = (char)(num & 0x7f);
            stack.push(c);
            num = num >> 7;
        }
        while(!stack.empty())
        {
            result += stack.top();
            stack.pop();
        }
    }
    return result;
}