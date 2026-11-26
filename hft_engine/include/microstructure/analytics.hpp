#pragma once

#include "historical/historical_book.hpp"
#include <filesystem>
#include <optional>

namespace hft::microstructure {

struct MicrostructureSample {
    std::string schema_version;
    std::string source_file;
    nse::RecordKind source_kind{nse::RecordKind::Order};
    std::uint64_t source_record{};
    std::uint32_t trading_date{};
    nse::MarketPhase phase{nse::MarketPhase::Unknown};
    std::uint64_t raw_jiffies{};
    std::int64_t unix_time_micros{};
    nse::HistoricalEventType event_type{nse::HistoricalEventType::Unknown};
    std::optional<Price> best_bid;
    std::optional<Price> best_ask;
    std::optional<Price> spread_paise;
    std::optional<long double> mid_paise;
    std::optional<long double> relative_spread;
    std::optional<long double> microprice_paise;
    std::optional<long double> imbalance;
    Quantity visible_bid{};
    Quantity visible_ask{};
    std::optional<long double> short_horizon_realized_volatility;
    std::optional<long double> cumulative_vwap_paise;
    std::uint64_t cumulative_trades{};
    Quantity cumulative_trade_quantity{};
    std::uint64_t cumulative_cancellations{};
    bool uncertain{};
};

class AnalyticsCollector {
public:
    explicit AnalyticsCollector(nse::InstrumentKey instrument,std::size_t volatility_window=100)
      :instrument_(std::move(instrument)),volatility_window_(volatility_window){}
    void observe(const nse::HistoricalEvent&,const historical::HistoricalSnapshot&);
    [[nodiscard]] const std::vector<MicrostructureSample>& samples() const noexcept{return samples_;}
    [[nodiscard]] const nse::InstrumentKey& instrument() const noexcept{return instrument_;}
    void write_csv(const std::filesystem::path&) const;
    void write_depth_csv(const std::filesystem::path&) const;
private:
    nse::InstrumentKey instrument_; std::size_t volatility_window_;
    std::vector<MicrostructureSample> samples_; std::vector<long double> squared_returns_;
    std::optional<long double> last_mid_; long double rolling_squared_{};
    __int128 trade_notional_{}; Quantity trade_quantity_{};
    std::uint64_t trades_{},cancellations_{};
};

} // namespace hft::microstructure
