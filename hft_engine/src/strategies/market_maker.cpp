#include "strategies/market_maker.hpp"
#include <cmath>
#include <limits>

namespace hft {

MarketMaker::MarketMaker(IExchange& exchange, MarketMakerConfig config)
    : exchange_(exchange), config_(config), next_id_(config.first_order_id) {
    if (!config.participant_id || !config.instrument_id || config.quote_quantity<=0 ||
        config.quote_offset<=0 || config.inventory_limit<=0)
        throw std::invalid_argument("invalid market maker config");
}

Quantity MarketMaker::inventory() const {
    return exchange_.position(config_.participant_id,config_.instrument_id);
}

void MarketMaker::stop(Timestamp timestamp) {
    if (bid_id_) exchange_.cancel(*bid_id_,config_.participant_id,timestamp);
    if (ask_id_) exchange_.cancel(*ask_id_,config_.participant_id,timestamp);
    bid_id_.reset(); ask_id_.reset(); stopped_=true;
}

void MarketMaker::on_market_data(Timestamp timestamp) {
    if (stopped_) return;
    const Quantity inv=inventory();
    if (std::abs(inv)>=config_.inventory_limit) { stop(timestamp); return; }
    const auto book=exchange_.snapshot(config_.instrument_id,1);
    if (!book.best_bid || !book.best_ask || *book.best_bid>=*book.best_ask) return;
    if (bid_id_) exchange_.cancel(*bid_id_,config_.participant_id,timestamp);
    if (ask_id_) exchange_.cancel(*ask_id_,config_.participant_id,timestamp);
    bid_id_.reset(); ask_id_.reset();
    const Price mid=*book.best_bid+(*book.best_ask-*book.best_bid)/2;
    const auto skew128=config_.variant==MarketMakerVariant::InventoryAware
        ? static_cast<__int128>(inv)*config_.inventory_penalty_per_unit : 0;
    if (skew128>std::numeric_limits<Price>::max() || skew128<std::numeric_limits<Price>::min()) {
        stop(timestamp); return;
    }
    const Price center=mid-static_cast<Price>(skew128);
    const Price bid=center-config_.quote_offset;
    const Price ask=center+config_.quote_offset;
    if (bid<=0 || ask<=bid) { stop(timestamp); return; }
    auto bid_result=exchange_.submit({next_id_++,config_.instrument_id,config_.participant_id,
        Side::Buy,OrderType::Limit,bid,config_.quote_quantity,timestamp});
    if (bid_result.accepted && bid_result.order && bid_result.order->remaining_quantity>0)
        bid_id_=bid_result.order->order_id;
    auto ask_result=exchange_.submit({next_id_++,config_.instrument_id,config_.participant_id,
        Side::Sell,OrderType::Limit,ask,config_.quote_quantity,timestamp});
    if (ask_result.accepted && ask_result.order && ask_result.order->remaining_quantity>0)
        ask_id_=ask_result.order->order_id;
}

} // namespace hft

