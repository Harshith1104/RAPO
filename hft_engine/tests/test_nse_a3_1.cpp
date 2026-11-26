#include "execution/historical_execution.hpp"
#include "research/microstructure_signals.hpp"
#include <cmath>
#include <functional>
#include <iostream>

using namespace hft;
namespace ex=hft::execution;

static int failures=0;
#define CHECK(x) do{if(!(x))throw std::runtime_error(std::string("CHECK failed: ")+#x);}while(0)
#define CHECK_EQ(a,b) CHECK((a)==(b))

static nse::HistoricalEvent evt(std::int64_t time,nse::HistoricalEventType type,
                                Price price=0,Quantity quantity=0,std::uint64_t record=1) {
    nse::HistoricalEvent e; e.schema_version="a3-synthetic-v1";
    e.source={"synthetic_a3_fixture",record,
              type==nse::HistoricalEventType::Execution?nse::RecordKind::Trade:nse::RecordKind::Order,1};
    e.trading_date=20240410; e.type=type; e.phase=nse::MarketPhase::Regular;
    e.instrument={"TEST","EQ"}; e.raw_jiffies=static_cast<std::uint64_t>(time);
    e.unix_time_micros=time; e.price_paise=price; e.quantity=quantity;
    e.trade_id=record; e.has_trade_id=true; return e;
}

static historical::HistoricalSnapshot snap(std::int64_t time,Price bid=99,Price ask=101,
                                            Quantity bid_depth=10,Quantity ask_depth=10) {
    historical::HistoricalSnapshot s; s.instrument={"TEST","EQ"}; s.trading_date=20240410;
    s.phase=nse::MarketPhase::Regular; s.unix_time_micros=time; s.raw_jiffies=time;
    if(bid>0) {s.best_bid=bid;s.bids.push_back({bid,bid_depth,1});s.total_visible_bid=bid_depth;}
    if(ask>0) {s.best_ask=ask;s.asks.push_back({ask,ask_depth,1});s.total_visible_ask=ask_depth;}
    return s;
}

static ex::HistoricalExecutionConfig base(ex::ExecutionModelKind model=ex::ExecutionModelKind::Conservative) {
    auto c=ex::HistoricalExecutionConfig::conservative(); c.model=model;
    c.participant_id=7;c.instrument_id=3;c.initial_cash_paise=1'000'000;
    c.maximum_absolute_position=100;c.maximum_order_quantity=100;
    c.submission_latency_micros=0;c.cancellation_latency_micros=10;
    c.replacement_latency_micros=10;c.queue_ahead_fraction=0;return c;
}

static void seed(ex::HistoricalExecutionSimulator& sim,std::int64_t time=0) {
    sim.observe(evt(time,nse::HistoricalEventType::OrderModify,0,0,1000+time),snap(time));
}

static void test_quality_gate_blocks_invalid_intervals() {
    ex::HistoricalQualityGate gate({true,true,true,true,1});
    auto e=evt(1,nse::HistoricalEventType::OrderAdd); auto s=snap(1);
    CHECK(!gate.evaluate(e,s).tradable);
    gate.qualify_session(20240410,true); CHECK(gate.evaluate(e,s).tradable);
    s.best_ask=99; CHECK(!gate.evaluate(e,s).tradable);
    s=snap(1);s.best_ask=99;s.best_bid=99;CHECK(!gate.evaluate(e,s).tradable);
    s=snap(1);s.reference_integrity=false;CHECK(!gate.evaluate(e,s).tradable);
    s=snap(1);e.uncertain_sequence=true;CHECK(!gate.evaluate(e,s).tradable);
    e.uncertain_sequence=false;s=snap(1,99,0);CHECK(!gate.evaluate(e,s).tradable);
}

static void test_submission_latency_and_no_touch_fill() {
    auto c=base();c.submission_latency_micros=100;c.queue_ahead_fraction=1;
    ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,5,0}).accepted);
    sim.observe(evt(50,nse::HistoricalEventType::OrderModify,99,1,2),snap(50));
    CHECK_EQ(sim.order(1)->state,ex::HypotheticalOrderState::PendingActivation);
    sim.observe(evt(100,nse::HistoricalEventType::Execution,99,50,3),snap(100));
    CHECK(sim.fills().empty());
    sim.observe(evt(101,nse::HistoricalEventType::OrderModify,99,1,4),snap(101));
    CHECK(sim.fills().empty()); // a visible touch without trade flow is never a conservative fill
    sim.observe(evt(102,nse::HistoricalEventType::Execution,99,15,5),snap(102));
    CHECK_EQ(sim.fills().size(),1U);CHECK_EQ(sim.fills()[0].execution_time_micros,102);
    CHECK_EQ(sim.metrics().average_execution_latency_micros,102);
    CHECK_EQ(sim.metrics().p95_execution_latency_micros,102);
}

static void test_conservative_queue_and_partial_fill() {
    auto c=base();c.queue_ahead_fraction=1;
    ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,10,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::Execution,99,6,1),snap(1));
    CHECK(sim.fills().empty());CHECK_EQ(sim.order(1)->queue_ahead,4);
    sim.observe(evt(2,nse::HistoricalEventType::Execution,99,8,2),snap(2));
    CHECK_EQ(sim.fills().size(),1U);CHECK_EQ(sim.fills()[0].quantity,4);
    CHECK_EQ(sim.order(1)->remaining_quantity,6);
}

static void test_cancel_race_and_completion() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,5,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::OrderModify,0,0,1),snap(1));
    CHECK(sim.cancel(1,1).accepted);
    sim.observe(evt(5,nse::HistoricalEventType::Execution,99,2,2),snap(5));
    CHECK_EQ(sim.fills().size(),1U);CHECK_EQ(sim.fills()[0].quantity,2);
    sim.observe(evt(11,nse::HistoricalEventType::OrderModify,0,0,3),snap(11));
    CHECK_EQ(sim.order(1)->state,ex::HypotheticalOrderState::Canceled);
}

static void test_replace_latency_and_atomic_rejection() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,98,5,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::OrderModify,0,0,1),snap(1));
    const auto before=*sim.order(1); CHECK(!sim.replace(1,-1,5,1).accepted);
    CHECK_EQ(sim.order(1)->price_paise,before.price_paise);
    CHECK(sim.replace(1,99,4,1).accepted);
    sim.observe(evt(5,nse::HistoricalEventType::Execution,99,5,2),snap(5));
    CHECK(sim.fills().empty());
    sim.observe(evt(11,nse::HistoricalEventType::OrderModify,0,0,3),snap(11));
    CHECK_EQ(sim.order(1)->price_paise,99);CHECK_EQ(sim.order(1)->remaining_quantity,4);
}

static void test_fee_cash_and_rounding() {
    auto c=base();c.initial_cash_paise=1050;c.fees={100'000,100'000};
    ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(!sim.submit({1,Side::Buy,OrderType::Limit,100,10,0}).accepted);
    auto d=base();d.initial_cash_paise=2000;d.fees={10'000,10'000};
    ex::HistoricalExecutionSimulator paid(d);seed(paid);
    CHECK(paid.submit({2,Side::Buy,OrderType::Limit,99,10,0}).accepted);
    paid.observe(evt(1,nse::HistoricalEventType::Execution,99,3,1),snap(1));
    CHECK_EQ(paid.account().fees_paid(),2); // truncation is applied per partial fill
    CHECK(paid.account().cash()>=0);
    auto rebate_config=base();rebate_config.initial_cash_paise=989;
    rebate_config.fees={-100'000,-100'000};
    ex::HistoricalExecutionSimulator rebate(rebate_config);seed(rebate);
    // Buying power never depends on receiving a future rebate.
    CHECK(!rebate.submit({3,Side::Buy,OrderType::Limit,99,10,0}).accepted);
    rebate_config.initial_cash_paise=1000;
    ex::HistoricalExecutionSimulator funded(rebate_config);seed(funded);
    CHECK(funded.submit({4,Side::Buy,OrderType::Limit,99,10,0}).accepted);
    funded.observe(evt(1,nse::HistoricalEventType::Execution,99,10,9),snap(1));
    CHECK_EQ(funded.account().fees_paid(),-99);
    CHECK_EQ(funded.account().cash(),109);
}

static void test_long_short_exposure_limits() {
    auto c=base();c.maximum_absolute_position=10;ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,98,6,0}).accepted);
    CHECK(!sim.submit({2,Side::Buy,OrderType::Limit,97,5,0}).accepted);
    CHECK(sim.submit({3,Side::Sell,OrderType::Limit,102,10,0}).accepted);
    CHECK(!sim.submit({4,Side::Sell,OrderType::Limit,103,1,0}).accepted);
}

static void test_session_boundary_expires_orders() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,98,1,0}).accepted);
    auto e=evt(1,nse::HistoricalEventType::OrderAdd);e.trading_date=20240411;
    auto s=snap(1);s.trading_date=20240411;sim.observe(e,s);
    CHECK_EQ(sim.order(1)->state,ex::HypotheticalOrderState::Expired);
}

static ex::ExecutionMetrics deterministic_run() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,3,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::Execution,99,2,1),snap(1));
    sim.observe(evt(2,nse::HistoricalEventType::Execution,99,2,2),snap(2));return sim.metrics();
}
static void test_determinism() {
    const auto a=deterministic_run(),b=deterministic_run();
    CHECK_EQ(a.filled_quantity,b.filled_quantity);CHECK_EQ(a.net_pnl_paise,b.net_pnl_paise);
    CHECK_EQ(a.queue_uncertain_fills,b.queue_uncertain_fills);
}

static void test_pnl_accounting_and_conservation() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,1,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::Execution,99,1,1),snap(1));
    CHECK(sim.submit({2,Side::Sell,OrderType::Limit,110,1,1}).accepted);
    sim.observe(evt(2,nse::HistoricalEventType::Execution,110,1,2),snap(2,109,111));
    CHECK_EQ(sim.account().position(3),0);CHECK_EQ(sim.account().gross_pnl(),11);
    CHECK_EQ(sim.account().cash(),c.initial_cash_paise+11);
    const auto m=sim.metrics();CHECK(m.filled_quantity<=m.submitted_quantity);
}

static void test_no_duplicate_execution() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,10,0}).accepted);
    const auto trade=evt(1,nse::HistoricalEventType::Execution,99,3,44);
    sim.observe(trade,snap(1));sim.observe(trade,snap(1));
    CHECK_EQ(sim.fills().size(),1U);CHECK_EQ(sim.metrics().filled_quantity,3);
}

static void test_historical_snapshot_not_mutated() {
    auto c=base();ex::HistoricalExecutionSimulator sim(c);auto s=snap(0);seed(sim);
    const Quantity bid=s.total_visible_bid,ask=s.total_visible_ask;
    const std::size_t levels=s.bids.size()+s.asks.size();
    CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,2,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::Execution,99,2,1),s);
    CHECK_EQ(s.total_visible_bid,bid);CHECK_EQ(s.total_visible_ask,ask);
    CHECK_EQ(s.bids.size()+s.asks.size(),levels);
}

static void test_signal_prefix_invariance_and_features() {
    research::MicrostructureSignalEngine a(3),b(3);
    const auto e0=evt(0,nse::HistoricalEventType::OrderModify);
    const auto e1=evt(1,nse::HistoricalEventType::Execution,101,2,1);
    const auto a0=a.observe(e0,snap(0)),b0=b.observe(e0,snap(0));
    const auto a1=a.observe(e1,snap(1,100,102,20,10));
    const auto b1=b.observe(e1,snap(1,100,102,20,10));
    (void)a.observe(evt(2,nse::HistoricalEventType::OrderModify),snap(2,110,112));
    CHECK_EQ(a0.decision_time_micros,b0.decision_time_micros);
    CHECK_EQ(*a1.imbalance,*b1.imbalance);CHECK_EQ(*a1.momentum_paise,*b1.momentum_paise);
    CHECK(a1.trade_flow_imbalance.has_value()); // future observation cannot revise this prefix
}

static void test_model_sensitivity_ordering() {
    auto run=[](ex::ExecutionModelKind kind,long double queue){
        auto c=base(kind);c.queue_ahead_fraction=queue;ex::HistoricalExecutionSimulator sim(c);seed(sim);
        CHECK(sim.submit({1,Side::Buy,OrderType::Limit,99,5,0}).accepted);
        sim.observe(evt(1,nse::HistoricalEventType::Execution,99,8,1),snap(1));return sim.metrics().filled_quantity;
    };
    const auto conservative=run(ex::ExecutionModelKind::Conservative,1);
    const auto reference=run(ex::ExecutionModelKind::Reference,0.5L);
    const auto optimistic=run(ex::ExecutionModelKind::OptimisticUpperBound,0);
    CHECK(conservative<=reference);CHECK(reference<=optimistic);
}

static void test_market_partial_fill_and_slippage() {
    auto c=base();c.taker_slippage_paise=2;ex::HistoricalExecutionSimulator sim(c);seed(sim);
    CHECK(sim.submit({1,Side::Buy,OrderType::Market,0,15,0}).accepted);
    sim.observe(evt(1,nse::HistoricalEventType::OrderModify,0,0,1),snap(1,99,101,10,4));
    CHECK_EQ(sim.fills().size(),1U);CHECK_EQ(sim.fills()[0].quantity,10);
    // Activation uses the last decision-visible ask depth (10), then expires the residual.
    CHECK_EQ(sim.fills()[0].price_paise,103);
    CHECK_EQ(sim.order(1)->state,ex::HypotheticalOrderState::Expired);
}

int main() {
    const std::vector<std::pair<const char*,std::function<void()>>> tests={
      {"quality gate",test_quality_gate_blocks_invalid_intervals},
      {"latency and no touch fill",test_submission_latency_and_no_touch_fill},
      {"conservative queue partial",test_conservative_queue_and_partial_fill},
      {"cancel race",test_cancel_race_and_completion},
      {"replace latency atomicity",test_replace_latency_and_atomic_rejection},
      {"fee cash rounding",test_fee_cash_and_rounding},
      {"long short exposure",test_long_short_exposure_limits},
      {"session boundary",test_session_boundary_expires_orders},
      {"determinism",test_determinism},
      {"pnl and conservation",test_pnl_accounting_and_conservation},
      {"duplicate execution",test_no_duplicate_execution},
      {"historical immutability",test_historical_snapshot_not_mutated},
      {"signal no lookahead",test_signal_prefix_invariance_and_features},
      {"execution sensitivity",test_model_sensitivity_ordering},
      {"market partial slippage",test_market_partial_fill_and_slippage}};
    for(const auto& [name,test]:tests) try {test();std::cout<<"PASS: "<<name<<'\n';}
    catch(const std::exception& error){++failures;std::cerr<<"FAIL: "<<name<<" -- "<<error.what()<<'\n';}
    std::cout<<"NSE A3.1 tests: "<<tests.size()<<", failures: "<<failures<<'\n';return failures?1:0;
}
