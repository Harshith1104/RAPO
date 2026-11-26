#include "orderbook/order_book.hpp"
#include <algorithm>

namespace hft {

OrderBook::OrderBook(InstrumentId instrument_id) : instrument_id_(instrument_id) {
    if (instrument_id == 0) throw std::invalid_argument("instrument id must be nonzero");
}

bool OrderBook::crosses(const Order& in) const {
    if (in.side == Side::Buy) {
        if (asks_.empty()) return false;
        return in.type == OrderType::Market || in.price >= asks_.begin()->first;
    }
    if (bids_.empty()) return false;
    return in.type == OrderType::Market || in.price <= bids_.begin()->first;
}

void OrderBook::rest(Order&& order) {
    if (order.side == Side::Buy) {
        auto& queue = bids_[order.price]; queue.push_back(std::move(order));
        auto it = std::prev(queue.end()); active_[it->order_id] = {Side::Buy, it->price, it};
        history_[it->order_id] = *it;
    } else {
        auto& queue = asks_[order.price]; queue.push_back(std::move(order));
        auto it = std::prev(queue.end()); active_[it->order_id] = {Side::Sell, it->price, it};
        history_[it->order_id] = *it;
    }
}

void OrderBook::erase_active(OrderId id) {
    const auto loc = active_.at(id);
    if (loc.side == Side::Buy) {
        auto level = bids_.find(loc.price); level->second.erase(loc.iterator);
        if (level->second.empty()) bids_.erase(level);
    } else {
        auto level = asks_.find(loc.price); level->second.erase(loc.iterator);
        if (level->second.empty()) asks_.erase(level);
    }
    active_.erase(id);
}

OperationResult OrderBook::submit(const OrderRequest& request, Sequence sequence) {
    return submit_impl(request, sequence, false);
}

OperationResult OrderBook::submit_impl(const OrderRequest& req, Sequence sequence, bool replacement) {
    OperationResult out;
    auto reject = [&](std::string reason) {
        out.reason = std::move(reason); out.status = OrderStatus::Rejected; return out;
    };
    if (req.instrument_id != instrument_id_) return reject("wrong instrument");
    if (req.order_id == 0 || req.participant_id == 0) return reject("zero identifier");
    if (req.quantity <= 0) return reject("quantity must be positive");
    if (req.type == OrderType::Limit && req.price <= 0) return reject("limit price must be positive");
    if (!replacement && seen_ids_.contains(req.order_id)) return reject("duplicate order id");
    if (!replacement) seen_ids_.insert(req.order_id);

    Order incoming{req.order_id, req.instrument_id, req.participant_id, req.side,
                   req.type, req.price, req.quantity, req.quantity, req.timestamp,
                   sequence, OrderStatus::New};
    bool self_trade_blocked = false;
    while (incoming.remaining_quantity > 0 && crosses(incoming)) {
        Order* passive = incoming.side == Side::Buy ? &asks_.begin()->second.front()
                                                    : &bids_.begin()->second.front();
        if (passive->participant_id == incoming.participant_id) {
            self_trade_blocked = true; break;
        }
        const Quantity qty = std::min(incoming.remaining_quantity, passive->remaining_quantity);
        checked_notional(passive->price, qty);
        out.trades.push_back(Trade{next_trade_id_++, instrument_id_, passive->order_id,
            incoming.order_id, passive->participant_id, incoming.participant_id,
            incoming.side, passive->price, qty, req.timestamp, sequence});
        incoming.remaining_quantity -= qty; passive->remaining_quantity -= qty;
        incoming.status = incoming.remaining_quantity == 0 ? OrderStatus::Filled
                                                            : OrderStatus::PartiallyFilled;
        passive->status = passive->remaining_quantity == 0 ? OrderStatus::Filled
                                                            : OrderStatus::PartiallyFilled;
        history_[passive->order_id] = *passive;
        if (passive->remaining_quantity == 0) erase_active(passive->order_id);
    }
    out.accepted = true;
    if (incoming.remaining_quantity > 0 && incoming.type == OrderType::Limit && !self_trade_blocked) {
        incoming.status = out.trades.empty() ? OrderStatus::New : OrderStatus::PartiallyFilled;
        rest(Order(incoming));
    } else if (incoming.remaining_quantity > 0) {
        incoming.status = self_trade_blocked && out.trades.empty() ? OrderStatus::Rejected
                                                                   : OrderStatus::Canceled;
        if (incoming.status == OrderStatus::Rejected) out.accepted = false;
        out.reason = self_trade_blocked ? "self-trade prevention" : "unfilled market quantity canceled";
        history_[incoming.order_id] = incoming;
    } else {
        incoming.status = OrderStatus::Filled; history_[incoming.order_id] = incoming;
    }
    out.status = incoming.status; out.order = incoming;
    return out;
}

OperationResult OrderBook::cancel(OrderId id, ParticipantId participant, Timestamp, Sequence) {
    OperationResult out;
    const auto found = active_.find(id);
    if (found == active_.end()) { out.reason = "unknown or stale order"; return out; }
    if (found->second.iterator->participant_id != participant) { out.reason = "not order owner"; return out; }
    Order order = *found->second.iterator; order.status = OrderStatus::Canceled;
    erase_active(id); history_[id] = order;
    out.accepted = true; out.status = order.status; out.order = order; return out;
}

OperationResult OrderBook::replace(OrderId id, ParticipantId participant, Price price,
                                   Quantity quantity, Timestamp timestamp, Sequence sequence) {
    OperationResult out;
    const auto found = active_.find(id);
    if (found == active_.end()) { out.reason = "unknown or stale order"; return out; }
    Order old = *found->second.iterator;
    if (old.participant_id != participant) { out.reason = "not order owner"; return out; }
    if (price <= 0 || quantity <= 0) { out.reason = "invalid replacement"; return out; }
    if (price == old.price && quantity <= old.remaining_quantity) {
        found->second.iterator->remaining_quantity = quantity;
        found->second.iterator->original_quantity -= old.remaining_quantity - quantity;
        history_[id] = *found->second.iterator;
        out.accepted = true; out.status = found->second.iterator->status;
        out.order = *found->second.iterator; return out;
    }
    old.status = OrderStatus::Replaced; erase_active(id); history_[id] = old;
    OrderRequest replacement{id, instrument_id_, participant, old.side, OrderType::Limit,
                             price, quantity, timestamp};
    return submit_impl(replacement, sequence, true);
}

std::optional<Price> OrderBook::best_bid() const { return bids_.empty() ? std::nullopt : std::optional(bids_.begin()->first); }
std::optional<Price> OrderBook::best_ask() const { return asks_.empty() ? std::nullopt : std::optional(asks_.begin()->first); }

template <typename Levels>
std::vector<DepthLevel> OrderBook::depth(const Levels& levels, std::size_t count) {
    std::vector<DepthLevel> result; result.reserve(std::min(count, levels.size()));
    for (const auto& [price, queue] : levels) {
        if (result.size() == count) break;
        Quantity total = 0; for (const auto& order : queue) total += order.remaining_quantity;
        result.push_back({price, total, queue.size()});
    }
    return result;
}

BookSnapshot OrderBook::snapshot(std::size_t levels, Timestamp ts, Sequence seq) const {
    return {instrument_id_, best_bid(), best_ask(), depth(bids_, levels), depth(asks_, levels), ts, seq};
}

std::optional<Order> OrderBook::find_order(OrderId id) const {
    const auto it = history_.find(id); return it == history_.end() ? std::nullopt : std::optional(it->second);
}

Quantity OrderBook::resting_quantity(Side side) const {
    Quantity total = 0;
    if (side == Side::Buy) for (const auto& [p,q] : bids_) for (const auto& o:q) total += o.remaining_quantity;
    else for (const auto& [p,q] : asks_) for (const auto& o:q) total += o.remaining_quantity;
    return total;
}

std::pair<Money, Quantity> OrderBook::market_notional(Side taker_side, Quantity requested) const {
    if (requested <= 0) throw std::invalid_argument("requested quantity must be positive");
    Money notional=0; Quantity filled=0;
    const auto accumulate=[&](const auto& levels) {
        for (const auto& [price,queue]:levels) for (const auto& order:queue) {
            const Quantity take=std::min(requested-filled,order.remaining_quantity);
            notional=checked_add(notional,checked_notional(price,take)); filled+=take;
            if (filled==requested) return;
        }
    };
    if (taker_side==Side::Buy) accumulate(asks_); else accumulate(bids_);
    return {notional,filled};
}

std::pair<Money, Quantity> OrderBook::immediate_execution_estimate(
    const OrderRequest& request) const {
    if (request.quantity <= 0) throw std::invalid_argument("requested quantity must be positive");
    Money notional=0; Quantity filled=0;
    const auto accumulate=[&](const auto& levels) {
        for (const auto& [price,queue]:levels) {
            const bool price_crosses=request.type==OrderType::Market ||
                (request.side==Side::Buy ? request.price>=price : request.price<=price);
            if(!price_crosses) break;
            for (const auto& order:queue) {
                if(order.participant_id==request.participant_id) return;
                const Quantity take=std::min(request.quantity-filled,order.remaining_quantity);
                notional=checked_add(notional,checked_notional(price,take)); filled+=take;
                if(filled==request.quantity) return;
            }
        }
    };
    if(request.side==Side::Buy) accumulate(asks_); else accumulate(bids_);
    return {notional,filled};
}

std::vector<Money> OrderBook::immediate_execution_notionals(
    const OrderRequest& request) const {
    if (request.quantity <= 0) throw std::invalid_argument("requested quantity must be positive");
    std::vector<Money> notionals; Quantity filled=0;
    const auto accumulate=[&](const auto& levels) {
        for (const auto& [price,queue]:levels) {
            const bool price_crosses=request.type==OrderType::Market ||
                (request.side==Side::Buy ? request.price>=price : request.price<=price);
            if(!price_crosses) break;
            for (const auto& order:queue) {
                if(order.participant_id==request.participant_id) return;
                const Quantity take=std::min(request.quantity-filled,order.remaining_quantity);
                notionals.push_back(checked_notional(price,take)); filled+=take;
                if(filled==request.quantity) return;
            }
        }
    };
    if(request.side==Side::Buy) accumulate(asks_); else accumulate(bids_);
    return notionals;
}

bool OrderBook::first_match_is_self(const OrderRequest& request) const {
    if(request.side==Side::Buy) {
        if(asks_.empty()) return false;
        const auto& [price,queue]=*asks_.begin();
        const bool crosses_price=request.type==OrderType::Market||request.price>=price;
        return crosses_price&&!queue.empty()&&queue.front().participant_id==request.participant_id;
    }
    if(bids_.empty()) return false;
    const auto& [price,queue]=*bids_.begin();
    const bool crosses_price=request.type==OrderType::Market||request.price<=price;
    return crosses_price&&!queue.empty()&&queue.front().participant_id==request.participant_id;
}

} // namespace hft
