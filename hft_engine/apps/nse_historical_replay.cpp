#include "historical/replay.hpp"
#include "market_data/file_integrity.hpp"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>

using namespace hft;

namespace {
struct Arguments {
    std::vector<std::filesystem::path> orders,trades; std::filesystem::path output;
    std::uint32_t date{}; bool trimmed{};
    std::optional<nse::InstrumentKey> instrument;
    std::optional<std::string> orders_md5,trades_md5;
};

Arguments arguments(int argc,char** argv) {
    Arguments out;
    for(int i=1;i<argc;++i) {
        const std::string_view arg=argv[i];
        const auto value=[&]() -> std::string {
            if(++i>=argc) throw std::invalid_argument("missing value after "+std::string(arg)); return argv[i];
        };
        if(arg=="--orders") out.orders.emplace_back(value());
        else if(arg=="--trades") out.trades.emplace_back(value());
        else if(arg=="--date") out.date=static_cast<std::uint32_t>(std::stoul(value()));
        else if(arg=="--output") out.output=value();
        else if(arg=="--symbol") {if(!out.instrument)out.instrument=nse::InstrumentKey{};out.instrument->symbol=value();}
        else if(arg=="--series") {if(!out.instrument)out.instrument=nse::InstrumentKey{};out.instrument->series=value();}
        else if(arg=="--trimmed") out.trimmed=true;
        else if(arg=="--orders-md5") out.orders_md5=value();
        else if(arg=="--trades-md5") out.trades_md5=value();
        else throw std::invalid_argument("unknown argument: "+std::string(arg));
    }
    if(out.orders.empty()||out.trades.empty()||out.output.empty()||out.date==0)
        throw std::invalid_argument("required: --orders FILE --trades FILE --date YYYYMMDD --output DIR");
    if(out.instrument&&(out.instrument->symbol.empty()||out.instrument->series.empty()))
        throw std::invalid_argument("--symbol and --series must be supplied together");
    return out;
}

std::string csv_quote(const std::string& value) {
    std::string out="\""; for(char c:value){if(c=='\"')out+='\"';out+=c;} return out+'\"';
}

void write_quality(const std::filesystem::path& directory,const historical::QualityReport& report) {
    std::ofstream out(directory/"reconstruction_warnings.csv");
    out<<"severity,code,source_file,source_record,symbol,series,message\n";
    for(const auto& issue:report.issues)
        out<<historical::severity_name(issue.severity)<<','<<historical::issue_code_name(issue.code)<<','
           <<csv_quote(issue.source.file)<<','<<issue.source.record_number<<','
           <<csv_quote(issue.instrument.symbol)<<','<<csv_quote(issue.instrument.series)<<','
           <<csv_quote(issue.message)<<'\n';
    std::ofstream counts(directory/"quality_issue_counts.csv");
    counts<<"code,count\n";
    const historical::QualityIssueCode codes[]={
      historical::QualityIssueCode::DuplicateOrder,historical::QualityIssueCode::MissingOrderForModify,
      historical::QualityIssueCode::MissingOrderForCancel,historical::QualityIssueCode::MissingBuyOrderForTrade,
      historical::QualityIssueCode::MissingSellOrderForTrade,historical::QualityIssueCode::ExecutionExceedsOrder,
      historical::QualityIssueCode::SideMismatch,historical::QualityIssueCode::InstrumentMismatch,
      historical::QualityIssueCode::NegativeQuantity,historical::QualityIssueCode::CrossedBook,
      historical::QualityIssueCode::LockedBook,historical::QualityIssueCode::TimestampRegression,
      historical::QualityIssueCode::AmbiguousInterleave,historical::QualityIssueCode::SessionResetWithOpenOrders,
      historical::QualityIssueCode::NonRestingMarketOrder,historical::QualityIssueCode::DisclosedRefreshInferred,
      historical::QualityIssueCode::TickSizeViolation,historical::QualityIssueCode::LotSizeViolation,
      historical::QualityIssueCode::ParseFailure};
    for(const auto code:codes) counts<<historical::issue_code_name(code)<<','<<report.count(code)<<'\n';
}

void write_activity(const std::filesystem::path& directory,const historical::QualityReport& report,
                    const historical::ReplayStatistics& stats,const nse::CmSchema& schema) {
    std::ofstream out(directory/"order_activity_statistics.csv");
    out<<"schema,parsed_orders,parsed_trades,applied_events,filtered_events,order_adds,"
         "order_modifications,order_cancellations,executions,uncertain_events,sessions\n";
    out<<schema.label()<<','<<stats.parsed_order_records<<','<<stats.parsed_trade_records<<','
       <<stats.applied_events<<','<<stats.filtered_events<<','<<report.order_adds<<','
       <<report.order_modifications<<','<<report.order_cancellations<<','<<report.executions<<','
       <<report.uncertain_events<<','<<report.sessions<<'\n';
}

void write_trade_summary(const std::filesystem::path& directory,
                         const microstructure::AnalyticsCollector* analytics) {
    std::ofstream out(directory/"trade_summary.csv");
    out<<"symbol,series,trades,quantity,vwap_paise\n";
    if(!analytics||analytics->samples().empty()) return;
    const auto& last=analytics->samples().back();
    out<<csv_quote(analytics->instrument().symbol)<<','<<csv_quote(analytics->instrument().series)<<','
       <<last.cumulative_trades<<','<<last.cumulative_trade_quantity<<',';
    if(last.cumulative_vwap_paise) out<<std::setprecision(15)<<*last.cumulative_vwap_paise;
    out<<'\n';
}
} // namespace

int main(int argc,char** argv) try {
    const auto args=arguments(argc,argv);
    if(args.orders_md5) {
        if(args.orders.size()!=1) throw std::invalid_argument("--orders-md5 requires one order file");
        nse::verify_file_integrity(args.orders.front(),*args.orders_md5);
    }
    if(args.trades_md5) {
        if(args.trades.size()!=1) throw std::invalid_argument("--trades-md5 requires one trade file");
        nse::verify_file_integrity(args.trades.front(),*args.trades_md5);
    }
    const auto schema=args.trimmed?nse::CmSchema::trimmed(args.date):nse::CmSchema::full_for_date(args.date);
    std::vector<std::unique_ptr<nse::NseFileEventStream>> order_storage,trade_storage;
    std::vector<nse::NseFileEventStream*> order_streams,trade_streams;
    for(std::size_t i=0;i<args.orders.size();++i) {
        order_storage.push_back(std::make_unique<nse::NseFileEventStream>(args.orders[i],
            nse::RecordKind::Order,nse::CmRecordParser(schema),static_cast<std::uint32_t>(i+1)));
        order_streams.push_back(order_storage.back().get());
    }
    for(std::size_t i=0;i<args.trades.size();++i) {
        trade_storage.push_back(std::make_unique<nse::NseFileEventStream>(args.trades[i],
            nse::RecordKind::Trade,nse::CmRecordParser(schema),static_cast<std::uint32_t>(i+1)));
        trade_streams.push_back(trade_storage.back().get());
    }
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    std::optional<microstructure::AnalyticsCollector> analytics;
    if(args.instrument) analytics.emplace(*args.instrument);
    historical::HistoricalReplayEngine replay({args.instrument,true,5});
    const auto stats=replay.replay(order_streams,trade_streams,book,quality,analytics?&*analytics:nullptr);
    std::filesystem::create_directories(args.output);
    write_quality(args.output,quality); write_activity(args.output,quality,stats,schema);
    write_trade_summary(args.output,analytics?&*analytics:nullptr);
    if(analytics) {
        analytics->write_csv(args.output/"microstructure_indicators.csv");
        analytics->write_depth_csv(args.output/"reconstructed_top_of_book_and_depth.csv");
        analytics->write_depth_csv(args.output/"market_depth_summary.csv");
    }
    std::cout<<"Schema: "<<schema.label()<<'\n'
             <<"Parsed records: "<<(stats.parsed_order_records+stats.parsed_trade_records)<<'\n'
             <<"Applied events: "<<stats.applied_events<<'\n'
             <<"Records/second: "<<static_cast<double>(stats.parsed_records_per_second())<<'\n'
             <<"Applied events/second: "<<static_cast<double>(stats.applied_events_per_second())<<'\n'
             <<"Average book update ns: "<<static_cast<double>(stats.average_book_update_nanoseconds())<<'\n'
             <<"Peak resident KiB: "<<stats.peak_resident_kib<<'\n'
             <<"Ambiguous cross-source ties: "<<stats.ambiguous_cross_source_ties<<'\n'
             <<"Retained quality issues: "<<quality.issues.size()<<'\n';
    return 0;
} catch(const std::exception& error) {
    std::cerr<<"NSE replay failed: "<<error.what()<<'\n'; return 1;
}
