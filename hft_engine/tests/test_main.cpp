#include "strategies/market_maker.hpp"
#include <filesystem>
#include <fstream>
#include <functional>
#include <iostream>
#include <random>
#include <sstream>
#include <stdexcept>
#include <type_traits>
#include <utility>
#include <vector>

using namespace hft;

static_assert(std::is_same_v<decltype(std::declval<SimulatedExchange&>().account(1)),
                             const Account&>);

static int failures=0;
#define CHECK(x) do { if(!(x)) throw std::runtime_error(std::string("CHECK failed: ")+ #x); } while(0)
#define CHECK_EQ(a,b) CHECK((a)==(b))

static OrderRequest limit(OrderId id,ParticipantId p,Side s,Price px,Quantity q,
                          InstrumentId instrument=1,Timestamp ts=1) {
    return {id,instrument,p,s,OrderType::Limit,px,q,ts};
}
static OrderRequest market(OrderId id,ParticipantId p,Side s,Quantity q,
                           InstrumentId instrument=1,Timestamp ts=1) {
    return {id,instrument,p,s,OrderType::Market,0,q,ts};
}
static RiskLimits generous() { return {100'000,100'000,9'000'000'000,100'000,false}; }

static SimulatedExchange exchange_two() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000'000'000,generous()); ex.add_participant(2,1'000'000'000,generous());
    return ex;
}

struct VectorAdapter final : IMarketEventAdapter {
    std::vector<MarketEvent> events; std::size_t cursor{};
    std::optional<MarketEvent> next() override {
        if(cursor==events.size()) return std::nullopt; return events[cursor++];
    }
};

static void test_bid_price_priority() {
    OrderBook b(1); b.submit(limit(1,1,Side::Buy,99,5),1); b.submit(limit(2,2,Side::Buy,101,5),2);
    auto r=b.submit(market(3,3,Side::Sell,1),3); CHECK_EQ(r.trades[0].maker_order_id,2U); CHECK_EQ(r.trades[0].price,101);
}
static void test_ask_price_priority() {
    OrderBook b(1); b.submit(limit(1,1,Side::Sell,105,5),1); b.submit(limit(2,2,Side::Sell,103,5),2);
    auto r=b.submit(market(3,3,Side::Buy,1),3); CHECK_EQ(r.trades[0].maker_order_id,2U); CHECK_EQ(r.trades[0].price,103);
}
static void test_fifo_and_same_price() {
    OrderBook b(1); b.submit(limit(1,1,Side::Sell,100,2),1); b.submit(limit(2,2,Side::Sell,100,2),2);
    auto snap=b.snapshot(1,2,2); CHECK_EQ(snap.asks[0].order_count,2U); CHECK_EQ(snap.asks[0].quantity,4);
    auto r=b.submit(market(3,3,Side::Buy,3),3); CHECK_EQ(r.trades.size(),2U);
    CHECK_EQ(r.trades[0].maker_order_id,1U); CHECK_EQ(r.trades[1].maker_order_id,2U);
}
static void test_full_and_partial_execution() {
    OrderBook b(1); b.submit(limit(1,1,Side::Sell,100,10),1);
    auto partial=b.submit(market(2,2,Side::Buy,4),2); CHECK_EQ(partial.status,OrderStatus::Filled);
    CHECK_EQ(b.find_order(1)->remaining_quantity,6);
    auto full=b.submit(market(3,2,Side::Buy,6),3); CHECK_EQ(full.status,OrderStatus::Filled);
    CHECK_EQ(b.find_order(1)->status,OrderStatus::Filled); CHECK(!b.best_ask());
}
static void test_market_insufficient_liquidity() {
    OrderBook b(1); b.submit(limit(1,1,Side::Sell,100,3),1);
    auto r=b.submit(market(2,2,Side::Buy,10),2); CHECK_EQ(r.trades[0].quantity,3);
    CHECK_EQ(r.order->remaining_quantity,7); CHECK_EQ(r.status,OrderStatus::Canceled); CHECK(!b.best_ask());
}
static void test_cancellation_and_stale() {
    OrderBook b(1); b.submit(limit(1,1,Side::Buy,99,3),1);
    CHECK(b.cancel(1,1,2,2).accepted); CHECK(!b.cancel(1,1,3,3).accepted); CHECK(!b.best_bid());
}
static void test_replacement_priority() {
    OrderBook b(1); b.submit(limit(1,1,Side::Buy,100,5),1); b.submit(limit(2,2,Side::Buy,100,5),2);
    CHECK(b.replace(1,1,100,3,3,3).accepted); // reduction retains priority
    auto first=b.submit(market(3,3,Side::Sell,1),4); CHECK_EQ(first.trades[0].maker_order_id,1U);
    CHECK(b.replace(1,1,100,8,5,5).accepted); // increase loses priority
    auto second=b.submit(market(4,3,Side::Sell,1),6); CHECK_EQ(second.trades[0].maker_order_id,2U);
}
static void test_duplicate_and_invalid_orders() {
    OrderBook b(1); CHECK(b.submit(limit(1,1,Side::Buy,100,1),1).accepted);
    CHECK(!b.submit(limit(1,2,Side::Buy,99,1),2).accepted);
    CHECK(!b.submit(limit(2,1,Side::Buy,0,1),3).accepted);
    CHECK(!b.submit(limit(3,1,Side::Buy,100,-1),4).accepted);
}
static void test_trade_at_passive_price() {
    OrderBook b(1); b.submit(limit(1,1,Side::Sell,100,1),1);
    auto r=b.submit(limit(2,2,Side::Buy,110,1),2); CHECK_EQ(r.trades[0].price,100);
}
static void test_self_trade_prevention() {
    OrderBook b(1); b.submit(limit(1,1,Side::Sell,100,1),1);
    auto r=b.submit(market(2,1,Side::Buy,1),2); CHECK(r.trades.empty());
    CHECK(!r.accepted); CHECK_EQ(r.status,OrderStatus::Rejected); CHECK(b.best_ask());
}
static void test_cash_inventory_and_equity_conservation() {
    auto ex=exchange_two(); const auto initial=ex.account(1).cash()+ex.account(2).cash();
    ex.submit(limit(1,1,Side::Sell,100,10,1,1)); ex.submit(market(2,2,Side::Buy,10,1,2));
    CHECK_EQ(ex.position(1,1)+ex.position(2,1),0);
    CHECK_EQ(ex.account(1).cash()+ex.account(2).cash(),initial);
    CHECK_EQ(ex.account(1).net_liquidation_value()+ex.account(2).net_liquidation_value(),initial);
}
static void test_fees_realized_and_unrealized_pnl() {
    Account a(1,100'000,{0,1'000}); // 0.1% taker
    a.apply_fill(1,Side::Buy,100,10,LiquidityRole::Taker);
    CHECK_EQ(a.fees_paid(),1); a.mark(1,110); CHECK_EQ(a.unrealized_pnl(),100);
    CHECK_EQ(a.net_liquidation_value(),100'099);
    a.apply_fill(1,Side::Sell,110,10,LiquidityRole::Maker);
    CHECK_EQ(a.realized_pnl(),100); CHECK_EQ(a.unrealized_pnl(),0); CHECK_EQ(a.net_pnl(),99);
}
static void test_risk_limits_and_emergency_stop() {
    Account a(1,1'000); RiskManager r({5,3,1'000,5,true});
    CHECK(!r.check(limit(1,1,Side::Buy,100,4),a).allowed);
    CHECK(!r.check(limit(2,1,Side::Buy,400,3),a).allowed);
    r.emergency_stop("test"); CHECK(!r.check(limit(3,1,Side::Buy,100,1),a).allowed);
}
static void test_exchange_administrative_stop() {
    auto ex=exchange_two(); ex.emergency_stop(1,"operator test");
    auto stopped=ex.submit(limit(1,1,Side::Buy,100,1,1,1));
    CHECK(!stopped.accepted); CHECK(stopped.reason.find("operator test")!=std::string::npos);
    ex.reset_emergency_stop(1);
    CHECK(ex.submit(limit(2,1,Side::Buy,100,1,1,2)).accepted);
}
static void test_deterministic_replay() {
    VectorAdapter a;
    a.events={MarketEvent{EventType::Submit,limit(1,1,Side::Sell,100,5,1,1)},
              MarketEvent{EventType::Submit,market(2,2,Side::Buy,2,1,2)}};
    VectorAdapter b=a; auto x=exchange_two(); auto y=exchange_two(); x.replay(a); y.replay(b);
    CHECK_EQ(x.trades().size(),y.trades().size()); CHECK_EQ(x.trades()[0].price,y.trades()[0].price);
    CHECK_EQ(x.snapshot(1).asks[0].quantity,y.snapshot(1).asks[0].quantity);
}
static void test_multi_instrument_isolation() {
    auto ex=exchange_two(); ex.add_instrument({2,"TWO",5,10});
    ex.submit(limit(1,1,Side::Buy,100,1,1,1)); ex.submit(limit(2,1,Side::Buy,200,10,2,2));
    CHECK_EQ(*ex.snapshot(1).best_bid,100); CHECK_EQ(*ex.snapshot(2).best_bid,200);
    CHECK(!ex.submit(limit(3,1,Side::Buy,202,10,2,3)).accepted);
}
static void test_strategy_inventory_and_stop() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000'000,generous()); ex.add_participant(2,1'000'000,generous());
    ex.add_participant(10,1'000'000,{20,10,1'000'000,5,false});
    ex.submit(limit(1,1,Side::Buy,90,20,1,1)); ex.submit(limit(2,2,Side::Sell,110,20,1,2));
    MarketMaker mm(ex,{10,1,5,5,5,1,MarketMakerVariant::InventoryAware,100});
    mm.on_market_data(3); ex.submit(market(3,1,Side::Buy,5,1,4));
    CHECK_EQ(mm.inventory(),-5); mm.on_market_data(5); CHECK(mm.stopped());
}
static void test_order_owner_and_stale_time() {
    auto ex=exchange_two(); ex.submit(limit(1,1,Side::Buy,100,1,1,10));
    CHECK(!ex.cancel(1,2,11).accepted); CHECK(!ex.cancel(1,1,9).accepted);
}
static void test_event_log_persistence() {
    auto ex=exchange_two(); ex.submit(limit(1,1,Side::Buy,100,1,1,1));
    const auto path=std::filesystem::temp_directory_path()/"hft_event_test.csv";
    ex.write_event_log_csv(path); CHECK(std::filesystem::file_size(path)>50);
    std::ifstream in(path); std::stringstream contents; contents<<in.rdbuf();
    CHECK(contents.str().find("schema_version")!=std::string::npos);
    CHECK(contents.str().find("new_price")!=std::string::npos);
    CHECK(contents.str().find("executions")!=std::string::npos);
    CHECK(contents.str().find(std::string(EVENT_JOURNAL_SCHEMA))!=std::string::npos);
    std::filesystem::remove(path);
}
static void test_versioned_journal_reconstructs_and_replays() {
    auto original=exchange_two();
    CHECK(original.submit(limit(1,2,Side::Sell,100,5,1,1)).accepted);
    CHECK(original.replace(1,2,101,4,2).accepted);
    auto fill=original.submit(market(2,1,Side::Buy,2,1,3)); CHECK(fill.accepted);
    CHECK(original.cancel(1,2,4).accepted);
    CHECK(!original.cancel(999,1,5).accepted);

    VectorAdapter reconstructed;
    for(const auto& record:original.event_log()) {
        CHECK_EQ(record.schema_version,std::string(EVENT_JOURNAL_SCHEMA));
        reconstructed.events.push_back(reconstruct_event(record));
    }
    auto replayed=exchange_two(); replayed.replay(reconstructed);
    CHECK_EQ(replayed.event_log().size(),original.event_log().size());
    CHECK_EQ(replayed.trades().size(),original.trades().size());
    for(std::size_t i=0;i<original.event_log().size();++i) {
        const auto& a=original.event_log()[i]; const auto& b=replayed.event_log()[i];
        CHECK_EQ(a.sequence,b.sequence); CHECK_EQ(a.accepted,b.accepted);
        CHECK_EQ(a.status,b.status); CHECK_EQ(a.reason,b.reason);
        CHECK_EQ(a.executions.size(),b.executions.size());
        CHECK_EQ(a.input.type,b.input.type); CHECK_EQ(a.input.order_id,b.input.order_id);
        CHECK_EQ(a.input.participant_id,b.input.participant_id);
        CHECK_EQ(a.input.new_price,b.input.new_price);
        CHECK_EQ(a.input.new_quantity,b.input.new_quantity);
        CHECK_EQ(a.input.timestamp,b.input.timestamp);
        if(!a.executions.empty()) {
            CHECK_EQ(a.executions[0].trade_id,b.executions[0].trade_id);
            CHECK_EQ(a.executions[0].maker_order_id,b.executions[0].maker_order_id);
            CHECK_EQ(a.executions[0].taker_order_id,b.executions[0].taker_order_id);
            CHECK_EQ(a.executions[0].price,b.executions[0].price);
            CHECK_EQ(a.executions[0].quantity,b.executions[0].quantity);
        }
    }
    CHECK_EQ(original.account(1).cash(),replayed.account(1).cash());
    CHECK_EQ(original.account(2).cash(),replayed.account(2).cash());
    CHECK_EQ(original.position(1,1),replayed.position(1,1));
    CHECK_EQ(original.snapshot(1).bids.size(),replayed.snapshot(1).bids.size());
    CHECK_EQ(original.snapshot(1).asks.size(),replayed.snapshot(1).asks.size());
}
static void test_overflow_guards() {
    bool threw=false; try { checked_notional(std::numeric_limits<Price>::max(),2); } catch(const std::overflow_error&) { threw=true; }
    CHECK(threw);
}
static void test_open_order_risk_reservations() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000,{10,10,10'000,10,true});
    CHECK(ex.submit(limit(1,1,Side::Buy,100,8,1,1)).accepted);
    auto rejected=ex.submit(limit(2,1,Side::Buy,100,3,1,2));
    CHECK(!rejected.accepted); CHECK(rejected.reason.find("open orders")!=std::string::npos ||
                                     rejected.reason.find("cash")!=std::string::npos);
}
static void test_mid_and_executable_valuation() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,100'000,generous()); ex.add_participant(2,100'000,generous());
    ex.add_participant(3,100'000,generous());
    ex.submit(limit(1,2,Side::Sell,100,10,1,1)); ex.submit(market(2,1,Side::Buy,10,1,2));
    ex.submit(limit(3,2,Side::Buy,99,20,1,3)); ex.submit(limit(4,3,Side::Sell,101,20,1,4));
    ex.mark_to_mid(1); CHECK_EQ(ex.account(1).net_liquidation_value(),100'000);
    CHECK_EQ(ex.executable_liquidation_value(1),99'990);
}
static void test_unauthorized_replace_preserves_owner_reservation() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000,{100,100,100'000,100,true});
    ex.add_participant(2,1'000,generous());
    CHECK(ex.submit(limit(1,1,Side::Buy,100,10,1,1)).accepted);
    CHECK(!ex.replace(1,2,101,10,2).accepted);
    auto second=ex.submit(limit(2,1,Side::Buy,100,10,1,3));
    CHECK(!second.accepted); // first order still reserves all buying power
    CHECK_EQ(*ex.snapshot(1).best_bid,100);
}
static void test_replace_validation_is_atomic() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000,{100,100,100'000,100,true});
    ex.add_participant(2,1'000,generous());
    CHECK(ex.submit(limit(1,1,Side::Buy,100,8,1,10)).accepted);
    CHECK(!ex.replace(1,1,0,8,11).accepted);       // invalid
    CHECK(!ex.replace(1,2,101,8,12).accepted);     // unauthorized
    CHECK(!ex.replace(1,1,101,8,9).accepted);      // stale
    CHECK_EQ(*ex.snapshot(1).best_bid,100);
    CHECK_EQ(ex.snapshot(1).bids[0].quantity,8);
    CHECK(!ex.submit(limit(2,1,Side::Buy,100,3,1,13)).accepted);
    CHECK(ex.replace(1,1,100,7,14).accepted);      // valid reduction
    CHECK(ex.submit(limit(3,1,Side::Buy,100,3,1,15)).accepted);
    CHECK(ex.cancel(1,1,16).accepted);
    CHECK(!ex.replace(1,1,100,1,17).accepted);     // inactive
}
static void test_opposite_orders_do_not_net_worst_case_inventory() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000'000,{10,10,1'000'000,10,false});
    CHECK(ex.submit(limit(1,1,Side::Buy,90,10,1,1)).accepted);
    CHECK(ex.submit(limit(2,1,Side::Sell,110,10,1,2)).accepted);
    auto hidden_long=ex.submit(limit(3,1,Side::Buy,89,10,1,3));
    CHECK(!hidden_long.accepted); // buys can fill while sells do not
}
static void test_cash_reservation_includes_maker_fee() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000,{100,100,100'000,100,true},{10'000,20'000});
    auto order=ex.submit(limit(1,1,Side::Buy,100,10,1,1));
    CHECK(!order.accepted); // 1,000 notional + 10 maker fee exceeds cash
    CHECK_EQ(ex.account(1).cash(),1'000);
}
static void test_fee_reservation_partial_liquidity_and_multiple_orders() {
    const RiskLimits limits{100,100,1'000'000,100,true};
    SimulatedExchange exact; exact.add_instrument({1,"ONE",1,1});
    exact.add_participant(1,505,limits,{0,10'000});
    exact.add_participant(2,1'000'000,generous());
    CHECK(exact.submit(limit(1,2,Side::Sell,100,5,1,1)).accepted);
    auto partial=exact.submit(market(2,1,Side::Buy,10,1,2));
    CHECK(partial.accepted); CHECK_EQ(partial.status,OrderStatus::Canceled);
    CHECK_EQ(partial.trades[0].quantity,5); CHECK_EQ(exact.account(1).cash(),0);

    SimulatedExchange short_cash; short_cash.add_instrument({1,"ONE",1,1});
    short_cash.add_participant(1,504,limits,{0,10'000});
    short_cash.add_participant(2,1'000'000,generous());
    CHECK(short_cash.submit(limit(1,2,Side::Sell,100,5,1,1)).accepted);
    CHECK(!short_cash.submit(market(2,1,Side::Buy,10,1,2)).accepted);
    CHECK_EQ(short_cash.account(1).cash(),504);
    CHECK_EQ(short_cash.snapshot(1).asks[0].quantity,5);

    SimulatedExchange pending; pending.add_instrument({1,"ONE",1,1});
    pending.add_participant(1,2'020,limits,{10'000,20'000});
    CHECK(pending.submit(limit(1,1,Side::Buy,100,10,1,1)).accepted);
    CHECK(pending.submit(limit(2,1,Side::Buy,100,10,1,2)).accepted);
    CHECK(!pending.submit(limit(3,1,Side::Buy,100,1,1,3)).accepted);
}
static void test_maker_rebate_is_applied_without_financing_reliance() {
    const RiskLimits limits{100,100,1'000'000,100,true};
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,1'000,limits,{-10'000,0});
    ex.add_participant(2,1'000'000,generous());
    CHECK(ex.submit(limit(1,1,Side::Buy,100,10,1,1)).accepted);
    CHECK(ex.submit(market(2,2,Side::Sell,10,1,2)).accepted);
    CHECK_EQ(ex.account(1).fees_paid(),-10);
    CHECK_EQ(ex.account(1).cash(),10);
}
static void test_taker_fee_rounding_matches_execution_records() {
    const RiskLimits limits{100,100,1'000'000,100,true};
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    ex.add_participant(1,202,limits,{0,5'000}); // each 101-unit fill rounds to zero
    ex.add_participant(2,1'000'000,generous()); ex.add_participant(3,1'000'000,generous());
    CHECK(ex.submit(limit(1,2,Side::Sell,101,1,1,1)).accepted);
    CHECK(ex.submit(limit(2,3,Side::Sell,101,1,1,2)).accepted);
    auto buy=ex.submit(market(3,1,Side::Buy,2,1,3));
    CHECK(buy.accepted); CHECK_EQ(buy.trades.size(),2U);
    CHECK_EQ(ex.account(1).fees_paid(),0); CHECK_EQ(ex.account(1).cash(),0);
}
static void test_partial_fill_cancel_and_directional_risk() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    const RiskLimits tight{10,10,1'000'000,10,false};
    ex.add_participant(1,1'000'000,tight); ex.add_participant(2,1'000'000,generous());
    CHECK(ex.submit(limit(1,1,Side::Buy,90,10,1,1)).accepted);
    CHECK(ex.submit(market(2,2,Side::Sell,4,1,2)).accepted);
    CHECK_EQ(ex.position(1,1),4);
    CHECK(!ex.submit(limit(3,1,Side::Buy,89,1,1,3)).accepted);
    CHECK(ex.cancel(1,1,4).accepted);
    CHECK(ex.submit(limit(4,1,Side::Buy,89,6,1,5)).accepted);

    SimulatedExchange sells; sells.add_instrument({1,"ONE",1,1});
    sells.add_participant(1,1'000'000,tight);
    CHECK(sells.submit(limit(1,1,Side::Sell,110,6,1,1)).accepted);
    CHECK(sells.submit(limit(2,1,Side::Sell,111,4,1,2)).accepted);
    CHECK(!sells.submit(limit(3,1,Side::Sell,112,1,1,3)).accepted);
}
static void test_randomized_quantity_invariant() {
    OrderBook b(1); std::mt19937 rng(7); std::uint64_t executed=0;
    for(std::uint64_t i=1;i<=2'000;++i) {
        const Side side=i%2?Side::Buy:Side::Sell;
        const Price px=side==Side::Buy?99+(rng()%3):101-(rng()%3);
        auto r=b.submit(limit(i,static_cast<ParticipantId>(side==Side::Buy?1:2),side,px,1,1,i),i);
        for(const auto& t:r.trades) { CHECK(t.quantity>0); executed+=static_cast<std::uint64_t>(t.quantity); }
        if(b.best_bid()&&b.best_ask()) CHECK(*b.best_bid()<*b.best_ask());
    }
    const auto rest=static_cast<std::uint64_t>(b.resting_quantity(Side::Buy)+b.resting_quantity(Side::Sell));
    CHECK_EQ(rest+2*executed,2'000U);
}
static void test_randomized_exchange_lifecycle_invariants() {
    SimulatedExchange ex; ex.add_instrument({1,"ONE",1,1});
    const RiskLimits limits{1'000,20,10'000'000,1'000,false};
    for(ParticipantId p=1;p<=4;++p) ex.add_participant(p,1'000'000,limits);
    const Money initial_cash=4'000'000;
    std::mt19937 rng(42); std::vector<std::pair<OrderId,ParticipantId>> known;
    OrderId next_id=1; Timestamp ts=1; std::size_t accepted_cancels=0,accepted_replaces=0,trades=0;
    CHECK(ex.submit(limit(next_id,1,Side::Sell,101,5,1,ts)).accepted);
    known.push_back({next_id++,1}); ++ts;
    auto partial=ex.submit(market(next_id++,4,Side::Buy,2,1,ts++));
    CHECK(partial.accepted); CHECK_EQ(ex.snapshot(1).asks[0].quantity,3);
    for(int i=0;i<800;++i) {
        const int action=i%5;
        if(action==0||action==4) {
            const ParticipantId p=1+static_cast<ParticipantId>(rng()%3);
            const Side side=(rng()%2)==0?Side::Buy:Side::Sell;
            const Price price=side==Side::Buy?98+static_cast<Price>(rng()%3)
                                                  :101+static_cast<Price>(rng()%3);
            const Quantity qty=1+static_cast<Quantity>(rng()%5);
            const OrderId id=next_id++;
            auto result=ex.submit(limit(id,p,side,price,qty,1,ts++));
            if(result.accepted) known.push_back({id,p});
            trades+=result.trades.size();
        } else if(action==1&&!known.empty()) {
            const auto [id,owner]=known[rng()%known.size()];
            auto result=ex.replace(id,owner,99+static_cast<Price>(rng()%4),
                                   1+static_cast<Quantity>(rng()%5),ts++);
            accepted_replaces+=result.accepted?1U:0U; trades+=result.trades.size();
        } else if(action==2&&!known.empty()) {
            const auto [id,owner]=known[rng()%known.size()];
            const ParticipantId requester=(i%10==2)?4:owner;
            auto result=ex.cancel(id,requester,ts++);
            accepted_cancels+=result.accepted?1U:0U;
        } else {
            const Side side=(rng()%2)==0?Side::Buy:Side::Sell;
            auto result=ex.submit(market(next_id++,4,side,1+static_cast<Quantity>(rng()%3),1,ts++));
            trades+=result.trades.size();
        }
        Money cash=0; Quantity position=0;
        for(ParticipantId p=1;p<=4;++p) {
            cash=checked_add(cash,ex.account(p).cash());
            position+=ex.position(p,1);
            CHECK(std::abs(ex.position(p,1))<=limits.max_position);
        }
        CHECK_EQ(cash,initial_cash); CHECK_EQ(position,0);
        const auto snap=ex.snapshot(1);
        if(snap.best_bid&&snap.best_ask) CHECK(*snap.best_bid<*snap.best_ask);
        for(const auto& trade:ex.trades()) {
            CHECK(trade.quantity>0); CHECK(trade.maker_participant_id!=trade.taker_participant_id);
        }
    }
    CHECK(accepted_cancels>0); CHECK(accepted_replaces>0); CHECK(trades>0);
    CHECK_EQ(ex.event_log().size(),802U);
}

int main() {
    const std::vector<std::pair<const char*,std::function<void()>>> tests={
      {"bid price priority",test_bid_price_priority},{"ask price priority",test_ask_price_priority},
      {"FIFO and same price",test_fifo_and_same_price},{"full and partial execution",test_full_and_partial_execution},
      {"market insufficient liquidity",test_market_insufficient_liquidity},{"cancel and stale",test_cancellation_and_stale},
      {"replacement priority",test_replacement_priority},{"duplicate and invalid",test_duplicate_and_invalid_orders},
      {"passive trade price",test_trade_at_passive_price},{"self trade prevention",test_self_trade_prevention},
      {"cash/inventory conservation",test_cash_inventory_and_equity_conservation},
      {"fees realized unrealized",test_fees_realized_and_unrealized_pnl},
      {"risk and stop",test_risk_limits_and_emergency_stop},{"exchange administrative stop",test_exchange_administrative_stop},
      {"deterministic replay",test_deterministic_replay},
      {"multi instrument",test_multi_instrument_isolation},{"strategy inventory",test_strategy_inventory_and_stop},
      {"owner and stale time",test_order_owner_and_stale_time},{"event log persistence",test_event_log_persistence},
      {"versioned journal replay",test_versioned_journal_reconstructs_and_replays},
      {"overflow guards",test_overflow_guards},{"open order reservations",test_open_order_risk_reservations},
      {"mid and liquidation valuation",test_mid_and_executable_valuation},
      {"unauthorized replace preserves reservation",test_unauthorized_replace_preserves_owner_reservation},
      {"replace validation atomic",test_replace_validation_is_atomic},
      {"opposite orders worst-case inventory",test_opposite_orders_do_not_net_worst_case_inventory},
      {"cash reservation includes maker fee",test_cash_reservation_includes_maker_fee},
      {"fee partial liquidity and pending orders",test_fee_reservation_partial_liquidity_and_multiple_orders},
      {"maker rebate",test_maker_rebate_is_applied_without_financing_reliance},
      {"taker fee rounding",test_taker_fee_rounding_matches_execution_records},
      {"partial fill cancellation directional risk",test_partial_fill_cancel_and_directional_risk},
      {"randomized invariant",test_randomized_quantity_invariant},
      {"randomized exchange lifecycle",test_randomized_exchange_lifecycle_invariants}};
    for(const auto& [name,test]:tests) try { test(); std::cout<<"PASS: "<<name<<'\n'; }
      catch(const std::exception& e) { ++failures; std::cerr<<"FAIL: "<<name<<" -- "<<e.what()<<'\n'; }
    std::cout<<"Tests: "<<tests.size()<<", failures: "<<failures<<'\n'; return failures?1:0;
}
