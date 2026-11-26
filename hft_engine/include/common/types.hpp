#pragma once

#include <cstdint>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace hft {

using OrderId = std::uint64_t;
using InstrumentId = std::uint32_t;
using ParticipantId = std::uint32_t;
using Sequence = std::uint64_t;
using Timestamp = std::uint64_t; // simulated nanoseconds
using Price = std::int64_t;      // integer ticks
using Quantity = std::int64_t;   // integer units
using Money = std::int64_t;      // smallest configured currency unit

enum class Side { Buy, Sell };
enum class OrderType { Limit, Market };
enum class OrderStatus { New, PartiallyFilled, Filled, Canceled, Rejected, Replaced };
enum class LiquidityRole { Maker, Taker };

inline Side opposite(Side side) noexcept {
    return side == Side::Buy ? Side::Sell : Side::Buy;
}

inline Money checked_notional(Price price, Quantity quantity) {
    if (price < 0 || quantity < 0) throw std::invalid_argument("negative price or quantity");
    const auto product = static_cast<__int128>(price) * static_cast<__int128>(quantity);
    if (product > std::numeric_limits<Money>::max()) throw std::overflow_error("notional overflow");
    return static_cast<Money>(product);
}

inline Money checked_add(Money a, Money b) {
    const auto value = static_cast<__int128>(a) + static_cast<__int128>(b);
    if (value > std::numeric_limits<Money>::max() || value < std::numeric_limits<Money>::min())
        throw std::overflow_error("money addition overflow");
    return static_cast<Money>(value);
}

inline Money checked_signed_product(std::int64_t a, std::int64_t b) {
    const auto value = static_cast<__int128>(a) * static_cast<__int128>(b);
    if (value > std::numeric_limits<Money>::max() || value < std::numeric_limits<Money>::min())
        throw std::overflow_error("signed product overflow");
    return static_cast<Money>(value);
}

struct OrderRequest {
    OrderId order_id{};
    InstrumentId instrument_id{};
    ParticipantId participant_id{};
    Side side{Side::Buy};
    OrderType type{OrderType::Limit};
    Price price{};
    Quantity quantity{};
    Timestamp timestamp{};
};

struct Order {
    OrderId order_id{};
    InstrumentId instrument_id{};
    ParticipantId participant_id{};
    Side side{Side::Buy};
    OrderType type{OrderType::Limit};
    Price price{};
    Quantity original_quantity{};
    Quantity remaining_quantity{};
    Timestamp timestamp{};
    Sequence sequence{};
    OrderStatus status{OrderStatus::New};
};

struct Trade {
    std::uint64_t trade_id{};
    InstrumentId instrument_id{};
    OrderId maker_order_id{};
    OrderId taker_order_id{};
    ParticipantId maker_participant_id{};
    ParticipantId taker_participant_id{};
    Side taker_side{Side::Buy};
    Price price{};
    Quantity quantity{};
    Timestamp timestamp{};
    Sequence sequence{};
};

struct OperationResult {
    bool accepted{false};
    OrderStatus status{OrderStatus::Rejected};
    std::string reason;
    std::optional<Order> order;
    std::vector<Trade> trades;
};

struct DepthLevel { Price price{}; Quantity quantity{}; std::size_t order_count{}; };
struct BookSnapshot {
    InstrumentId instrument_id{};
    std::optional<Price> best_bid;
    std::optional<Price> best_ask;
    std::vector<DepthLevel> bids;
    std::vector<DepthLevel> asks;
    Timestamp timestamp{};
    Sequence sequence{};
};

} // namespace hft

