#ifndef INDEX_COMPRESSION_HPP
#define INDEX_COMPRESSION_HPP
#include <iostream>
#include <fstream>
#include <nlohmann/json.hpp>
#include <regex>
#include <vector>
#include <map>
#include <stack>
struct compressed_item {
    bool is_compressed;
    std::string compressed_id;
    std::vector<std::string> uncompressed_id;
};

std::map<std::string, compressed_item> index_compression(std::string file_path,int id_list[],int count);
std::map<std::string, std::string> VBCode_compression(std::string file_path);
std::string int_array_to_vbcode(std::vector<unsigned> id_list);
std::string int_array_to_string(std::vector<unsigned> id_list);

#endif