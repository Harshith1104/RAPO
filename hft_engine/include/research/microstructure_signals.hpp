#pragma once

#include "historical/historical_book.hpp"
#include <deque>
#include <optional>

namespace hft::research {

struct MicrostructureSignals {
    std::int64_t decision_time_micros{};
    std::size_t observations_used{};
    std::optional<long double> imbalance;
    std::optional<long double> microprice_deviation_paise;
    std::optional<long double> momentum_paise;
    std::optional<long double> mean_reversion_paise;
    std::optional<long double> trade_flow_imbalance;
    std::optional<long double> spread_change_paise;
    std::optional<long double> depth_change;
    std::optional<long double> short_horizon_volatility;
};

class MicrostructureSignalEngine {
public:
    explicit MicrostructureSignalEngine(std::size_t window=20);
    MicrostructureSignals observe(const nse::HistoricalEvent&,
                                  const historical::HistoricalSnapshot&);
    [[nodiscard]] const MicrostructureSignals& latest() const noexcept{return latest_;}
private:
    std::size_t window_;
    std::deque<long double> mids_;
    std::deque<long double> returns_;
    std::deque<std::pair<Quantity,Quantity>> signed_trade_flow_;
    std::optional<long double> previous_mid_;
    std::optional<Price> previous_spread_;
    std::optional<Quantity> previous_depth_;
    std::optional<Price> previous_trade_price_;
    std::optional<Side> previous_trade_sign_;
    std::size_t observations_{};
    MicrostructureSignals latest_;
};

} // namespace hft::research
