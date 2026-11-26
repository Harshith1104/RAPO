#include "exchange/exchange.hpp"
#include <fstream>
#include <sstream>
#include <algorithm>
#include <cmath>
#include <string>

namespace hft {

MarketEvent reconstruct_event(const EventRecord& record) {
    if (record.schema_version != EVENT_JOURNAL_SCHEMA)
        throw std::invalid_argument("unsupported event journal schema");
    return record.input;
}

void SimulatedExchange::add_instrument(InstrumentConfig config) {
    if (config.instrument_id == 0 || config.symbol.empty() || config.tick_size <= 0 || config.lot_size <= 0)
        throw std::invalid_argument("invalid instrument config");
    if (instruments_.contains(config.instrument_id)) throw std::invalid_argument("duplicate instrument");
    instruments_.emplace(config.instrument_id, config);
    books_.emplace(config.instrument_id, OrderBook(config.instrument_id));
}

void SimulatedExchange::add_participant(ParticipantId id, Money cash, RiskLimits limits,
                                        FeeSchedule fees) {
    if (accounts_.contains(id)) throw std::invalid_argument("duplicate participant");
    accounts_.emplace(id, Account(id, cash, fees)); risks_.emplace(id, RiskManager(limits));
}

bool SimulatedExchange::advance_time(Timestamp timestamp) {
    if (timestamp < now_) return false;
    now_ = timestamp; ++sequence_; return true;
}

OperationResult SimulatedExchange::reject(const MarketEvent& input, std::string reason) {
    OperationResult result; result.reason=std::move(reason);
    record(input,result);
    return result;
}

void SimulatedExchange::record(const MarketEvent& input, const OperationResult& result) {
    log_.push_back({std::string(EVENT_JOURNAL_SCHEMA),sequence_,input,result.accepted,
                    result.status,result.reason,result.trades});
}

void SimulatedExchange::account_for(const std::vector<Trade>& new_trades) {
    update_reservations_for_trades(new_trades);
    for (const auto& trade : new_trades) {
        const Side maker_side = opposite(trade.taker_side);
        if (accounts_.contains(trade.maker_participant_id))
            accounts_.at(trade.maker_participant_id).apply_fill(trade.instrument_id, maker_side,
                trade.price, trade.quantity, LiquidityRole::Maker);
        if (accounts_.contains(trade.taker_participant_id))
            accounts_.at(trade.taker_participant_id).apply_fill(trade.instrument_id, trade.taker_side,
                trade.price, trade.quantity, LiquidityRole::Taker);
        for (auto& [id, account] : accounts_) account.mark(trade.instrument_id, trade.price);
        trades_.push_back(trade);
    }
}

void SimulatedExchange::update_reservations_for_trades(const std::vector<Trade>& new_trades) {
    for (const auto& trade:new_trades) {
        const auto it=reservations_.find(trade.maker_order_id);
        if (it!=reservations_.end()) {
            it->second.quantity-=trade.quantity;
            if (it->second.quantity==0) reservations_.erase(it);
        }
    }
}

RiskDecision SimulatedExchange::reserved_risk_check(const OrderRequest& request,
                                                     std::optional<OrderId> exclude) const {
    const auto& account_ref=accounts_.at(request.participant_id);
    const auto& manager=risks_.at(request.participant_id);
    const auto& limits=manager.limits();
    if(manager.stopped()) return {false,"emergency stop: "+manager.stop_reason()};
    if(request.quantity<=0) return {false,"quantity must be positive"};
    if(request.quantity>limits.max_order_quantity) return {false,"maximum order quantity"};
    try {
        const auto estimate=books_.at(request.instrument_id).immediate_execution_estimate(request);
        const auto execution_notionals=
            books_.at(request.instrument_id).immediate_execution_notionals(request);
        const Quantity possible_new=request.type==OrderType::Market?estimate.second:request.quantity;
        __int128 pending_buys=0, pending_sells=0;
        Money reserved_gross=0, reserved_cash=0;
        for(const auto& [id,r]:reservations_) {
            if(exclude&&id==*exclude) continue;
            if(r.participant!=request.participant_id) continue;
            const Money amount=checked_notional(r.price,r.quantity);
            reserved_gross=checked_add(reserved_gross,amount);
            if(r.side==Side::Buy) {
                const Money maker_fee=account_ref.estimated_fee(amount,LiquidityRole::Maker);
                reserved_cash=checked_add(reserved_cash,
                    checked_add(amount,std::max<Money>(maker_fee,0)));
            }
            if(r.instrument==request.instrument_id) {
                if(r.side==Side::Buy) pending_buys+=r.quantity;
                else pending_sells+=r.quantity;
            }
        }
        if(request.side==Side::Buy) pending_buys+=possible_new;
        else pending_sells+=possible_new;
        const __int128 current=account_ref.position(request.instrument_id);
        const __int128 worst_long=current+pending_buys;
        const __int128 worst_short=current-pending_sells;
        if(worst_long>static_cast<__int128>(limits.max_position)||
           worst_long>static_cast<__int128>(limits.max_inventory)||
           worst_short< -static_cast<__int128>(limits.max_position)||
           worst_short< -static_cast<__int128>(limits.max_inventory))
            return {false,"worst-case position/inventory limit including open orders"};

        const Money proposed_exposure=request.type==OrderType::Limit
            ? checked_notional(request.price,request.quantity):estimate.first;
        if(checked_add(checked_add(account_ref.gross_exposure(),reserved_gross),proposed_exposure)
           >limits.max_gross_exposure)
            return {false,"gross exposure including open orders"};
        if(limits.enforce_cash&&request.side==Side::Buy) {
            Money taker_fees=0;
            for(const Money notional:execution_notionals)
                taker_fees=checked_add(taker_fees,std::max<Money>(
                    account_ref.estimated_fee(notional,LiquidityRole::Taker),0));
            Money proposed_cash=0;
            if(request.type==OrderType::Market) {
                proposed_cash=checked_add(estimate.first,taker_fees);
            } else {
                const Money taker_cash=checked_add(estimate.first,taker_fees);
                const Quantity resting=request.quantity-estimate.second;
                const Money resting_notional=checked_notional(request.price,resting);
                const Money maker_cash=checked_add(resting_notional,std::max<Money>(
                    account_ref.estimated_fee(resting_notional,LiquidityRole::Maker),0));
                proposed_cash=checked_add(taker_cash,maker_cash);
            }
            if(checked_add(reserved_cash,proposed_cash)>account_ref.cash())
                return {false,"insufficient unreserved cash including fees"};
        }
    } catch(const std::exception& e) { return {false,e.what()}; }
    return {true,{}};
}

OperationResult SimulatedExchange::submit(const OrderRequest& request) {
    MarketEvent input; input.type=EventType::Submit; input.order=request;
    input.order_id=request.order_id; input.participant_id=request.participant_id;
    input.timestamp=request.timestamp;
    if (!advance_time(request.timestamp)) {
        ++sequence_; return reject(input,"stale timestamp");
    }
    if (!instruments_.contains(request.instrument_id))
        return reject(input,"unknown instrument");
    if (!accounts_.contains(request.participant_id))
        return reject(input,"unknown participant");
    if (global_order_ids_.contains(request.order_id))
        return reject(input,"duplicate global order id");
    const auto& config=instruments_.at(request.instrument_id);
    if (request.quantity <= 0 || request.quantity % config.lot_size != 0)
        return reject(input,"invalid lot quantity");
    if (request.type==OrderType::Limit && (request.price<=0 || request.price%config.tick_size!=0))
        return reject(input,"invalid tick price");
    if (request.type==OrderType::Market) {
        const auto available=books_.at(request.instrument_id).market_notional(request.side,request.quantity);
        if (available.second==0) return reject(input,"no market liquidity");
    }
    const auto decision=reserved_risk_check(request);
    if (!decision.allowed) return reject(input,decision.reason);
    auto result=books_.at(request.instrument_id).submit(request,sequence_);
    if (result.accepted) { global_order_ids_.insert(request.order_id);
                           order_instruments_[request.order_id]=request.instrument_id; }
    account_for(result.trades);
    if (result.accepted && result.order && result.order->remaining_quantity>0 &&
        result.order->type==OrderType::Limit && result.status!=OrderStatus::Rejected)
        reservations_[request.order_id]={request.participant_id,request.instrument_id,request.side,
                                         request.price,result.order->remaining_quantity};
    record(input,result);
    return result;
}

OperationResult SimulatedExchange::cancel(OrderId id, ParticipantId participant, Timestamp timestamp) {
    MarketEvent input; input.type=EventType::Cancel; input.order_id=id;
    input.participant_id=participant; input.timestamp=timestamp;
    if (!advance_time(timestamp)) { ++sequence_; return reject(input,"stale timestamp"); }
    if (!order_instruments_.contains(id)) return reject(input,"unknown order id");
    const auto instrument=order_instruments_.at(id);
    input.order.instrument_id=instrument;
    auto result=books_.at(instrument).cancel(id,participant,timestamp,sequence_);
    if(result.accepted) reservations_.erase(id);
    record(input,result); return result;
}

OperationResult SimulatedExchange::replace(OrderId id, ParticipantId participant, Price price,
                                           Quantity quantity, Timestamp timestamp) {
    MarketEvent input; input.type=EventType::Replace; input.order_id=id;
    input.participant_id=participant; input.new_price=price;
    input.new_quantity=quantity; input.timestamp=timestamp;
    if (!advance_time(timestamp)) { ++sequence_; return reject(input,"stale timestamp"); }
    if (!order_instruments_.contains(id)) return reject(input,"unknown order id");
    const auto instrument=order_instruments_.at(id); const auto& config=instruments_.at(instrument);
    input.order.instrument_id=instrument;
    if (price<=0 || price%config.tick_size!=0 || quantity<=0 || quantity%config.lot_size!=0)
        return reject(input,"invalid replacement tick/lot");
    const auto existing=books_.at(instrument).find_order(id);
    if (!existing || (existing->status!=OrderStatus::New &&
                      existing->status!=OrderStatus::PartiallyFilled) ||
        !reservations_.contains(id)) return reject(input,"unknown or inactive order");
    if(existing->participant_id!=participant || reservations_.at(id).participant!=participant)
        return reject(input,"not order owner");
    OrderRequest risk_req{id,instrument,existing->participant_id,existing->side,
                          OrderType::Limit,price,quantity,timestamp};
    input.order=risk_req;
    if(books_.at(instrument).first_match_is_self(risk_req))
        return reject(input,"replacement blocked by self-trade prevention");
    const auto decision=reserved_risk_check(risk_req,id);
    if (!decision.allowed) return reject(input,decision.reason);
    auto result=books_.at(instrument).replace(id,participant,price,quantity,timestamp,sequence_);
    if(!result.accepted) { record(input,result); return result; }
    reservations_.erase(id);
    account_for(result.trades); record(input,result);
    if(result.order&&result.order->remaining_quantity>0&&result.status!=OrderStatus::Rejected)
        reservations_[id]={participant,instrument,existing->side,price,result.order->remaining_quantity};
    return result;
}

OperationResult SimulatedExchange::process(const MarketEvent& event) {
    if (event.type==EventType::Submit) return submit(event.order);
    if (event.type==EventType::Cancel) return cancel(event.order_id,event.participant_id,event.timestamp);
    return replace(event.order_id,event.participant_id,event.new_price,event.new_quantity,event.timestamp);
}
void SimulatedExchange::replay(IMarketEventAdapter& adapter) {
    while (auto event=adapter.next()) process(*event);
}
BookSnapshot SimulatedExchange::snapshot(InstrumentId id,std::size_t levels) const {
    if (!books_.contains(id)) throw std::out_of_range("unknown instrument");
    return books_.at(id).snapshot(levels,now_,sequence_);
}
Quantity SimulatedExchange::position(ParticipantId p,InstrumentId i) const { return account(p).position(i); }
const Account& SimulatedExchange::account(ParticipantId id) const { return accounts_.at(id); }
void SimulatedExchange::emergency_stop(ParticipantId id, std::string reason) {
    risks_.at(id).emergency_stop(std::move(reason));
}
void SimulatedExchange::reset_emergency_stop(ParticipantId id) { risks_.at(id).reset_stop(); }

void SimulatedExchange::mark_to_mid(InstrumentId instrument) {
    const auto book=snapshot(instrument,1);
    if(!book.best_bid||!book.best_ask) throw std::runtime_error("two-sided book required for mid mark");
    const Price mid=*book.best_bid+(*book.best_ask-*book.best_bid)/2;
    for(auto& [id,account_ref]:accounts_) account_ref.mark(instrument,mid);
}

Money SimulatedExchange::executable_liquidation_value(ParticipantId participant) const {
    const auto& account_ref=account(participant); Money value=account_ref.cash();
    for(const auto& [instrument,config]:instruments_) {
        const Quantity quantity=account_ref.position(instrument); if(quantity==0) continue;
        const auto book=snapshot(instrument,1);
        const auto price=quantity>0?book.best_bid:book.best_ask;
        if(!price) throw std::runtime_error("missing executable side for liquidation mark");
        value=checked_add(value,checked_signed_product(quantity,*price));
    }
    return value;
}

void SimulatedExchange::write_event_log_csv(const std::filesystem::path& path) const {
    std::ofstream out(path); if (!out) throw std::runtime_error("cannot open event log");
    const auto quote=[](const std::string& value) {
        std::string escaped; escaped.reserve(value.size()+2); escaped.push_back('"');
        for(const char c:value) { if(c=='"') escaped.push_back('"'); escaped.push_back(c); }
        escaped.push_back('"'); return escaped;
    };
    out << "schema_version,sequence,timestamp,event_type,order_id,instrument_id,"
           "participant_id,side,order_type,price,quantity,new_price,new_quantity,"
           "accepted,status,reason,executions\n";
    for (const auto& e:log_) {
        const auto& input=e.input;
        std::ostringstream executions;
        for(std::size_t i=0;i<e.executions.size();++i) {
            if(i) executions<<';';
            const auto& t=e.executions[i];
            executions<<t.trade_id<<':'<<t.instrument_id<<':'<<t.maker_order_id<<':'
                <<t.taker_order_id<<':'<<t.maker_participant_id<<':'
                <<t.taker_participant_id<<':'<<static_cast<int>(t.taker_side)<<':'
                <<t.price<<':'<<t.quantity<<':'<<t.timestamp<<':'<<t.sequence;
        }
        out<<quote(e.schema_version)<<','<<e.sequence<<','<<input.timestamp<<','
           <<static_cast<int>(input.type)<<','<<input.order_id<<','
           <<input.order.instrument_id<<','<<input.participant_id<<','
           <<static_cast<int>(input.order.side)<<','<<static_cast<int>(input.order.type)<<','
           <<input.order.price<<','<<input.order.quantity<<','<<input.new_price<<','
           <<input.new_quantity<<','<<e.accepted<<','<<static_cast<int>(e.status)<<','
           <<quote(e.reason)<<','<<quote(executions.str())<<'\n';
    }
}

} // namespace hft
