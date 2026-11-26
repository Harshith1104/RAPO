#pragma once

#include "common/types.hpp"
#include <cstdint>
#include <optional>
#include <string>
#include <string_view>

namespace hft::nse {

enum class SpecVersion { V1_12, V1_13, V1_14, V1_18, V1_19 };
enum class DatasetVariant { Full, Trimmed };
enum class RecordKind { Order, Trade };
enum class HistoricalEventType {
    OrderAdd, OrderModify, OrderCancel, Execution, MarketStatus,
    SessionBoundary, ReferenceData, Unknown
};
enum class MarketPhase { PreOpen, Regular, ClosingAuction, Unknown };
enum class TriStateFlag { No, Yes, Unavailable };

struct CmSchema {
    SpecVersion specification{SpecVersion::V1_19};
    DatasetVariant variant{DatasetVariant::Full};
    std::uint32_t trading_date{}; // YYYYMMDD
    std::size_t order_record_length{}; // excludes LF/CRLF
    std::size_t trade_record_length{}; // excludes LF/CRLF
    std::size_t order_quantity_width{};
    std::size_t trade_quantity_width{};
    std::size_t trade_id_width{};
    bool closing_auction_allowed{};

    [[nodiscard]] static CmSchema full_for_date(std::uint32_t yyyymmdd,
                                                 SpecVersion documentation=SpecVersion::V1_19);
    [[nodiscard]] static CmSchema trimmed(std::uint32_t yyyymmdd,
                                          SpecVersion version=SpecVersion::V1_19);
    [[nodiscard]] std::string label() const;
};

struct InstrumentKey {
    std::string symbol;
    std::string series;
    friend bool operator==(const InstrumentKey&,const InstrumentKey&)=default;
};

struct InstrumentKeyHash {
    std::size_t operator()(const InstrumentKey& key) const noexcept;
};

struct SourceLocation {
    std::string file;
    std::uint64_t record_number{};
    RecordKind record_kind{RecordKind::Order};
    std::uint32_t stream_number{1};
};

struct HistoricalEvent {
    std::string schema_version;
    SourceLocation source;
    std::uint32_t trading_date{};
    HistoricalEventType type{HistoricalEventType::Unknown};
    MarketPhase phase{MarketPhase::Unknown};
    InstrumentKey instrument;
    std::uint64_t raw_jiffies{};
    std::int64_t unix_time_micros{};
    bool uncertain_sequence{};
    std::uint64_t order_id{};
    std::uint64_t trade_id{};
    bool has_trade_id{};
    std::uint64_t buy_order_id{};
    std::uint64_t sell_order_id{};
    std::optional<Side> side;
    Price price_paise{};
    Quantity quantity{};
    Quantity disclosed_quantity{};
    Quantity original_quantity{};
    Price trigger_price_paise{};
    TriStateFlag market_order{TriStateFlag::Unavailable};
    TriStateFlag stop_loss{TriStateFlag::Unavailable};
    TriStateFlag immediate_or_cancel{TriStateFlag::Unavailable};
    std::optional<std::uint8_t> algo_indicator;
    std::optional<std::uint8_t> client_identity;
    std::optional<std::uint8_t> buy_algo_indicator;
    std::optional<std::uint8_t> buy_client_identity;
    std::optional<std::uint8_t> sell_algo_indicator;
    std::optional<std::uint8_t> sell_client_identity;
    std::string raw_record;
};

[[nodiscard]] std::int64_t unix_micros_from_jiffies(std::uint64_t jiffies);
[[nodiscard]] std::string_view event_type_name(HistoricalEventType type) noexcept;
[[nodiscard]] std::string_view market_phase_name(MarketPhase phase) noexcept;

} // namespace hft::nse
