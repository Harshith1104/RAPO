#pragma once
#include "accounting/account.hpp"

namespace hft {

struct RiskLimits {
    Quantity max_position{1'000};
    Quantity max_order_quantity{100};
    Money max_gross_exposure{1'000'000'000};
    Quantity max_inventory{1'000};
    bool enforce_cash{true};
};

struct RiskDecision { bool allowed{}; std::string reason; };

class RiskManager {
public:
    explicit RiskManager(RiskLimits limits) : limits_(limits) {}
    [[nodiscard]] RiskDecision check(const OrderRequest&, const Account&) const;
    void emergency_stop(std::string reason);
    void reset_stop() { stopped_ = false; stop_reason_.clear(); }
    [[nodiscard]] bool stopped() const noexcept { return stopped_; }
    [[nodiscard]] const std::string& stop_reason() const noexcept { return stop_reason_; }
    [[nodiscard]] const RiskLimits& limits() const noexcept { return limits_; }
private:
    RiskLimits limits_;
    bool stopped_{false};
    std::string stop_reason_;
};

} // namespace hft

