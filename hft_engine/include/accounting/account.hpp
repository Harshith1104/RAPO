#pragma once

#include "common/types.hpp"
#include <deque>
#include <unordered_map>

namespace hft {

struct FeeSchedule { std::int64_t maker_ppm{0}; std::int64_t taker_ppm{0}; };
struct PositionView {
    Quantity quantity{};
    long double average_acquisition_price{};
    Money realized_pnl{};
    Money unrealized_pnl{};
};

class Account {
public:
    Account(ParticipantId id, Money initial_cash, FeeSchedule fees = {});
    void apply_fill(InstrumentId instrument, Side side, Price price, Quantity quantity,
                    LiquidityRole role);
    void mark(InstrumentId instrument, Price price);
    [[nodiscard]] ParticipantId id() const noexcept { return id_; }
    [[nodiscard]] Money initial_cash() const noexcept { return initial_cash_; }
    [[nodiscard]] Money cash() const noexcept { return cash_; }
    [[nodiscard]] Money fees_paid() const noexcept { return fees_paid_; }
    [[nodiscard]] Quantity position(InstrumentId instrument) const;
    [[nodiscard]] PositionView position_view(InstrumentId instrument) const;
    [[nodiscard]] Money realized_pnl() const;
    [[nodiscard]] Money unrealized_pnl() const;
    [[nodiscard]] Money gross_pnl() const;
    [[nodiscard]] Money net_pnl() const;
    [[nodiscard]] Money net_liquidation_value() const;
    [[nodiscard]] Money gross_exposure() const;
    [[nodiscard]] Money estimated_fee(Money notional, LiquidityRole role) const;
    [[nodiscard]] long double maximum_drawdown() const noexcept { return max_drawdown_; }
    [[nodiscard]] std::uint64_t total_trades() const noexcept { return total_trades_; }
    [[nodiscard]] Quantity trading_volume() const noexcept { return trading_volume_; }

private:
    struct Lot { Quantity signed_quantity{}; Price price{}; };
    struct Position { std::deque<Lot> lots; Money realized{}; };
    ParticipantId id_;
    Money initial_cash_;
    Money cash_;
    FeeSchedule fees_;
    Money fees_paid_{};
    std::unordered_map<InstrumentId, Position> positions_;
    std::unordered_map<InstrumentId, Price> marks_;
    Money equity_peak_;
    long double max_drawdown_{};
    std::uint64_t total_trades_{};
    Quantity trading_volume_{};

    static Money fee_for(Money notional, std::int64_t ppm);
    void update_drawdown();
};

} // namespace hft

