#pragma once
#include "exchange/exchange.hpp"

namespace hft {

enum class MarketMakerVariant { FixedSpread, InventoryAware };
struct MarketMakerConfig {
    ParticipantId participant_id{};
    InstrumentId instrument_id{};
    Quantity quote_quantity{1};
    Price quote_offset{1};
    Quantity inventory_limit{100};
    Price inventory_penalty_per_unit{0};
    MarketMakerVariant variant{MarketMakerVariant::FixedSpread};
    OrderId first_order_id{1'000'000};
};

class MarketMaker {
public:
    MarketMaker(IExchange& exchange, MarketMakerConfig config);
    void on_market_data(Timestamp timestamp);
    void stop(Timestamp timestamp);
    [[nodiscard]] bool stopped() const noexcept { return stopped_; }
    [[nodiscard]] Quantity inventory() const;
    [[nodiscard]] std::optional<OrderId> bid_order_id() const noexcept { return bid_id_; }
    [[nodiscard]] std::optional<OrderId> ask_order_id() const noexcept { return ask_id_; }
private:
    IExchange& exchange_;
    MarketMakerConfig config_;
    OrderId next_id_;
    std::optional<OrderId> bid_id_;
    std::optional<OrderId> ask_id_;
    bool stopped_{false};
};

} // namespace hft

