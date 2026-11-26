#pragma once

#include "market_data/nse_types.hpp"
#include <filesystem>
#include <memory>
#include <optional>
#include <stdexcept>

namespace hft::nse {

class ParseError : public std::runtime_error {
public:
    ParseError(std::string file, std::uint64_t record, std::string message);
    [[nodiscard]] const std::string& file() const noexcept { return file_; }
    [[nodiscard]] std::uint64_t record() const noexcept { return record_; }
private:
    std::string file_;
    std::uint64_t record_{};
};

class CmRecordParser {
public:
    explicit CmRecordParser(CmSchema schema) : schema_(std::move(schema)) {}
    [[nodiscard]] HistoricalEvent parse(std::string_view record, RecordKind kind,
                                        const SourceLocation& source) const;
    [[nodiscard]] const CmSchema& schema() const noexcept { return schema_; }
private:
    CmSchema schema_;
};

class NseFileEventStream {
public:
    NseFileEventStream(std::filesystem::path path, RecordKind kind,
                       CmRecordParser parser, std::uint32_t stream_number=1);
    ~NseFileEventStream();
    NseFileEventStream(NseFileEventStream&&) noexcept;
    NseFileEventStream& operator=(NseFileEventStream&&) noexcept;
    NseFileEventStream(const NseFileEventStream&)=delete;
    NseFileEventStream& operator=(const NseFileEventStream&)=delete;

    [[nodiscard]] std::optional<HistoricalEvent> next();
    [[nodiscard]] std::uint64_t records_read() const noexcept;
    [[nodiscard]] const std::filesystem::path& path() const noexcept;
private:
    class Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace hft::nse
