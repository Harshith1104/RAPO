#include "historical/historical_book.hpp"
#include <algorithm>
#include <limits>
#include <stdexcept>

namespace hft::historical {
namespace {

QualityIssue issue(QualityIssueCode code,IssueSeverity severity,
                   const nse::HistoricalEvent& event,std::string message) {
    return {code,severity,event.source,event.instrument,std::move(message)};
}

Quantity add_quantity(Quantity left,Quantity right) {
    const auto value=static_cast<__int128>(left)+right;
    if(value>std::numeric_limits<Quantity>::max()||value<std::numeric_limits<Quantity>::min())
        throw std::overflow_error("historical quantity aggregation overflow");
    return static_cast<Quantity>(value);
}

} // namespace

void QualityReport::add(QualityIssue value) {
    ++issue_counts[value.code];
    if(!value.instrument.symbol.empty()||!value.instrument.series.empty())
        ++instrument_issue_counts[value.instrument][value.code];
    if(issues.size()<issue_retention_limit) issues.push_back(std::move(value));
}

void HistoricalMarketBook::add_instrument_rule(InstrumentRule rule) {
    if(rule.instrument.symbol.empty()||rule.instrument.series.empty()||
       rule.effective_from==0||rule.effective_to<rule.effective_from||
       rule.tick_size_paise<=0||rule.lot_size<=0)
        throw std::invalid_argument("invalid historical instrument rule");
    rules_[rule.instrument].push_back(std::move(rule));
}

void HistoricalMarketBook::validate_reference_data(const nse::HistoricalEvent& event,
                                                    QualityReport& report) const {
    const auto found=rules_.find(event.instrument); if(found==rules_.end()) return;
    for(const auto& rule:found->second) {
        if(event.trading_date<rule.effective_from||event.trading_date>rule.effective_to) continue;
        if(event.price_paise>0&&event.price_paise%rule.tick_size_paise!=0)
            report.add(issue(QualityIssueCode::TickSizeViolation,IssueSeverity::Error,event,
                             "price violates effective-dated tick size"));
        const Quantity quantity=event.type==nse::HistoricalEventType::Execution
            ?event.quantity:event.original_quantity;
        if(quantity>0&&quantity%rule.lot_size!=0)
            report.add(issue(QualityIssueCode::LotSizeViolation,IssueSeverity::Error,event,
                             "quantity violates effective-dated lot size"));
        return;
    }
}
std::uint64_t QualityReport::count(QualityIssueCode code) const {
    const auto found=issue_counts.find(code); return found==issue_counts.end()?0:found->second;
}
std::uint64_t QualityReport::count(const nse::InstrumentKey& instrument,
                                  QualityIssueCode code) const {
    const auto by_instrument=instrument_issue_counts.find(instrument);
    if(by_instrument==instrument_issue_counts.end()) return 0;
    const auto found=by_instrument->second.find(code);
    return found==by_instrument->second.end()?0:found->second;
}

std::size_t HistoricalMarketBook::OrderKeyHash::operator()(const OrderKey& key) const noexcept {
    const auto a=nse::InstrumentKeyHash{}(key.instrument);
    const auto b=std::hash<std::uint64_t>{}(key.order_id);
    return a^(b+0x9e3779b9U+(a<<6U)+(a>>2U));
}

void HistoricalMarketBook::begin_session(std::uint32_t date,QualityReport& report,
                                         const nse::SourceLocation& source) {
    if(session_date_==date) return;
    if(session_date_!=0&&!orders_.empty()) {
        report.add({QualityIssueCode::SessionResetWithOpenOrders,IssueSeverity::Information,
                    source,{},"session boundary cleared "+std::to_string(orders_.size())+
                              " unreconciled orders"});
    }
    orders_.clear(); books_.clear(); session_date_=date; ++report.sessions;
}

void HistoricalMarketBook::add_level(const OrderKey& key,const RestingOrder& order) {
    if(!order.on_book||order.visible_remaining<=0) return;
    auto& state=books_[key.instrument];
    if(order.side==Side::Buy) {
        auto& level=state.bids[order.price]; level.quantity=add_quantity(level.quantity,order.visible_remaining); ++level.orders;
        state.total_bid=add_quantity(state.total_bid,order.visible_remaining);
    } else {
        auto& level=state.asks[order.price]; level.quantity=add_quantity(level.quantity,order.visible_remaining); ++level.orders;
        state.total_ask=add_quantity(state.total_ask,order.visible_remaining);
    }
}

void HistoricalMarketBook::remove_level(const OrderKey& key,const RestingOrder& order) {
    if(!order.on_book||order.visible_remaining<=0) return;
    auto& state=books_.at(key.instrument);
    if(order.side==Side::Buy) {
        auto found=state.bids.find(order.price);
        if(found==state.bids.end()||found->second.quantity<order.visible_remaining||found->second.orders==0)
            throw std::logic_error("historical bid level invariant");
        found->second.quantity-=order.visible_remaining; --found->second.orders;
        state.total_bid-=order.visible_remaining;
        if(found->second.orders==0) state.bids.erase(found);
    } else {
        auto found=state.asks.find(order.price);
        if(found==state.asks.end()||found->second.quantity<order.visible_remaining||found->second.orders==0)
            throw std::logic_error("historical ask level invariant");
        found->second.quantity-=order.visible_remaining; --found->second.orders;
        state.total_ask-=order.visible_remaining;
        if(found->second.orders==0) state.asks.erase(found);
    }
}

void HistoricalMarketBook::apply_order(const nse::HistoricalEvent& event,QualityReport& report) {
    const OrderKey key{event.instrument,event.order_id};
    const auto found=orders_.find(key);
    if(event.type==nse::HistoricalEventType::OrderAdd) {
        ++report.order_adds;
        if(found!=orders_.end()) {
            auto& state=books_[event.instrument]; state.reference_integrity=false;
            state.current_flags|=HistoricalStateFlag::MissingReference;
            report.add(issue(QualityIssueCode::DuplicateOrder,IssueSeverity::Error,event,
                             "duplicate active order "+std::to_string(event.order_id)));
            return;
        }
        const Quantity total=event.original_quantity;
        const Quantity disclosed=event.disclosed_quantity>0?event.disclosed_quantity:total;
        const bool market=event.market_order==nse::TriStateFlag::Yes||event.price_paise==0;
        RestingOrder order{*event.side,event.price_paise,total,std::min(total,disclosed),
                           event.disclosed_quantity, !market};
        if(market) report.add(issue(QualityIssueCode::NonRestingMarketOrder,IssueSeverity::Information,
                                   event,"market order retained for reference reconciliation only"));
        orders_.emplace(key,order); add_level(key,order); return;
    }
    if(event.type==nse::HistoricalEventType::OrderModify) {
        ++report.order_modifications;
        if(found==orders_.end()) {
            auto& state=books_[event.instrument]; state.reference_integrity=false;
            state.current_flags|=HistoricalStateFlag::MissingReference;
            report.add(issue(QualityIssueCode::MissingOrderForModify,IssueSeverity::Error,event,
                             "modification references unknown order "+std::to_string(event.order_id)));
            return;
        }
        remove_level(key,found->second);
        const Quantity total=event.original_quantity;
        const Quantity disclosed=event.disclosed_quantity>0?event.disclosed_quantity:total;
        const bool market=event.market_order==nse::TriStateFlag::Yes||event.price_paise==0;
        found->second={*event.side,event.price_paise,total,std::min(total,disclosed),
                       event.disclosed_quantity,!market};
        add_level(key,found->second); return;
    }
    if(event.type==nse::HistoricalEventType::OrderCancel) {
        ++report.order_cancellations;
        if(found==orders_.end()) {
            auto& state=books_[event.instrument]; state.reference_integrity=false;
            state.current_flags|=HistoricalStateFlag::MissingReference;
            report.add(issue(QualityIssueCode::MissingOrderForCancel,IssueSeverity::Warning,event,
                             "cancellation references unknown order "+std::to_string(event.order_id)));
            return;
        }
        remove_level(key,found->second); orders_.erase(found);
    }
}

void HistoricalMarketBook::execute_reference(const nse::HistoricalEvent& event,std::uint64_t id,
                                              Side expected,QualityIssueCode missing,
                                              QualityReport& report) {
    const OrderKey key{event.instrument,id}; auto found=orders_.find(key);
    if(found==orders_.end()) {
        auto& state=books_[event.instrument]; state.reference_integrity=false;
        state.current_flags|=HistoricalStateFlag::MissingReference;
        report.add(issue(missing,IssueSeverity::Warning,event,
                         "trade references unavailable order "+std::to_string(id)));
        return;
    }
    if(found->second.side!=expected)
        report.add(issue(QualityIssueCode::SideMismatch,IssueSeverity::Error,event,
                         "trade reference side disagrees with order"));
    remove_level(key,found->second);
    if(event.quantity>found->second.total_remaining) {
        auto& state=books_[event.instrument]; state.reference_integrity=false;
        state.current_flags|=HistoricalStateFlag::ExecutionOverrun;
        report.add(issue(QualityIssueCode::ExecutionExceedsOrder,IssueSeverity::Error,event,
                         "trade quantity exceeds recorded remaining order quantity"));
        found->second.total_remaining=0; found->second.visible_remaining=0;
    } else {
        found->second.total_remaining-=event.quantity;
        if(event.quantity>=found->second.visible_remaining) found->second.visible_remaining=0;
        else found->second.visible_remaining-=event.quantity;
        if(found->second.total_remaining>0&&found->second.visible_remaining==0&&
           found->second.disclosed_peak>0) {
            found->second.visible_remaining=std::min(found->second.disclosed_peak,
                                                     found->second.total_remaining);
            report.add(issue(QualityIssueCode::DisclosedRefreshInferred,IssueSeverity::Information,
                             event,"visible disclosed tranche refresh inferred"));
        }
    }
    if(found->second.total_remaining==0) orders_.erase(found);
    else add_level(key,found->second);
}

void HistoricalMarketBook::apply_trade(const nse::HistoricalEvent& event,QualityReport& report) {
    ++report.executions;
    execute_reference(event,event.buy_order_id,Side::Buy,
                      QualityIssueCode::MissingBuyOrderForTrade,report);
    execute_reference(event,event.sell_order_id,Side::Sell,
                      QualityIssueCode::MissingSellOrderForTrade,report);
}

void HistoricalMarketBook::check_book(const nse::HistoricalEvent& event,QualityReport& report) {
    auto& state=books_[event.instrument];
    if(state.total_bid<0||state.total_ask<0)
        report.add(issue(QualityIssueCode::NegativeQuantity,IssueSeverity::Error,event,
                         "negative aggregate visible quantity"));
    if(!state.bids.empty()&&!state.asks.empty()) {
        const Price bid=state.bids.begin()->first, ask=state.asks.begin()->first;
        if(bid>ask) { state.current_flags|=HistoricalStateFlag::Crossed;
            report.add(issue(QualityIssueCode::CrossedBook,IssueSeverity::Warning,event,
                             "reconstructed book is crossed")); }
        else if(bid==ask) { state.current_flags|=HistoricalStateFlag::Locked;
            report.add(issue(QualityIssueCode::LockedBook,IssueSeverity::Warning,event,
                             "reconstructed book is locked")); }
    }
    if(state.bids.empty()) state.current_flags|=HistoricalStateFlag::EmptyBid;
    if(state.asks.empty()) state.current_flags|=HistoricalStateFlag::EmptyAsk;
}

void HistoricalMarketBook::apply(const nse::HistoricalEvent& event,QualityReport& report) {
    ++report.records_seen;
    begin_session(event.trading_date,report,event.source);
    validate_reference_data(event,report);
    const bool is_order=event.type==nse::HistoricalEventType::OrderAdd||
                        event.type==nse::HistoricalEventType::OrderModify||
                        event.type==nse::HistoricalEventType::OrderCancel;
    const Quantity relevant=event.type==nse::HistoricalEventType::Execution
        ?event.quantity:event.original_quantity;
    auto& state=books_[event.instrument]; state.current_flags=HistoricalStateFlag::None;
    state.phase=event.phase;
    if((event.type==nse::HistoricalEventType::Execution||
        event.type==nse::HistoricalEventType::OrderAdd||
        event.type==nse::HistoricalEventType::OrderModify)&&relevant<=0) {
        state.reference_integrity=false; state.current_flags|=HistoricalStateFlag::InvalidQuantity;
        report.add(issue(QualityIssueCode::NegativeQuantity,IssueSeverity::Error,event,
                         "non-positive normalized quantity"));
        ++report.events_applied; check_book(event,report); return;
    }
    if(is_order&&!event.side) {
        state.reference_integrity=false; state.current_flags|=HistoricalStateFlag::MissingReference;
        report.add(issue(QualityIssueCode::SideMismatch,IssueSeverity::Error,event,
                         "normalized order has no side"));
        ++report.events_applied; check_book(event,report); return;
    }
    if(state.has_time&&event.raw_jiffies<state.last_jiffies) {
        state.current_flags|=HistoricalStateFlag::TimestampRegression;
        report.add(issue(QualityIssueCode::TimestampRegression,IssueSeverity::Error,event,
                         "instrument timestamp moved backwards")); }
    state.last_jiffies=std::max(state.last_jiffies,event.raw_jiffies); state.has_time=true;
    if(event.uncertain_sequence) {
        state.current_flags|=HistoricalStateFlag::AmbiguousSequence;
        state.uncertain=true; ++report.uncertain_events;
        report.add(issue(QualityIssueCode::AmbiguousInterleave,IssueSeverity::Information,event,
                         "order/trade source ordering tied; deterministic source order used"));
    }
    if(event.type==nse::HistoricalEventType::Execution) apply_trade(event,report);
    else if(event.type==nse::HistoricalEventType::OrderAdd||
            event.type==nse::HistoricalEventType::OrderModify||
            event.type==nse::HistoricalEventType::OrderCancel) apply_order(event,report);
    ++report.events_applied; check_book(event,report);
}

HistoricalSnapshot HistoricalMarketBook::snapshot(const nse::InstrumentKey& instrument,
                                                    std::size_t levels) const {
    HistoricalSnapshot out; out.instrument=instrument; out.trading_date=session_date_;
    const auto found=books_.find(instrument); if(found==books_.end()) return out;
    const auto& state=found->second; out.raw_jiffies=state.last_jiffies;
    out.unix_time_micros=state.has_time?nse::unix_micros_from_jiffies(state.last_jiffies):0;
    out.total_visible_bid=state.total_bid; out.total_visible_ask=state.total_ask;
    out.uncertain=state.uncertain; out.reference_integrity=state.reference_integrity;
    out.state_flags=state.current_flags; out.phase=state.phase;
    if(!state.bids.empty()) out.best_bid=state.bids.begin()->first;
    if(!state.asks.empty()) out.best_ask=state.asks.begin()->first;
    for(const auto& [price,level]:state.bids) {
        if(out.bids.size()==levels) break;
        out.bids.push_back({price,level.quantity,level.orders});
    }
    for(const auto& [price,level]:state.asks) {
        if(out.asks.size()==levels) break;
        out.asks.push_back({price,level.quantity,level.orders});
    }
    return out;
}

std::string_view issue_code_name(QualityIssueCode value) noexcept {
    switch(value) {
    case QualityIssueCode::DuplicateOrder:return "duplicate_order";
    case QualityIssueCode::MissingOrderForModify:return "missing_order_for_modify";
    case QualityIssueCode::MissingOrderForCancel:return "missing_order_for_cancel";
    case QualityIssueCode::MissingBuyOrderForTrade:return "missing_buy_order_for_trade";
    case QualityIssueCode::MissingSellOrderForTrade:return "missing_sell_order_for_trade";
    case QualityIssueCode::ExecutionExceedsOrder:return "execution_exceeds_order";
    case QualityIssueCode::SideMismatch:return "side_mismatch";
    case QualityIssueCode::InstrumentMismatch:return "instrument_mismatch";
    case QualityIssueCode::NegativeQuantity:return "negative_quantity";
    case QualityIssueCode::CrossedBook:return "crossed_book";
    case QualityIssueCode::LockedBook:return "locked_book";
    case QualityIssueCode::TimestampRegression:return "timestamp_regression";
    case QualityIssueCode::AmbiguousInterleave:return "ambiguous_interleave";
    case QualityIssueCode::SessionResetWithOpenOrders:return "session_reset_with_open_orders";
    case QualityIssueCode::NonRestingMarketOrder:return "non_resting_market_order";
    case QualityIssueCode::DisclosedRefreshInferred:return "disclosed_refresh_inferred";
    case QualityIssueCode::TickSizeViolation:return "tick_size_violation";
    case QualityIssueCode::LotSizeViolation:return "lot_size_violation";
    case QualityIssueCode::ParseFailure:return "parse_failure";
    }
    return "unknown";
}
std::string_view severity_name(IssueSeverity value) noexcept {
    switch(value) {
    case IssueSeverity::Information:return "information";
    case IssueSeverity::Warning:return "warning";
    case IssueSeverity::Error:return "error";
    }
    return "unknown";
}

} // namespace hft::historical
