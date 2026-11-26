#include "market_data/file_integrity.hpp"
#include <array>
#include <fstream>
#include <iomanip>
#include <openssl/evp.h>
#include <sstream>
#include <stdexcept>

namespace hft::nse {

namespace {
std::string digest_file(const std::filesystem::path& path,const EVP_MD* algorithm,
                        std::string_view name) {
    std::ifstream input(path,std::ios::binary); if(!input) throw std::runtime_error("cannot open checksum input");
    EVP_MD_CTX* context=EVP_MD_CTX_new(); if(!context) throw std::runtime_error("cannot allocate digest context");
    const auto cleanup=[&]{EVP_MD_CTX_free(context);};
    if(EVP_DigestInit_ex(context,algorithm,nullptr)!=1) {cleanup();throw std::runtime_error(std::string(name)+" initialization failed");}
    std::array<char,64*1024> buffer{};
    while(input) {
        input.read(buffer.data(),static_cast<std::streamsize>(buffer.size()));
        if(input.gcount()>0&&EVP_DigestUpdate(context,buffer.data(),static_cast<std::size_t>(input.gcount()))!=1) {
            cleanup(); throw std::runtime_error(std::string(name)+" update failed");
        }
    }
    if(input.bad()) {cleanup();throw std::runtime_error("checksum input read failed");}
    std::array<unsigned char,EVP_MAX_MD_SIZE> digest{}; unsigned length=0;
    if(EVP_DigestFinal_ex(context,digest.data(),&length)!=1) {cleanup();throw std::runtime_error(std::string(name)+" finalization failed");}
    cleanup(); std::ostringstream out; out<<std::hex<<std::setfill('0');
    for(unsigned i=0;i<length;++i) out<<std::setw(2)<<static_cast<unsigned>(digest[i]);
    return out.str();
}
} // namespace

std::string md5_file(const std::filesystem::path& path) {
    return digest_file(path,EVP_md5(),"MD5");
}
std::string sha256_file(const std::filesystem::path& path) {
    return digest_file(path,EVP_sha256(),"SHA-256");
}

void verify_file_integrity(const std::filesystem::path& path,const std::string& expected_md5,
                           std::optional<std::uintmax_t> expected_size) {
    if(expected_size&&std::filesystem::file_size(path)!=*expected_size)
        throw std::runtime_error("NSE file size does not match trigger metadata");
    if(md5_file(path)!=expected_md5) throw std::runtime_error("NSE file MD5 does not match trigger metadata");
}

} // namespace hft::nse
