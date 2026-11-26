#pragma once

#include "execution/historical_execution.hpp"
#include "research/intraday_regime.hpp"

namespace hft::strategies {

enum class HistoricalMarketMakerVariant { FixedSpread, InventoryAware };

struct HistoricalMarketMakerConfig {
    HistoricalMarketMakerVariant variant{HistoricalMarketMakerVariant::FixedSpread};
    Quantity quote_quantity{1};
    Price quote_half_spread_paise{5};
    Price inventory_penalty_paise_per_unit{1};
    Quantity inventory_limit{50};
    std::size_t minimum_observations{20};
    std::size_t refresh_every_observations{10};
    OrderId first_order_id{10'000'000};
};

class HistoricalMarketMaker {
public:
    HistoricalMarketMaker(execution::HistoricalExecutionSimulator&,
                          HistoricalMarketMakerConfig);
    void on_observation(const nse::HistoricalEvent&,
                        const historical::HistoricalSnapshot&,
                        const research::MicrostructureSignals&);
    void stop(std::int64_t decision_time_micros);
private:
    execution::HistoricalExecutionSimulator& simulator_;
    HistoricalMarketMakerConfig config_;
    OrderId next_id_;
    std::optional<OrderId> bid_,ask_;
    std::size_t observations_{};
    bool stopped_{};
    void quote_side(Side,Price,std::int64_t,std::optional<OrderId>&);
};

} // namespace hft::strategies
