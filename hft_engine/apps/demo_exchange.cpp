#include "strategies/market_maker.hpp"
#include <filesystem>
#include <iostream>

using namespace hft;

static RiskLimits generous() { return {10'000,1'000,10'000'000'000,10'000,true}; }

int main() {
    SimulatedExchange exchange;
    exchange.add_instrument({1,"SYNTH",1,1});
    exchange.add_participant(1,1'000'000'000,generous());
    exchange.add_participant(2,1'000'000'000,generous());
    exchange.add_participant(10,1'000'000'000,{100,20,100'000'000,50,true},{-20,50});
    exchange.submit({1,1,1,Side::Buy,OrderType::Limit,9'990,100,1});
    exchange.submit({2,1,2,Side::Sell,OrderType::Limit,10'010,100,2});

    MarketMaker fixed(exchange,{10,1,10,5,50,0,MarketMakerVariant::FixedSpread,1'000});
    fixed.on_market_data(3);
    exchange.submit({3,1,1,Side::Buy,OrderType::Market,0,10,4}); // lift maker ask

    MarketMaker inventory_aware(exchange,{10,1,5,5,50,1,
                                           MarketMakerVariant::InventoryAware,2'000});
    inventory_aware.on_market_data(5);
    const auto snapshot=exchange.snapshot(1,5);
    const auto& account=exchange.account(10);
    std::cout << "Synthetic exchange only -- not historical execution evidence\n"
              << "Best bid/ask: " << *snapshot.best_bid << '/' << *snapshot.best_ask << '\n'
              << "Market-maker inventory: " << account.position(1) << '\n'
              << "Cash: " << account.cash() << ", net liquidation: "
              << account.net_liquidation_value() << ", fees: " << account.fees_paid() << '\n'
              << "Trades recorded: " << exchange.trades().size() << '\n';
    exchange.write_event_log_csv("demo_event_log.csv");
}

