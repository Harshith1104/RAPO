#include "accounting/account.hpp"
#include <algorithm>
#include <cmath>
#include <limits>

namespace hft {

Account::Account(ParticipantId id, Money cash, FeeSchedule fees)
    : id_(id), initial_cash_(cash), cash_(cash), fees_(fees), equity_peak_(cash) {
    if (id == 0 || cash < 0) throw std::invalid_argument("invalid account");
}

Money Account::fee_for(Money notional, std::int64_t ppm) {
    const auto value = static_cast<__int128>(notional) * ppm / 1'000'000;
    if (value > std::numeric_limits<Money>::max() || value < std::numeric_limits<Money>::min())
        throw std::overflow_error("fee overflow");
    return static_cast<Money>(value);
}

void Account::apply_fill(InstrumentId instrument, Side side, Price price, Quantity qty,
                         LiquidityRole role) {
    if (price <= 0 || qty <= 0) throw std::invalid_argument("invalid fill");
    const Money notional = checked_notional(price, qty);
    const Money fee = fee_for(notional, role == LiquidityRole::Maker ? fees_.maker_ppm
                                                                     : fees_.taker_ppm);
    fees_paid_ = checked_add(fees_paid_, fee);
    cash_ = checked_add(cash_, side == Side::Buy ? -notional : notional);
    cash_ = checked_add(cash_, -fee);
    auto& position = positions_[instrument];
    Quantity remaining = qty;
    const Quantity sign = side == Side::Buy ? 1 : -1;
    while (remaining > 0 && !position.lots.empty() &&
           ((position.lots.front().signed_quantity > 0) != (sign > 0))) {
        auto& lot = position.lots.front();
        const Quantity available = std::abs(lot.signed_quantity);
        const Quantity closed = std::min(remaining, available);
        const Money pnl = lot.signed_quantity > 0
            ? checked_notional(price - lot.price >= 0 ? price-lot.price : lot.price-price, closed)
            : checked_notional(lot.price - price >= 0 ? lot.price-price : price-lot.price, closed);
        const bool positive = lot.signed_quantity > 0 ? price >= lot.price : lot.price >= price;
        position.realized = checked_add(position.realized, positive ? pnl : -pnl);
        lot.signed_quantity += sign * closed;
        remaining -= closed;
        if (lot.signed_quantity == 0) position.lots.pop_front();
    }
    if (remaining > 0) position.lots.push_back({sign * remaining, price});
    ++total_trades_; trading_volume_ = checked_add(trading_volume_, qty);
    marks_[instrument] = price; update_drawdown();
}

void Account::mark(InstrumentId instrument, Price price) {
    if (price <= 0) throw std::invalid_argument("invalid mark");
    marks_[instrument] = price; update_drawdown();
}

Quantity Account::position(InstrumentId instrument) const {
    const auto it = positions_.find(instrument); if (it == positions_.end()) return 0;
    Quantity total = 0; for (const auto& lot : it->second.lots) total += lot.signed_quantity;
    return total;
}

PositionView Account::position_view(InstrumentId instrument) const {
    PositionView view; const auto it = positions_.find(instrument);
    if (it == positions_.end()) return view;
    long double cost = 0; Quantity absolute = 0;
    const Price mark_price = marks_.contains(instrument) ? marks_.at(instrument) : 0;
    for (const auto& lot : it->second.lots) {
        const Quantity q = std::abs(lot.signed_quantity); absolute += q;
        cost += static_cast<long double>(lot.price) * q;
        const auto diff = lot.signed_quantity > 0 ? mark_price-lot.price : lot.price-mark_price;
        view.unrealized_pnl = checked_add(view.unrealized_pnl, checked_signed_product(diff,q));
        view.quantity += lot.signed_quantity;
    }
    view.average_acquisition_price = absolute ? cost / absolute : 0;
    view.realized_pnl = it->second.realized; return view;
}

Money Account::realized_pnl() const {
    Money total=0; for (const auto& [id,p] : positions_) total=checked_add(total,p.realized); return total;
}
Money Account::unrealized_pnl() const {
    Money total=0; for (const auto& [id,p] : positions_) total=checked_add(total,position_view(id).unrealized_pnl); return total;
}
Money Account::gross_pnl() const { return checked_add(realized_pnl(), unrealized_pnl()); }
Money Account::net_pnl() const { return checked_add(gross_pnl(), -fees_paid_); }
Money Account::net_liquidation_value() const {
    Money value=cash_;
    for (const auto& [id,p] : positions_) {
        const Price mark_price = marks_.contains(id) ? marks_.at(id) : 0;
        value=checked_add(value, checked_signed_product(position(id),mark_price));
    }
    return value;
}
Money Account::gross_exposure() const {
    Money value=0;
    for (const auto& [id,p] : positions_) {
        const Price mark_price = marks_.contains(id) ? marks_.at(id) : 0;
        value=checked_add(value, checked_notional(mark_price,std::abs(position(id))));
    }
    return value;
}
Money Account::estimated_fee(Money notional, LiquidityRole role) const {
    if (notional < 0) throw std::invalid_argument("negative fee notional");
    return fee_for(notional, role == LiquidityRole::Maker ? fees_.maker_ppm
                                                           : fees_.taker_ppm);
}
void Account::update_drawdown() {
    const Money equity=net_liquidation_value(); equity_peak_=std::max(equity_peak_,equity);
    if (equity_peak_>0) max_drawdown_=std::min(max_drawdown_,
        static_cast<long double>(equity-equity_peak_)/equity_peak_);
}

} // namespace hft

