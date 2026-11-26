#pragma once

#include "historical/historical_book.hpp"
#include "market_data/nse_parser.hpp"
#include "microstructure/analytics.hpp"
#include <chrono>
#include <optional>
#include <vector>

namespace hft::historical {

struct ReplayOptions {
    std::optional<nse::InstrumentKey> instrument_filter;
    bool orders_before_trades_on_tie{true};
    std::size_t snapshot_levels{5};
};

struct ReplayStatistics {
    std::uint64_t parsed_order_records{};
    std::uint64_t parsed_trade_records{};
    std::uint64_t applied_events{};
    std::uint64_t filtered_events{};
    std::uint64_t ambiguous_cross_source_ties{};
    std::chrono::nanoseconds elapsed{};
    std::chrono::nanoseconds book_update_time{};
    std::uint64_t peak_resident_kib{};
    [[nodiscard]] long double parsed_records_per_second() const;
    [[nodiscard]] long double applied_events_per_second() const;
    [[nodiscard]] long double average_book_update_nanoseconds() const;
};

// HistoricalMarketBook is passive. This deliberately separate future interface may consume
// immutable historical observations but cannot mutate the reconstructed market book.
class IHypotheticalExecutionLayer {
public:
    virtual ~IHypotheticalExecutionLayer()=default;
    virtual void on_historical_observation(const nse::HistoricalEvent&,
                                           const HistoricalSnapshot&)=0;
};

class HistoricalReplayEngine {
public:
    explicit HistoricalReplayEngine(ReplayOptions options={}):options_(std::move(options)){}
    ReplayStatistics replay(nse::NseFileEventStream& orders,nse::NseFileEventStream& trades,
                            HistoricalMarketBook&,QualityReport&,
                            microstructure::AnalyticsCollector* analytics=nullptr,
                            IHypotheticalExecutionLayer* hypothetical=nullptr) const;
    ReplayStatistics replay(const std::vector<nse::NseFileEventStream*>& order_streams,
                            const std::vector<nse::NseFileEventStream*>& trade_streams,
                            HistoricalMarketBook&,QualityReport&,
                            microstructure::AnalyticsCollector* analytics=nullptr,
                            IHypotheticalExecutionLayer* hypothetical=nullptr) const;
private:
    ReplayOptions options_;
};

} // namespace hft::historical
