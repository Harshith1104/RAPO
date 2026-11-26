#pragma once

#include "historical/replay.hpp"
#include <filesystem>
#include <optional>

namespace hft::dataset {

enum class ProcessingStatus { Discovered, Processing, Complete, Skipped, Quarantined, Failed, Interrupted };
enum class QualityStatus { Qualified, Partial, Rejected, Unknown };

struct ChecksumMetadata {
    std::string algorithm;
    std::optional<std::string> expected;
    std::string actual;
};

struct ManifestFile {
    nse::RecordKind kind{nse::RecordKind::Order};
    std::filesystem::path path;
    std::uintmax_t size_bytes{};
    ChecksumMetadata checksum;
    std::uint64_t record_count{};
};

struct SessionManifest {
    std::string manifest_version{"nse-dataset-manifest-v1"};
    std::string session_id;
    std::string provider;
    std::string data_product;
    std::optional<std::string> license_identifier;
    std::optional<std::string> source_provenance;
    std::uint32_t trading_date{};
    std::string market_segment{"CM"};
    std::optional<std::string> symbol;
    std::optional<std::string> series;
    std::string record_schema_version;
    std::vector<ManifestFile> files;
    ProcessingStatus processing_status{ProcessingStatus::Discovered};
    QualityStatus data_quality_status{QualityStatus::Unknown};
    std::optional<bool> complete_session;
    std::string status_detail;
};

struct CatalogueEntry {
    std::string catalogue_version{"nse-research-catalogue-v1"};
    std::string session_id;
    nse::InstrumentKey instrument;
    std::uint32_t trading_date{};
    std::string dataset_version;
    std::string reconstruction_status{"reconstructed"};
    QualityStatus quality_status{QualityStatus::Unknown};
    std::uint64_t order_records{};
    std::uint64_t trade_records{};
    std::uint64_t missing_order_references{};
    std::uint64_t modification_anomalies{};
    std::uint64_t cancellation_anomalies{};
    std::uint64_t quantity_reconciliation_failures{};
    std::uint64_t crossed_states{};
    std::uint64_t locked_states{};
    std::uint64_t invalid_timestamps{};
    std::uint64_t invalid_tick_events{};
    std::uint64_t unexpected_session_gaps{};
    std::optional<bool> complete_session;
    std::uint64_t total_observations{};
    std::uint64_t blocked_observations{};
    std::uint64_t usable_observations{};
    long double blocked_percentage{};
    std::string major_anomalies;
    std::string supported_research_use;
    bool execution_evaluation_permitted{};
    std::string classification_reason;
};

struct QualificationPolicy {
    long double maximum_qualified_blocked_percentage{5.0L};
    long double maximum_partial_blocked_percentage{95.0L};
    std::uint64_t minimum_qualified_observations{1'000};
    bool require_confirmed_complete_session{true};
};

struct IngestionOptions {
    std::string provider{"NSE Data & Analytics Limited"};
    std::string data_product{"CM Historical Order and Trade Data"};
    std::optional<std::string> license_identifier;
    std::optional<std::string> source_provenance;
    std::optional<std::uint32_t> default_trading_date;
    std::vector<std::uint32_t> expected_trading_dates; // only caller-supplied calendar expectations
    std::optional<std::size_t> interrupt_after_validated_files; // deterministic test hook
    QualificationPolicy qualification;
};

struct IngestionStatistics {
    std::uint64_t discovered_files{};
    std::uint64_t sessions_discovered{};
    std::uint64_t sessions_completed{};
    std::uint64_t sessions_skipped{};
    std::uint64_t sessions_quarantined{};
    std::uint64_t records_validated{};
    std::chrono::nanoseconds elapsed{};
    std::uint64_t peak_resident_kib{};
};

struct IngestionResult {
    std::vector<SessionManifest> manifests;
    std::vector<CatalogueEntry> catalogue;
    IngestionStatistics statistics;
};

struct CatalogueFilter {
    std::optional<std::string> symbol;
    std::optional<std::string> series;
    std::optional<std::uint32_t> date_from;
    std::optional<std::uint32_t> date_to;
    std::optional<std::string> schema_version;
    std::optional<QualityStatus> quality_status;
    bool require_execution_permission{};
};

class DatasetCatalogue {
public:
    explicit DatasetCatalogue(std::vector<CatalogueEntry> entries={}):entries_(std::move(entries)){}
    [[nodiscard]] std::vector<CatalogueEntry> filter(const CatalogueFilter&) const;
    [[nodiscard]] const std::vector<CatalogueEntry>& entries() const noexcept{return entries_;}
private:
    std::vector<CatalogueEntry> entries_;
};

class MultiSessionIngestor {
public:
    IngestionResult ingest(const std::filesystem::path& input_root,
                           const std::filesystem::path& managed_root,
                           IngestionOptions options={}) const;
};

struct QualifiedReplayResult {
    std::uint64_t instrument_sessions_replayed{};
    std::uint64_t applied_events{};
    std::uint64_t parsed_records{};
};

class QualifiedReplayPipeline {
public:
    QualifiedReplayResult replay(const std::vector<SessionManifest>&,
                                 const DatasetCatalogue&,const CatalogueFilter&,
                                 historical::IHypotheticalExecutionLayer* observer=nullptr) const;
};

void write_manifest_json(const std::filesystem::path&,const std::vector<SessionManifest>&);
void write_catalogue_json(const std::filesystem::path&,const std::vector<CatalogueEntry>&);
void write_catalogue_csv(const std::filesystem::path&,const std::vector<CatalogueEntry>&);
void write_catalogue_markdown(const std::filesystem::path&,const std::vector<CatalogueEntry>&);

[[nodiscard]] std::string_view processing_status_name(ProcessingStatus) noexcept;
[[nodiscard]] std::string_view quality_status_name(QualityStatus) noexcept;

} // namespace hft::dataset
