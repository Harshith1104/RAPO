#include "historical/replay.hpp"
#include "research/microstructure_signals.hpp"
#include "strategies/historical_market_maker.hpp"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>

using namespace hft;
namespace fs=std::filesystem;

namespace {
struct Args {
    fs::path orders,trades,output; std::uint32_t date{}; std::string symbol,series;
};
Args parse(int argc,char** argv) {
    Args out;
    for(int i=1;i<argc;++i) {
        const std::string arg=argv[i];
        auto value=[&](){if(++i>=argc)throw std::invalid_argument("missing value after "+arg);return std::string(argv[i]);};
        if(arg=="--orders")out.orders=value();else if(arg=="--trades")out.trades=value();
        else if(arg=="--output")out.output=value();else if(arg=="--date")out.date=std::stoul(value());
        else if(arg=="--symbol")out.symbol=value();else if(arg=="--series")out.series=value();
        else throw std::invalid_argument("unknown argument: "+arg);
    }
    if(out.orders.empty()||out.trades.empty()||out.output.empty()||out.date==0||
       out.symbol.empty()||out.series.empty())
        throw std::invalid_argument("required: --orders FILE --trades FILE --date YYYYMMDD "
                                    "--symbol SYMBOL --series SERIES --output DIR");
    return out;
}

struct Scenario {
    std::string strategy_name;
    execution::HistoricalExecutionSimulator simulator;
    research::MicrostructureSignalEngine signals{20};
    strategies::HistoricalMarketMaker strategy;
    Scenario(execution::HistoricalExecutionConfig execution_config,
             strategies::HistoricalMarketMakerConfig strategy_config,std::string name)
      :strategy_name(std::move(name)),simulator(execution_config),strategy(simulator,strategy_config){}
};

struct Runner final:historical::IHypotheticalExecutionLayer {
    std::vector<std::unique_ptr<Scenario>> scenarios;
    std::vector<research::MicrostructureSignals> signal_samples;
    std::uint64_t observations{};
    Runner() {
        const std::pair<execution::ExecutionModelKind,long double> models[]={
          {execution::ExecutionModelKind::Conservative,1.0L},
          {execution::ExecutionModelKind::Reference,0.5L},
          {execution::ExecutionModelKind::OptimisticUpperBound,0.0L}};
        std::uint64_t id=10'000'000;
        for(const auto [model,queue]:models) for(const auto variant:{
            strategies::HistoricalMarketMakerVariant::FixedSpread,
            strategies::HistoricalMarketMakerVariant::InventoryAware}) {
            auto ec=execution::HistoricalExecutionConfig::conservative(); ec.model=model;
            ec.participant_id=static_cast<ParticipantId>(scenarios.size()+1); ec.instrument_id=1;
            ec.initial_cash_paise=100'000'000; ec.fees={0,300};
            ec.maximum_absolute_position=50; ec.maximum_order_quantity=10;
            ec.submission_latency_micros=250; ec.cancellation_latency_micros=250;
            ec.replacement_latency_micros=250; ec.queue_ahead_fraction=queue;
            ec.taker_slippage_paise=1;
            strategies::HistoricalMarketMakerConfig sc;sc.variant=variant;sc.quote_quantity=1;
            sc.quote_half_spread_paise=5;sc.inventory_penalty_paise_per_unit=1;
            sc.inventory_limit=40;sc.minimum_observations=20;sc.refresh_every_observations=25;
            sc.first_order_id=id;id+=1'000'000;
            const std::string name=variant==strategies::HistoricalMarketMakerVariant::FixedSpread
                ?"fixed_spread":"inventory_aware";
            scenarios.push_back(std::make_unique<Scenario>(ec,sc,name));
        }
    }
    void on_historical_observation(const nse::HistoricalEvent& event,
                                   const historical::HistoricalSnapshot& book) override {
        for(auto& scenario:scenarios) {
            scenario->simulator.observe(event,book);
            const auto signals=scenario->signals.observe(event,book);
            scenario->strategy.on_observation(event,book,signals);
        }
        if(!scenarios.empty()&&(observations%100==0)) signal_samples.push_back(scenarios.front()->signals.latest());
        ++observations;
    }
    void finish(){for(auto& scenario:scenarios)scenario->simulator.finish_session();}
};

void write_outputs(const fs::path& directory,const Runner& runner,
                   const historical::QualityReport& quality,const historical::ReplayStatistics& replay) {
    fs::create_directories(directory);
    std::ofstream summary(directory/"execution_summary.csv");
    summary<<"scope,model,strategy,gross_pnl_paise,net_pnl_paise,fees_paise,spread_capture_paise,"
             "inventory_pnl_paise,fill_ratio,cancellation_ratio,average_abs_inventory,max_abs_inventory,"
             "maximum_drawdown,average_adverse_selection_paise,queue_uncertain_fills,"
             "average_execution_latency_micros,p95_execution_latency_micros,submissions,filled_quantity,"
             "quality_blocked_observations\n"<<std::setprecision(15);
    std::ofstream fills(directory/"hypothetical_fills.csv");
    fills<<"model,strategy,fill_id,order_id,side,price_paise,quantity,liquidity,evidence,"
           "execution_time_micros,historical_trade_id,fee_paise\n";
    for(const auto& scenario:runner.scenarios) {
        const auto metrics=scenario->simulator.metrics(); const auto model=scenario->simulator.config().model;
        summary<<"illustrative_incomplete_single_session,"<<execution::execution_model_name(model)<<','
               <<scenario->strategy_name<<','<<metrics.gross_pnl_paise<<','<<metrics.net_pnl_paise<<','
               <<metrics.fees_paise<<','<<metrics.spread_capture_paise<<','<<metrics.inventory_pnl_paise<<','
               <<metrics.fill_ratio<<','<<metrics.cancellation_ratio<<','<<metrics.average_absolute_inventory<<','
               <<metrics.maximum_absolute_inventory<<','<<metrics.maximum_drawdown<<','
               <<metrics.average_adverse_selection_paise<<','<<metrics.queue_uncertain_fills<<','
               <<metrics.average_execution_latency_micros<<','<<metrics.p95_execution_latency_micros<<','
               <<metrics.submissions<<','<<metrics.filled_quantity<<','<<metrics.quality_blocked_observations<<'\n';
        for(const auto& fill:scenario->simulator.fills())
            fills<<execution::execution_model_name(model)<<','<<scenario->strategy_name<<','<<fill.fill_id<<','
                 <<fill.order_id<<','<<(fill.side==Side::Buy?"buy":"sell")<<','<<fill.price_paise<<','
                 <<fill.quantity<<','<<(fill.liquidity_role==LiquidityRole::Maker?"maker":"taker")<<','
                 <<execution::execution_evidence_name(fill.evidence)<<','<<fill.execution_time_micros<<','
                 <<fill.historical_trade_id<<','<<fill.fee_paise<<'\n';
    }
    std::ofstream signals(directory/"microstructure_signal_samples.csv");
    signals<<"decision_time_micros,observations_used,imbalance,microprice_deviation_paise,momentum_paise,"
             "mean_reversion_paise,trade_flow_imbalance,spread_change_paise,depth_change,volatility\n";
    auto opt=[&](const std::optional<long double>& value){if(value)signals<<*value;};
    for(const auto& s:runner.signal_samples) {
        signals<<s.decision_time_micros<<','<<s.observations_used<<',';opt(s.imbalance);signals<<',';
        opt(s.microprice_deviation_paise);signals<<',';opt(s.momentum_paise);signals<<',';
        opt(s.mean_reversion_paise);signals<<',';opt(s.trade_flow_imbalance);signals<<',';
        opt(s.spread_change_paise);signals<<',';opt(s.depth_change);signals<<',';
        opt(s.short_horizon_volatility);signals<<'\n';
    }
    std::ofstream diagnostics(directory/"replay_and_quality_diagnostics.csv");
    diagnostics<<"parsed_orders,parsed_trades,applied_events,uncertain_events,missing_buy_refs,"
                 "missing_sell_refs,execution_overruns,crossed_observations,locked_observations\n";
    diagnostics<<replay.parsed_order_records<<','<<replay.parsed_trade_records<<','<<replay.applied_events<<','
               <<quality.uncertain_events<<','<<quality.count(historical::QualityIssueCode::MissingBuyOrderForTrade)<<','
               <<quality.count(historical::QualityIssueCode::MissingSellOrderForTrade)<<','
               <<quality.count(historical::QualityIssueCode::ExecutionExceedsOrder)<<','
               <<quality.count(historical::QualityIssueCode::CrossedBook)<<','
               <<quality.count(historical::QualityIssueCode::LockedBook)<<'\n';
}
} // namespace

int main(int argc,char** argv) try {
    const auto args=parse(argc,argv);const auto schema=nse::CmSchema::full_for_date(args.date);
    nse::NseFileEventStream orders(args.orders,nse::RecordKind::Order,nse::CmRecordParser(schema));
    nse::NseFileEventStream trades(args.trades,nse::RecordKind::Trade,nse::CmRecordParser(schema));
    historical::HistoricalMarketBook book;historical::QualityReport quality;Runner runner;
    historical::HistoricalReplayEngine engine({nse::InstrumentKey{args.symbol,args.series},true,5});
    const auto stats=engine.replay(orders,trades,book,quality,nullptr,&runner);runner.finish();
    write_outputs(args.output,runner,quality,stats);
    std::cout<<"A3.1 illustrative replay completed: "<<stats.applied_events<<" selected events\n"
             <<"Scenarios: "<<runner.scenarios.size()<<" (optimistic is upper-bound sensitivity only)\n"
             <<"Output: "<<args.output<<"\n"
             <<"Status: incomplete single-session sample; no alpha or profitability inference is valid\n";
    return 0;
} catch(const std::exception& error) {
    std::cerr<<"A3.1 replay failed: "<<error.what()<<'\n';return 1;
}
