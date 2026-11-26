#include "execution/historical_execution.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <sstream>

namespace hft::execution {
namespace {

constexpr std::uint32_t gate_phase=1U<<0U,gate_ambiguous=1U<<1U,
    gate_reference=1U<<2U,gate_crossed=1U<<3U,gate_locked=1U<<4U,
    gate_empty=1U<<5U,gate_depth=1U<<6U,gate_session=1U<<7U,
    gate_timestamp=1U<<8U,gate_invalid=1U<<9U;

bool live(HypotheticalOrderState state) {
    return state==HypotheticalOrderState::PendingActivation||
           state==HypotheticalOrderState::Resting||
           state==HypotheticalOrderState::PartiallyFilled||
           state==HypotheticalOrderState::PendingCancel||
           state==HypotheticalOrderState::PendingReplace;
}
bool executable(HypotheticalOrderState state) {
    return state==HypotheticalOrderState::Resting||
           state==HypotheticalOrderState::PartiallyFilled||
           state==HypotheticalOrderState::PendingCancel||
           state==HypotheticalOrderState::PendingReplace;
}
long double midpoint(const historical::HistoricalSnapshot& snapshot) {
    return (static_cast<long double>(*snapshot.best_bid)+*snapshot.best_ask)/2.0L;
}

} // namespace

void HistoricalQualityGate::qualify_session(std::uint32_t date,bool complete) {
    session_readiness_[date]=complete;
}

QualityGateDecision HistoricalQualityGate::evaluate(
    const nse::HistoricalEvent& event,const historical::HistoricalSnapshot& book) const {
    QualityGateDecision result{true,0,{}};
    auto reject=[&](std::uint32_t bit,std::string_view reason) {
        result.tradable=false; result.reason_mask|=bit;
        if(!result.reason.empty()) result.reason+=';';
        result.reason+=reason;
    };
    if(config_.regular_phase_only&&event.phase!=nse::MarketPhase::Regular)
        reject(gate_phase,"outside_regular_phase");
    if(config_.reject_ambiguous_sequence&&
       (event.uncertain_sequence||book.uncertain||historical::has_flag(book.state_flags,
                                                        historical::HistoricalStateFlag::AmbiguousSequence)))
        reject(gate_ambiguous,"ambiguous_event_order");
    if(config_.reject_persistent_reference_damage&&!book.reference_integrity)
        reject(gate_reference,"damaged_order_references");
    if(historical::has_flag(book.state_flags,historical::HistoricalStateFlag::TimestampRegression))
        reject(gate_timestamp,"timestamp_regression");
    if(historical::has_flag(book.state_flags,historical::HistoricalStateFlag::InvalidQuantity))
        reject(gate_invalid,"invalid_event_quantity");
    if(!book.best_bid||!book.best_ask) reject(gate_empty,"empty_book_side");
    else if(*book.best_bid>*book.best_ask) reject(gate_crossed,"crossed_book");
    else if(*book.best_bid==*book.best_ask) reject(gate_locked,"locked_book");
    if(book.total_visible_bid<config_.minimum_visible_depth_each_side||
       book.total_visible_ask<config_.minimum_visible_depth_each_side)
        reject(gate_depth,"insufficient_visible_depth");
    if(config_.require_prequalified_session) {
        const auto found=session_readiness_.find(event.trading_date);
        if(found==session_readiness_.end()||!found->second) reject(gate_session,"session_not_prequalified");
    }
    if(result.reason.empty()) result.reason="tradable";
    return result;
}

HistoricalExecutionConfig HistoricalExecutionConfig::conservative() {
    HistoricalExecutionConfig out; out.model=ExecutionModelKind::Conservative;
    out.queue_ahead_fraction=1.0L; return out;
}
HistoricalExecutionConfig HistoricalExecutionConfig::reference() {
    HistoricalExecutionConfig out; out.model=ExecutionModelKind::Reference;
    out.queue_ahead_fraction=0.5L; return out;
}
HistoricalExecutionConfig HistoricalExecutionConfig::optimistic_upper_bound() {
    HistoricalExecutionConfig out; out.model=ExecutionModelKind::OptimisticUpperBound;
    out.queue_ahead_fraction=0.0L; return out;
}

HistoricalExecutionSimulator::HistoricalExecutionSimulator(HistoricalExecutionConfig config,
                                                             QualityGateConfig gate)
    :config_(std::move(config)),account_(config_.participant_id,config_.initial_cash_paise,config_.fees),
     gate_(gate) {
    if(config_.participant_id==0||config_.instrument_id==0||config_.initial_cash_paise<0||
       config_.maximum_absolute_position<=0||config_.maximum_order_quantity<=0||
       config_.submission_latency_micros<0||config_.cancellation_latency_micros<0||
       config_.replacement_latency_micros<0||config_.queue_ahead_fraction<0||
       config_.additional_queue_ahead<0||config_.taker_slippage_paise<0)
        throw std::invalid_argument("invalid historical execution configuration");
}

Quantity HistoricalExecutionSimulator::depth_at(const historical::HistoricalSnapshot& book,
                                                  Side side,Price price) const {
    const auto& levels=side==Side::Buy?book.bids:book.asks;
    for(const auto& level:levels) if(level.price_paise==price) return level.visible_quantity;
    return 0;
}

Money HistoricalExecutionSimulator::reserved_buying_power(std::optional<OrderId> exclude) const {
    Money reserved=0;
    for(const auto& [id,order]:orders_) {
        if(exclude&&id==*exclude) continue;
        if(!live(order.view.state)||order.view.side!=Side::Buy||order.view.remaining_quantity<=0) continue;
        Price price=order.view.price_paise;
        if(order.view.type==OrderType::Market) {
            if(!current_snapshot_||!current_snapshot_->best_ask) continue;
            price=checked_add(*current_snapshot_->best_ask,config_.taker_slippage_paise);
        }
        const Money notional=checked_notional(price,order.view.remaining_quantity);
        const Money maker=account_.estimated_fee(notional,LiquidityRole::Maker);
        const Money taker=account_.estimated_fee(notional,LiquidityRole::Taker);
        reserved=checked_add(reserved,checked_add(notional,std::max<Money>({0,maker,taker})));
    }
    return reserved;
}

bool HistoricalExecutionSimulator::risk_allows(Side side,Quantity quantity,Price price,
                                                 OrderType type,std::optional<OrderId> exclude,
                                                 std::string& reason) const {
    if(quantity<=0||quantity>config_.maximum_order_quantity) {reason="invalid_or_oversized_quantity";return false;}
    if(type==OrderType::Limit&&price<=0) {reason="invalid_limit_price";return false;}
    Quantity buys=0,sells=0;
    for(const auto& [id,order]:orders_) {
        if(exclude&&id==*exclude) continue;
        if(!live(order.view.state)) continue;
        if(order.view.side==Side::Buy) buys+=order.view.remaining_quantity;
        else sells+=order.view.remaining_quantity;
    }
    if(side==Side::Buy) buys+=quantity; else sells+=quantity;
    const Quantity position=account_.position(config_.instrument_id);
    if(position+buys>config_.maximum_absolute_position||
       position-sells< -config_.maximum_absolute_position) {
        reason="worst_case_position_limit"; return false;
    }
    if(config_.enforce_cash&&side==Side::Buy) {
        Price reserve_price=price;
        if(type==OrderType::Market) {
            if(!current_snapshot_||!current_snapshot_->best_ask) {reason="market_order_without_ask";return false;}
            reserve_price=checked_add(*current_snapshot_->best_ask,config_.taker_slippage_paise);
        }
        const Money notional=checked_notional(reserve_price,quantity);
        const Money maker=account_.estimated_fee(notional,LiquidityRole::Maker);
        const Money taker=account_.estimated_fee(notional,LiquidityRole::Taker);
        const Money required=checked_add(reserved_buying_power(exclude),
            checked_add(notional,std::max<Money>({0,maker,taker})));
        if(required>account_.cash()) {reason="insufficient_cash_including_fees";return false;}
    }
    return true;
}

ExecutionOperationResult HistoricalExecutionSimulator::submit(const HypotheticalOrderRequest& request) {
    if(!current_snapshot_) return {false,"no_historical_observation",{}};
    if(request.decision_time_micros!=current_snapshot_->unix_time_micros)
        return {false,"decision_timestamp_must_equal_latest_observation",{}};
    if(!last_gate_.tradable) return {false,"quality_gate:"+last_gate_.reason,{}};
    if(request.order_id==0||orders_.contains(request.order_id))
        return {false,"invalid_or_duplicate_order_id",{}};
    std::string reason;
    if(!risk_allows(request.side,request.quantity,request.price_paise,request.type,{},reason))
        return {false,reason,{}};
    SimOrder order;
    order.view={request.order_id,request.side,request.type,request.price_paise,
                request.quantity,request.quantity,0,HypotheticalOrderState::PendingActivation,
                request.decision_time_micros,
                request.decision_time_micros+config_.submission_latency_micros};
    if(current_snapshot_->best_bid&&current_snapshot_->best_ask)
        order.decision_mid=midpoint(*current_snapshot_);
    orders_.emplace(request.order_id,order); order_sequence_.push_back(request.order_id);
    ++submissions_; submitted_quantity_+=request.quantity;
    return {true,"accepted_pending_latency",orders_.at(request.order_id).view};
}

ExecutionOperationResult HistoricalExecutionSimulator::cancel(OrderId id,std::int64_t decision_time) {
    const auto found=orders_.find(id);
    if(!current_snapshot_||decision_time!=current_snapshot_->unix_time_micros)
        return {false,"decision_timestamp_must_equal_latest_observation",{}};
    if(found==orders_.end()||!live(found->second.view.state)) return {false,"order_not_active",{}};
    if(found->second.cancel_due) return {false,"cancel_already_pending",found->second.view};
    found->second.cancel_due=decision_time+config_.cancellation_latency_micros;
    found->second.view.state=HypotheticalOrderState::PendingCancel; ++cancel_requests_;
    return {true,"cancel_pending_latency",found->second.view};
}

ExecutionOperationResult HistoricalExecutionSimulator::replace(OrderId id,Price price,Quantity quantity,
                                                                 std::int64_t decision_time) {
    const auto found=orders_.find(id);
    if(!current_snapshot_||decision_time!=current_snapshot_->unix_time_micros)
        return {false,"decision_timestamp_must_equal_latest_observation",{}};
    if(found==orders_.end()||!executable(found->second.view.state)||found->second.cancel_due)
        return {false,"order_not_replaceable",{}};
    std::string reason;
    if(!risk_allows(found->second.view.side,quantity,price,found->second.view.type,id,reason))
        return {false,reason,found->second.view};
    found->second.replace_due=decision_time+config_.replacement_latency_micros;
    found->second.replacement_price=price; found->second.replacement_quantity=quantity;
    found->second.view.state=HypotheticalOrderState::PendingReplace;
    return {true,"replace_pending_latency",found->second.view};
}

void HistoricalExecutionSimulator::activate(SimOrder& order,
                                              const historical::HistoricalSnapshot& book,
                                              std::int64_t time) {
    if(!last_gate_.tradable) {order.view.state=HypotheticalOrderState::Rejected;return;}
    order.view.activation_time_micros=time;
    const bool crossing=order.view.type==OrderType::Market||
        (order.view.side==Side::Buy&&book.best_ask&&order.view.price_paise>=*book.best_ask)||
        (order.view.side==Side::Sell&&book.best_bid&&order.view.price_paise<=*book.best_bid);
    if(crossing) {
        const auto touch=order.view.side==Side::Buy?book.best_ask:book.best_bid;
        if(touch) {
            const Quantity depth=depth_at(book,opposite(order.view.side),*touch);
            const Quantity quantity=std::min(order.view.remaining_quantity,depth);
            Price price=order.view.side==Side::Buy
                ?checked_add(*touch,config_.taker_slippage_paise)
                :checked_add(*touch,-config_.taker_slippage_paise);
            if(quantity>0&&price>0) fill(order,quantity,price,LiquidityRole::Taker,
                ExecutionEvidence::DisplayedLiquidityAssumption,time,0,book);
        }
        if(order.view.type==OrderType::Market&&order.view.remaining_quantity>0) {
            order.view.state=HypotheticalOrderState::Expired; return;
        }
    }
    if(order.view.remaining_quantity>0) {
        const Quantity displayed=depth_at(book,order.view.side,order.view.price_paise);
        const long double estimated=static_cast<long double>(displayed)*config_.queue_ahead_fraction;
        const auto capped=std::min<long double>(estimated,std::numeric_limits<Quantity>::max());
        order.view.queue_ahead=static_cast<Quantity>(std::ceil(capped))+config_.additional_queue_ahead;
        order.view.state=HypotheticalOrderState::Resting;
    }
}

void HistoricalExecutionSimulator::process_commands(std::int64_t time,bool inclusive,
                                                      const historical::HistoricalSnapshot& book) {
    auto due=[&](std::int64_t value){return inclusive?value<=time:value<time;};
    for(const auto id:order_sequence_) {
        auto& order=orders_.at(id);
        if(order.view.state==HypotheticalOrderState::PendingActivation&&
           due(order.view.activation_time_micros)) activate(order,book,order.view.activation_time_micros);
        if(order.cancel_due&&due(*order.cancel_due)&&live(order.view.state)) {
            order.view.state=HypotheticalOrderState::Canceled; order.cancel_due.reset();
            order.replace_due.reset(); ++cancel_completions_; continue;
        }
        if(order.replace_due&&due(*order.replace_due)&&live(order.view.state)) {
            std::string rejection;
            if(!risk_allows(order.view.side,order.replacement_quantity,order.replacement_price,
                            order.view.type,id,rejection)) {
                order.replace_due.reset();
                order.view.state=order.view.remaining_quantity<order.view.original_quantity
                    ?HypotheticalOrderState::PartiallyFilled:HypotheticalOrderState::Resting;
                continue;
            }
            if(order.replacement_quantity>order.view.remaining_quantity)
                submitted_quantity_+=order.replacement_quantity-order.view.remaining_quantity;
            order.view.price_paise=order.replacement_price;
            order.view.original_quantity=order.replacement_quantity;
            order.view.remaining_quantity=order.replacement_quantity;
            order.replace_due.reset();
            const Quantity displayed=depth_at(book,order.view.side,order.view.price_paise);
            order.view.queue_ahead=static_cast<Quantity>(std::ceil(
                static_cast<long double>(displayed)*config_.queue_ahead_fraction))+
                config_.additional_queue_ahead;
            order.view.state=HypotheticalOrderState::Resting;
        }
    }
}

std::optional<Side> HistoricalExecutionSimulator::infer_aggressor(
    const nse::HistoricalEvent& event) const {
    if(previous_snapshot_&&previous_snapshot_->best_bid&&previous_snapshot_->best_ask) {
        const long double mid=midpoint(*previous_snapshot_);
        if(event.price_paise>mid) return Side::Buy;
        if(event.price_paise<mid) return Side::Sell;
    }
    if(config_.model!=ExecutionModelKind::Conservative&&last_trade_price_) {
        if(event.price_paise>*last_trade_price_) return Side::Buy;
        if(event.price_paise<*last_trade_price_) return Side::Sell;
        return last_trade_aggressor_;
    }
    return {};
}

void HistoricalExecutionSimulator::process_observed_trade(
    const nse::HistoricalEvent& event,const historical::HistoricalSnapshot& book) {
    std::ostringstream key; key<<event.source.file<<':'<<event.source.stream_number<<':'
        <<event.source.record_number<<':'<<(event.has_trade_id?event.trade_id:0);
    if(!consumed_trade_keys_.insert(key.str()).second) return;
    const auto aggressor=infer_aggressor(event); Quantity available=event.quantity;
    for(const auto id:order_sequence_) {
        if(available<=0) break;
        auto& order=orders_.at(id); if(!executable(order.view.state)) continue;
        const bool direction_ok=aggressor
            ?*aggressor==opposite(order.view.side)
            :config_.model==ExecutionModelKind::OptimisticUpperBound;
        const bool price_ok=order.view.side==Side::Buy
            ?event.price_paise<=order.view.price_paise:event.price_paise>=order.view.price_paise;
        if(!direction_ok||!price_ok) continue;
        Quantity flow=available;
        if(event.price_paise==order.view.price_paise&&order.view.queue_ahead>0) {
            const Quantity depleted=std::min(order.view.queue_ahead,flow);
            order.view.queue_ahead-=depleted; flow-=depleted; available-=depleted;
        } else if(event.price_paise!=order.view.price_paise) order.view.queue_ahead=0;
        const Quantity quantity=std::min(order.view.remaining_quantity,flow);
        if(quantity<=0) continue;
        const auto evidence=aggressor?ExecutionEvidence::InferredTradeDirection:
            ExecutionEvidence::OptimisticTouchAssumption;
        fill(order,quantity,event.price_paise,LiquidityRole::Maker,evidence,
             event.unix_time_micros,event.trade_id,book);
        available-=quantity;
    }
    last_trade_price_=event.price_paise; if(aggressor) last_trade_aggressor_=aggressor;
}

void HistoricalExecutionSimulator::fill(SimOrder& order,Quantity quantity,Price price,
                                          LiquidityRole role,ExecutionEvidence evidence,
                                          std::int64_t time,std::uint64_t trade_id,
                                          const historical::HistoricalSnapshot& book) {
    quantity=std::min(quantity,order.view.remaining_quantity); if(quantity<=0) return;
    if(config_.enforce_cash&&order.view.side==Side::Buy) {
        Quantity low=0,high=quantity;
        while(low<high) {
            const Quantity probe=low+(high-low+1)/2;
            const Money notional=checked_notional(price,probe);
            const Money fee=account_.estimated_fee(notional,role);
            if(checked_add(notional,fee)<=account_.cash()) low=probe; else high=probe-1;
        }
        quantity=low; if(quantity<=0) return;
    }
    const Quantity position=account_.position(config_.instrument_id);
    if(order.view.side==Side::Buy)
        quantity=std::min(quantity,config_.maximum_absolute_position-position);
    else quantity=std::min(quantity,config_.maximum_absolute_position+position);
    if(quantity<=0) return;
    const Money before_fee=account_.fees_paid();
    account_.apply_fill(config_.instrument_id,order.view.side,price,quantity,role);
    const Money fee=account_.fees_paid()-before_fee;
    order.view.remaining_quantity-=quantity; filled_quantity_+=quantity;
    order.view.state=order.view.remaining_quantity==0?HypotheticalOrderState::Filled:
                                                       HypotheticalOrderState::PartiallyFilled;
    fills_.push_back({next_fill_id_++,order.view.order_id,order.view.side,price,quantity,role,
                      evidence,time,trade_id,fee,order.decision_mid});
    execution_latencies_.push_back(time-order.view.decision_time_micros);
    if(evidence!=ExecutionEvidence::ObservedTradeFlow) ++queue_uncertain_fills_;
    if(book.best_bid&&book.best_ask) {
        const long double mid=midpoint(book);
        spread_capture_+=(order.view.side==Side::Buy?mid-price:price-mid)*quantity;
    }
    pending_adverse_.push_back({observation_index_+config_.adverse_selection_horizon_events,
                                order.view.side,price});
}

void HistoricalExecutionSimulator::update_adverse_selection(
    const historical::HistoricalSnapshot& book) {
    if(!book.best_bid||!book.best_ask) return;
    const long double mid=midpoint(book);
    while(!pending_adverse_.empty()&&pending_adverse_.front().due_observation<=observation_index_) {
        const auto item=pending_adverse_.front(); pending_adverse_.pop_front();
        adverse_sum_+=item.side==Side::Buy?mid-item.price:item.price-mid; ++adverse_count_;
    }
}

void HistoricalExecutionSimulator::mark_and_sample(const historical::HistoricalSnapshot& book) {
    if(book.best_bid&&book.best_ask) account_.mark(config_.instrument_id,
        static_cast<Price>(midpoint(book)));
    const Quantity position=account_.position(config_.instrument_id);
    inventory_abs_sum_+=std::abs(static_cast<long double>(position)); ++inventory_samples_;
    max_abs_inventory_=std::max(max_abs_inventory_,std::abs(position));
    update_adverse_selection(book);
}

void HistoricalExecutionSimulator::observe(const nse::HistoricalEvent& event,
                                             const historical::HistoricalSnapshot& book) {
    if(current_session_!=0&&event.trading_date!=current_session_) finish_session();
    current_session_=event.trading_date;
    if(previous_snapshot_) process_commands(event.unix_time_micros,false,*previous_snapshot_);
    current_snapshot_=book; last_gate_=gate_.evaluate(event,book); if(!last_gate_.tradable) ++blocked_;
    if(last_gate_.tradable&&event.type==nse::HistoricalEventType::Execution)
        process_observed_trade(event,book);
    process_commands(event.unix_time_micros,true,book);
    ++observation_index_; mark_and_sample(book); previous_snapshot_=book;
}

void HistoricalExecutionSimulator::cancel_all(HypotheticalOrderState state) {
    for(auto& [id,order]:orders_) if(live(order.view.state)) order.view.state=state;
}

void HistoricalExecutionSimulator::finish_session() {
    cancel_all(HypotheticalOrderState::Expired);
    if(config_.end_of_session==EndOfSessionPositionTreatment::LiquidateAtTouch&&
       current_snapshot_&&last_gate_.tradable) {
        const Quantity position=account_.position(config_.instrument_id);
        if(position!=0) {
            const Side side=position>0?Side::Sell:Side::Buy;
            const auto touch=side==Side::Buy?current_snapshot_->best_ask:current_snapshot_->best_bid;
            if(touch) {
                Price price=side==Side::Buy?checked_add(*touch,config_.taker_slippage_paise)
                                           :checked_add(*touch,-config_.taker_slippage_paise);
                const Money before=account_.fees_paid();
                account_.apply_fill(config_.instrument_id,side,price,std::abs(position),LiquidityRole::Taker);
                fills_.push_back({next_fill_id_++,0,side,price,std::abs(position),LiquidityRole::Taker,
                    ExecutionEvidence::DisplayedLiquidityAssumption,current_snapshot_->unix_time_micros,0,
                    account_.fees_paid()-before,{}});
                filled_quantity_+=std::abs(position); ++queue_uncertain_fills_;
            }
        }
    }
}

std::optional<HypotheticalOrderView> HistoricalExecutionSimulator::order(OrderId id) const {
    const auto found=orders_.find(id); return found==orders_.end()?std::nullopt:
                                                           std::optional(found->second.view);
}
std::vector<HypotheticalOrderView> HistoricalExecutionSimulator::active_orders() const {
    std::vector<HypotheticalOrderView> result;
    for(const auto id:order_sequence_) if(live(orders_.at(id).view.state)) result.push_back(orders_.at(id).view);
    return result;
}

ExecutionMetrics HistoricalExecutionSimulator::metrics() const {
    ExecutionMetrics out; out.gross_pnl_paise=account_.gross_pnl(); out.net_pnl_paise=account_.net_pnl();
    out.fees_paise=account_.fees_paid(); out.spread_capture_paise=spread_capture_;
    out.inventory_pnl_paise=account_.unrealized_pnl();
    out.fill_ratio=submitted_quantity_?static_cast<long double>(filled_quantity_)/submitted_quantity_:0;
    out.cancellation_ratio=cancel_requests_?static_cast<long double>(cancel_completions_)/cancel_requests_:0;
    out.average_absolute_inventory=inventory_samples_?inventory_abs_sum_/inventory_samples_:0;
    out.maximum_absolute_inventory=max_abs_inventory_; out.maximum_drawdown=account_.maximum_drawdown();
    out.average_adverse_selection_paise=adverse_count_?adverse_sum_/adverse_count_:0;
    out.queue_uncertain_fills=queue_uncertain_fills_;
    if(!execution_latencies_.empty()) {
        long double sum=0; for(const auto value:execution_latencies_) sum+=value;
        out.average_execution_latency_micros=sum/execution_latencies_.size();
        auto sorted=execution_latencies_; std::sort(sorted.begin(),sorted.end());
        const std::size_t index=(sorted.size()*95U+99U)/100U-1U; out.p95_execution_latency_micros=sorted[index];
    }
    out.submissions=submissions_; out.cancellations_requested=cancel_requests_;
    out.cancellations_completed=cancel_completions_; out.submitted_quantity=submitted_quantity_;
    out.filled_quantity=filled_quantity_; out.quality_blocked_observations=blocked_; return out;
}

std::string_view execution_model_name(ExecutionModelKind value) noexcept {
    switch(value) {
    case ExecutionModelKind::Conservative:return "conservative";
    case ExecutionModelKind::Reference:return "reference";
    case ExecutionModelKind::OptimisticUpperBound:return "optimistic_upper_bound";
    } return "unknown";
}
std::string_view execution_evidence_name(ExecutionEvidence value) noexcept {
    switch(value) {
    case ExecutionEvidence::ObservedTradeFlow:return "observed_trade_flow";
    case ExecutionEvidence::InferredTradeDirection:return "observed_flow_inferred_direction";
    case ExecutionEvidence::DisplayedLiquidityAssumption:return "displayed_liquidity_assumption";
    case ExecutionEvidence::OptimisticTouchAssumption:return "optimistic_touch_assumption";
    } return "unknown";
}

} // namespace hft::execution
