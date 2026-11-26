#include "microstructure/analytics.hpp"
#include <cmath>
#include <fstream>
#include <iomanip>

namespace hft::microstructure {

void AnalyticsCollector::observe(const nse::HistoricalEvent& event,
                                 const historical::HistoricalSnapshot& book) {
    if(event.instrument!=instrument_) return;
    if(event.type==nse::HistoricalEventType::Execution) {
        ++trades_; trade_quantity_+=event.quantity;
        trade_notional_+=static_cast<__int128>(event.price_paise)*event.quantity;
    } else if(event.type==nse::HistoricalEventType::OrderCancel) ++cancellations_;
    MicrostructureSample sample; sample.schema_version=event.schema_version;
    sample.source_file=event.source.file; sample.source_kind=event.source.record_kind;
    sample.source_record=event.source.record_number; sample.trading_date=event.trading_date;
    sample.phase=event.phase;
    sample.raw_jiffies=event.raw_jiffies; sample.unix_time_micros=event.unix_time_micros;
    sample.event_type=event.type; sample.best_bid=book.best_bid; sample.best_ask=book.best_ask;
    sample.visible_bid=book.total_visible_bid; sample.visible_ask=book.total_visible_ask;
    sample.uncertain=event.uncertain_sequence||book.uncertain;
    if(book.best_bid&&book.best_ask) {
        sample.spread_paise=*book.best_ask-*book.best_bid;
        sample.mid_paise=(static_cast<long double>(*book.best_bid)+*book.best_ask)/2.0L;
        const long double denominator=static_cast<long double>(*book.best_ask)+*book.best_bid;
        if(denominator!=0) sample.relative_spread=2.0L*(*sample.spread_paise)/denominator;
        const Quantity total=book.total_visible_bid+book.total_visible_ask;
        if(total>0) {
            sample.imbalance=static_cast<long double>(book.total_visible_bid-book.total_visible_ask)/total;
            sample.microprice_paise=(static_cast<long double>(*book.best_ask)*book.total_visible_bid+
                                     static_cast<long double>(*book.best_bid)*book.total_visible_ask)/total;
        }
        if(last_mid_&&*last_mid_>0&&*sample.mid_paise>0) {
            const long double value=std::log(*sample.mid_paise / *last_mid_);
            const long double squared=value*value; squared_returns_.push_back(squared);
            rolling_squared_+=squared;
            if(squared_returns_.size()>volatility_window_) {
                rolling_squared_-=squared_returns_[squared_returns_.size()-volatility_window_-1];
            }
            const auto count=std::min(volatility_window_,squared_returns_.size());
            sample.short_horizon_realized_volatility=std::sqrt(rolling_squared_/count);
        }
        last_mid_=sample.mid_paise;
    }
    if(trade_quantity_>0)
        sample.cumulative_vwap_paise=static_cast<long double>(trade_notional_)/trade_quantity_;
    sample.cumulative_trades=trades_; sample.cumulative_trade_quantity=trade_quantity_;
    sample.cumulative_cancellations=cancellations_; samples_.push_back(sample);
}

void AnalyticsCollector::write_csv(const std::filesystem::path& path) const {
    std::ofstream out(path); if(!out) throw std::runtime_error("cannot write analytics CSV");
    out<<"schema_version,source_file,source_kind,source_record,trading_date,market_phase,"
         "raw_jiffies,unix_time_micros,event_type,best_bid_paise,best_ask_paise,"
         "spread_paise,mid_paise,relative_spread,microprice_paise,imbalance,visible_bid,"
         "visible_ask,short_horizon_realized_volatility,cumulative_vwap_paise,"
         "cumulative_trades,cumulative_trade_quantity,cumulative_cancellations,uncertain\n";
    out<<std::setprecision(15);
    const auto optional=[&](const auto& value){if(value)out<<*value;};
    for(const auto& s:samples_) {
        out<<'"'<<s.schema_version<<"\",\""<<s.source_file<<"\","<<
           (s.source_kind==nse::RecordKind::Order?"order":"trade")<<','<<s.source_record<<','
           <<s.trading_date<<','<<nse::market_phase_name(s.phase)<<','
           <<s.raw_jiffies<<','<<s.unix_time_micros<<','
           <<nse::event_type_name(s.event_type)<<','; optional(s.best_bid); out<<',';
        optional(s.best_ask); out<<','; optional(s.spread_paise); out<<',';
        optional(s.mid_paise); out<<','; optional(s.relative_spread); out<<',';
        optional(s.microprice_paise); out<<','; optional(s.imbalance); out<<','
           <<s.visible_bid<<','<<s.visible_ask<<',';
        optional(s.short_horizon_realized_volatility); out<<',';
        optional(s.cumulative_vwap_paise); out<<','<<s.cumulative_trades<<','
           <<s.cumulative_trade_quantity<<','<<s.cumulative_cancellations<<','
           <<(s.uncertain?1:0)<<'\n';
    }
}

void AnalyticsCollector::write_depth_csv(const std::filesystem::path& path) const {
    std::ofstream out(path); if(!out) throw std::runtime_error("cannot write depth CSV");
    out<<"source_record,raw_jiffies,best_bid_paise,best_ask_paise,visible_bid,visible_ask,uncertain\n";
    for(const auto& s:samples_) {
        out<<s.source_record<<','<<s.raw_jiffies<<',';
        if(s.best_bid) out<<*s.best_bid;
        out<<',';
        if(s.best_ask) out<<*s.best_ask;
        out<<','<<s.visible_bid<<','<<s.visible_ask<<','<<(s.uncertain?1:0)<<'\n';
    }
}

} // namespace hft::microstructure
