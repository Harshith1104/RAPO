#include "research/microstructure_signals.hpp"
#include <cmath>

namespace hft::research {

MicrostructureSignalEngine::MicrostructureSignalEngine(std::size_t window):window_(window) {
    if(window<2) throw std::invalid_argument("signal window must be at least two");
}

MicrostructureSignals MicrostructureSignalEngine::observe(
    const nse::HistoricalEvent& event,const historical::HistoricalSnapshot& book) {
    MicrostructureSignals out; out.decision_time_micros=event.unix_time_micros;
    out.observations_used=++observations_;
    const auto decision_previous_mid=previous_mid_;
    if(book.best_bid&&book.best_ask) {
        const Price spread=*book.best_ask-*book.best_bid;
        const Quantity depth=book.total_visible_bid+book.total_visible_ask;
        const long double mid=(static_cast<long double>(*book.best_bid)+*book.best_ask)/2.0L;
        if(depth>0) {
            out.imbalance=static_cast<long double>(book.total_visible_bid-book.total_visible_ask)/depth;
            const long double micro=(static_cast<long double>(*book.best_ask)*book.total_visible_bid+
                                     static_cast<long double>(*book.best_bid)*book.total_visible_ask)/depth;
            out.microprice_deviation_paise=micro-mid;
        }
        if(previous_spread_) out.spread_change_paise=spread-*previous_spread_;
        if(previous_depth_) out.depth_change=static_cast<long double>(depth-*previous_depth_);
        if(previous_mid_&&*previous_mid_>0&&mid>0) {
            returns_.push_back(std::log(mid / *previous_mid_));
            if(returns_.size()>window_) returns_.pop_front();
        }
        mids_.push_back(mid); if(mids_.size()>window_) mids_.pop_front();
        if(mids_.size()>=2) out.momentum_paise=mid-mids_.front();
        long double sum=0; for(const auto value:mids_) sum+=value;
        out.mean_reversion_paise=mids_.empty()?0:sum/mids_.size()-mid;
        if(!returns_.empty()) {
            long double mean=0; for(const auto value:returns_) mean+=value;
            mean/=returns_.size(); long double variance=0;
            for(const auto value:returns_) {const auto difference=value-mean;variance+=difference*difference;}
            out.short_horizon_volatility=std::sqrt(variance/returns_.size());
        }
        previous_mid_=mid; previous_spread_=spread; previous_depth_=depth;
    }
    if(event.type==nse::HistoricalEventType::Execution) {
        std::optional<Side> sign;
        if(decision_previous_mid) {
            if(event.price_paise>*decision_previous_mid) sign=Side::Buy;
            else if(event.price_paise<*decision_previous_mid) sign=Side::Sell;
        }
        if(!sign&&previous_trade_price_) {
            if(event.price_paise>*previous_trade_price_) sign=Side::Buy;
            else if(event.price_paise<*previous_trade_price_) sign=Side::Sell;
            else sign=previous_trade_sign_;
        }
        if(sign) {
            const Quantity signed_quantity=*sign==Side::Buy?event.quantity:-event.quantity;
            signed_trade_flow_.push_back({signed_quantity,event.quantity}); previous_trade_sign_=sign;
            if(signed_trade_flow_.size()>window_) signed_trade_flow_.pop_front();
        }
        previous_trade_price_=event.price_paise;
    }
    Quantity signed_total=0,absolute_total=0;
    for(const auto [signed_quantity,absolute_quantity]:signed_trade_flow_) {
        signed_total+=signed_quantity; absolute_total+=absolute_quantity;
    }
    if(absolute_total>0) out.trade_flow_imbalance=static_cast<long double>(signed_total)/absolute_total;
    latest_=out; return latest_;
}

} // namespace hft::research
