#include "strategies/historical_market_maker.hpp"
#include <cmath>
#include <limits>

namespace hft::strategies {

HistoricalMarketMaker::HistoricalMarketMaker(execution::HistoricalExecutionSimulator& simulator,
                                               HistoricalMarketMakerConfig config)
    :simulator_(simulator),config_(config),next_id_(config.first_order_id) {
    if(config.quote_quantity<=0||config.quote_half_spread_paise<=0||config.inventory_limit<=0||
       config.refresh_every_observations==0) throw std::invalid_argument("invalid historical market maker config");
}

void HistoricalMarketMaker::quote_side(Side side,Price price,std::int64_t time,
                                        std::optional<OrderId>& current) {
    if(current) {
        const auto view=simulator_.order(*current);
        if(view&&(view->state==execution::HypotheticalOrderState::Resting||
                  view->state==execution::HypotheticalOrderState::PartiallyFilled)) {
            const auto result=simulator_.replace(*current,price,config_.quote_quantity,time);
            if(result.accepted) return;
        }
        current.reset();
    }
    const OrderId id=next_id_++;
    const auto result=simulator_.submit({id,side,OrderType::Limit,price,
                                         config_.quote_quantity,time});
    if(result.accepted) current=id;
}

void HistoricalMarketMaker::on_observation(const nse::HistoricalEvent& event,
                                             const historical::HistoricalSnapshot& book,
                                             const research::MicrostructureSignals&) {
    if(stopped_||!simulator_.last_gate_decision().tradable||!book.best_bid||!book.best_ask) return;
    ++observations_;
    if(observations_<config_.minimum_observations||observations_%config_.refresh_every_observations!=0) return;
    const Quantity inventory=simulator_.account().position(simulator_.config().instrument_id);
    if(std::abs(inventory)>=config_.inventory_limit) {stop(event.unix_time_micros);return;}
    const Price mid=*book.best_bid+(*book.best_ask-*book.best_bid)/2;
    const auto skew=config_.variant==HistoricalMarketMakerVariant::InventoryAware
        ?static_cast<__int128>(inventory)*config_.inventory_penalty_paise_per_unit:0;
    if(skew>std::numeric_limits<Price>::max()||skew<std::numeric_limits<Price>::min()) {
        stop(event.unix_time_micros); return;
    }
    const Price center=mid-static_cast<Price>(skew);
    const Price bid=center-config_.quote_half_spread_paise;
    const Price ask=center+config_.quote_half_spread_paise;
    if(bid<=0||ask<=bid) {stop(event.unix_time_micros);return;}
    quote_side(Side::Buy,bid,event.unix_time_micros,bid_);
    quote_side(Side::Sell,ask,event.unix_time_micros,ask_);
}

void HistoricalMarketMaker::stop(std::int64_t time) {
    if(bid_) (void)simulator_.cancel(*bid_,time);
    if(ask_) (void)simulator_.cancel(*ask_,time);
    stopped_=true;
}

} // namespace hft::strategies
