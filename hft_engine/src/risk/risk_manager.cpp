#include "risk/risk_manager.hpp"
#include <cmath>

namespace hft {

RiskDecision RiskManager::check(const OrderRequest& request, const Account& account) const {
    if (stopped_) return {false, "emergency stop: " + stop_reason_};
    if (request.quantity <= 0) return {false, "quantity must be positive"};
    if (request.quantity > limits_.max_order_quantity) return {false, "maximum order quantity"};
    const Quantity signed_qty = request.side == Side::Buy ? request.quantity : -request.quantity;
    const Quantity projected = account.position(request.instrument_id) + signed_qty;
    if (std::abs(projected) > limits_.max_position || std::abs(projected) > limits_.max_inventory)
        return {false, "position/inventory limit"};
    if (request.type == OrderType::Limit) {
        try {
            const Money notional = checked_notional(request.price, request.quantity);
            if (checked_add(account.gross_exposure(), notional) > limits_.max_gross_exposure)
                return {false, "gross exposure limit"};
            if (limits_.enforce_cash && request.side == Side::Buy && notional > account.cash())
                return {false, "insufficient cash"};
        } catch (const std::exception& e) { return {false, e.what()}; }
    }
    return {true, {}};
}

void RiskManager::emergency_stop(std::string reason) {
    stopped_ = true; stop_reason_ = std::move(reason);
}

} // namespace hft
