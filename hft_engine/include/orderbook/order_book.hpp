#pragma once

#include "common/types.hpp"
#include <functional>
#include <list>
#include <map>
#include <unordered_map>
#include <unordered_set>

namespace hft {

class OrderBook {
public:
    explicit OrderBook(InstrumentId instrument_id);
    OperationResult submit(const OrderRequest& request, Sequence sequence);
    OperationResult cancel(OrderId order_id, ParticipantId participant_id,
                           Timestamp timestamp, Sequence sequence);
    OperationResult replace(OrderId order_id, ParticipantId participant_id,
                            Price new_price, Quantity new_quantity,
                            Timestamp timestamp, Sequence sequence);

    [[nodiscard]] std::optional<Price> best_bid() const;
    [[nodiscard]] std::optional<Price> best_ask() const;
    [[nodiscard]] BookSnapshot snapshot(std::size_t levels, Timestamp timestamp,
                                        Sequence sequence) const;
    [[nodiscard]] std::optional<Order> find_order(OrderId order_id) const;
    [[nodiscard]] Quantity resting_quantity(Side side) const;
    [[nodiscard]] std::pair<Money, Quantity> market_notional(Side taker_side,
                                                              Quantity requested) const;
    [[nodiscard]] std::pair<Money, Quantity> immediate_execution_estimate(
        const OrderRequest& request) const;
    [[nodiscard]] std::vector<Money> immediate_execution_notionals(
        const OrderRequest& request) const;
    [[nodiscard]] bool first_match_is_self(const OrderRequest& request) const;
    [[nodiscard]] InstrumentId instrument_id() const noexcept { return instrument_id_; }

private:
    using Queue = std::list<Order>;
    using BidLevels = std::map<Price, Queue, std::greater<Price>>;
    using AskLevels = std::map<Price, Queue, std::less<Price>>;
    struct Locator { Side side; Price price; Queue::iterator iterator; };

    InstrumentId instrument_id_;
    BidLevels bids_;
    AskLevels asks_;
    std::unordered_map<OrderId, Locator> active_;
    std::unordered_map<OrderId, Order> history_;
    std::unordered_set<OrderId> seen_ids_;
    std::uint64_t next_trade_id_{1};

    OperationResult submit_impl(const OrderRequest&, Sequence, bool replacement);
    void rest(Order&& order);
    void erase_active(OrderId order_id);
    bool crosses(const Order& incoming) const;
    template <typename Levels>
    static std::vector<DepthLevel> depth(const Levels& levels, std::size_t count);
};

} // namespace hft

