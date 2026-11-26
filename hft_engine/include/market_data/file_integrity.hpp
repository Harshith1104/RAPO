#pragma once
#include <filesystem>
#include <optional>
#include <string>

namespace hft::nse {

[[nodiscard]] std::string md5_file(const std::filesystem::path&);
[[nodiscard]] std::string sha256_file(const std::filesystem::path&);
void verify_file_integrity(const std::filesystem::path&,const std::string& expected_md5,
                           std::optional<std::uintmax_t> expected_size=std::nullopt);

} // namespace hft::nse
