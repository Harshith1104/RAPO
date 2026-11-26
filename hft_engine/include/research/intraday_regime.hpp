#pragma once

#include "research/microstructure_signals.hpp"

namespace hft::research {

struct IntradayRegimeProbabilities {
    long double low_volatility{};
    long double high_volatility{};
    long double liquid{};
    long double illiquid{};
};

struct RegimeExecutionControls {
    Price quote_half_spread_paise{};
    Quantity maximum_absolute_inventory{};
    bool permit_new_quotes{true};
};

// Interface only. Phase A3.1 deliberately supplies no trained intraday HMM.
class IIntradayRegimeProvider {
public:
    virtual ~IIntradayRegimeProvider()=default;
    virtual RegimeExecutionControls controls_at(
        const MicrostructureSignals&,const IntradayRegimeProbabilities&)=0;
};

} // namespace hft::research
