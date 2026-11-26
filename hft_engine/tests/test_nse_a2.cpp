#include "exchange/exchange.hpp"
#include "historical/replay.hpp"
#include "market_data/file_integrity.hpp"
#include <filesystem>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <zlib.h>

using namespace hft;
namespace fs=std::filesystem;

static int failures=0;
#define CHECK(x) do{if(!(x))throw std::runtime_error(std::string("CHECK failed: ")+#x);}while(0)
#define CHECK_EQ(a,b) CHECK((a)==(b))

static std::string digits(std::uint64_t value,std::size_t width) {
    std::ostringstream out; out<<std::setw(static_cast<int>(width))<<std::setfill('0')<<value;
    const auto result=out.str(); if(result.size()!=width) throw std::runtime_error("fixture overflow");
    return result;
}
static std::string fixed(std::string value,std::size_t width) {
    if(value.size()>width) throw std::runtime_error("fixture text overflow");
    return std::string(width-value.size(),' ')+value;
}

// Specification-derived synthetic fixtures. They are not represented as observed NSE data.
static std::string order_record(const nse::CmSchema& schema,std::uint64_t id,std::uint64_t jiffies,
                                Side side,char activity,std::string symbol="TEST",std::string series="EQ",
                                Quantity quantity=10,Price price=12345,Quantity disclosed=0,
                                std::string indicator="RM") {
    std::string out=indicator+"CASH"+digits(id,16)+digits(jiffies,14)+
        (side==Side::Buy?"B":"S")+std::string(1,activity)+fixed(symbol,10)+fixed(series,2);
    if(schema.variant==nse::DatasetVariant::Trimmed)
        out+=digits(static_cast<std::uint64_t>(quantity),10)+digits(static_cast<std::uint64_t>(price),8);
    else out+=digits(static_cast<std::uint64_t>(disclosed),schema.order_quantity_width)+
              digits(static_cast<std::uint64_t>(quantity),schema.order_quantity_width)+
              digits(static_cast<std::uint64_t>(price),8)+digits(0,8)+"NNN03";
    CHECK_EQ(out.size(),schema.order_record_length); return out;
}
static std::string trade_record(const nse::CmSchema& schema,std::uint64_t trade_id,
                                std::uint64_t jiffies,std::uint64_t buy,std::uint64_t sell,
                                std::string symbol="TEST",std::string series="EQ",
                                Quantity quantity=4,Price price=12345,std::string indicator="RM") {
    std::string out=indicator+"CASH";
    if(schema.variant==nse::DatasetVariant::Full) out+=digits(trade_id,schema.trade_id_width);
    out+=digits(jiffies,14)+fixed(symbol,10)+fixed(series,2)+digits(static_cast<std::uint64_t>(price),8)+
         digits(static_cast<std::uint64_t>(quantity),schema.trade_quantity_width)+digits(buy,16);
    if(schema.variant==nse::DatasetVariant::Full) out+="03";
    out+=digits(sell,16);
    if(schema.variant==nse::DatasetVariant::Full) out+="03";
    CHECK_EQ(out.size(),schema.trade_record_length); return out;
}
static nse::SourceLocation source(std::uint64_t n,nse::RecordKind kind=nse::RecordKind::Order) {
    return {"synthetic_spec_fixture.dat",n,kind,1};
}
static nse::HistoricalEvent event(nse::HistoricalEventType type,std::uint64_t order,std::uint64_t jiffy,
                                  Side side,Price price,Quantity quantity,std::string symbol="TEST") {
    nse::HistoricalEvent e; e.schema_version="synthetic-normalized-v1"; e.source=source(jiffy);
    e.trading_date=20240410; e.type=type; e.phase=nse::MarketPhase::Regular;
    e.instrument={std::move(symbol),"EQ"}; e.raw_jiffies=jiffy;
    e.unix_time_micros=nse::unix_micros_from_jiffies(jiffy); e.order_id=order;
    e.side=side; e.price_paise=price; e.quantity=quantity; e.original_quantity=quantity;
    e.market_order=nse::TriStateFlag::No; return e;
}

static void test_schema_date_transitions() {
    const auto old=nse::CmSchema::full_for_date(20240410);
    CHECK_EQ(old.order_record_length,87U); CHECK_EQ(old.trade_record_length,100U);
    const auto id17=nse::CmSchema::full_for_date(20240701);
    CHECK_EQ(id17.order_record_length,87U); CHECK_EQ(id17.trade_record_length,101U);
    const auto exception=nse::CmSchema::full_for_date(20250328);
    CHECK_EQ(exception.order_record_length,91U); CHECK_EQ(exception.trade_record_length,103U);
    const auto reverted=nse::CmSchema::full_for_date(20250401);
    CHECK_EQ(reverted.order_record_length,87U); CHECK_EQ(reverted.trade_record_length,101U);
    const auto current=nse::CmSchema::full_for_date(20250616);
    CHECK_EQ(current.order_record_length,91U); CHECK_EQ(current.trade_record_length,103U);
    const auto trim=nse::CmSchema::trimmed(20260518,nse::SpecVersion::V1_18);
    CHECK_EQ(trim.order_record_length,68U); CHECK_EQ(trim.trade_record_length,82U);
}
static void test_full_fixed_width_parsing() {
    const auto schema=nse::CmSchema::full_for_date(20240410);
    nse::CmRecordParser parser(schema);
    auto order=parser.parse(order_record(schema,85,91'200'611'817'221ULL,Side::Buy,'1',"ABC","EQ",25,12345,5),
                            nse::RecordKind::Order,source(1));
    CHECK_EQ(order.type,nse::HistoricalEventType::OrderAdd); CHECK_EQ(order.order_id,85U);
    CHECK_EQ(order.instrument.symbol,"ABC"); CHECK_EQ(order.original_quantity,25);
    CHECK_EQ(order.disclosed_quantity,5); CHECK_EQ(order.price_paise,12345);
    CHECK_EQ(order.raw_record.size(),87U);
    auto trade=parser.parse(trade_record(schema,7,91'200'611'817'222ULL,85,86,"ABC","EQ",4,12345),
                            nse::RecordKind::Trade,source(2,nse::RecordKind::Trade));
    CHECK_EQ(trade.trade_id,7U); CHECK_EQ(trade.buy_order_id,85U); CHECK_EQ(trade.sell_order_id,86U);
    CHECK_EQ(trade.quantity,4); CHECK_EQ(trade.raw_record.size(),100U);
}
static void test_later_and_trimmed_parsing() {
    for(const std::uint32_t date:{20240701U,20250616U}) {
        const auto schema=nse::CmSchema::full_for_date(date); nse::CmRecordParser parser(schema);
        CHECK(parser.parse(order_record(schema,1,100,Side::Sell,'4'),nse::RecordKind::Order,source(1)).order_id==1);
        CHECK(parser.parse(trade_record(schema,99,101,1,2),nse::RecordKind::Trade,
                           source(2,nse::RecordKind::Trade)).trade_id==99);
    }
    const auto trim=nse::CmSchema::trimmed(20260903); nse::CmRecordParser parser(trim);
    auto order=parser.parse(order_record(trim,1,100,Side::Buy,'1',"ABC","BE",20,999),
                            nse::RecordKind::Order,source(1));
    CHECK_EQ(order.market_order,nse::TriStateFlag::Unavailable); CHECK_EQ(order.original_quantity,20);
    auto trade=parser.parse(trade_record(trim,0,101,1,2,"ABC","BE",3,999),
                            nse::RecordKind::Trade,source(2,nse::RecordKind::Trade));
    CHECK(!trade.has_trade_id); CHECK_EQ(trade.quantity,3);
}
static void test_v119_closing_auction_versioning() {
    const auto v119=nse::CmSchema::trimmed(20260903,nse::SpecVersion::V1_19);
    nse::CmRecordParser parser119(v119);
    CHECK_EQ(parser119.parse(order_record(v119,1,100,Side::Buy,'1',"ABC","EQ",1,100,0,"CA"),
                             nse::RecordKind::Order,source(1)).phase,nse::MarketPhase::ClosingAuction);
    const auto v118=nse::CmSchema::trimmed(20260518,nse::SpecVersion::V1_18);
    bool threw=false; try {(void)nse::CmRecordParser(v118).parse(
        order_record(v118,1,100,Side::Buy,'1',"ABC","EQ",1,100,0,"CA"),
        nse::RecordKind::Order,source(1));} catch(const nse::ParseError&){threw=true;}
    CHECK(threw);
}
static void test_jiffy_conversion() {
    CHECK_EQ(nse::unix_micros_from_jiffies(91'200'611'817'221ULL),1'707'123'898'089'920LL);
    CHECK_EQ(nse::unix_micros_from_jiffies(0),315'513'000'000'000LL);
}
static void test_strict_invalid_records() {
    const auto schema=nse::CmSchema::full_for_date(20240410); nse::CmRecordParser parser(schema);
    const auto valid=order_record(schema,1,100,Side::Buy,'1');
    bool truncated=false; try{(void)parser.parse(valid.substr(0,86),nse::RecordKind::Order,source(1));}
        catch(const nse::ParseError&){truncated=true;} CHECK(truncated);
    auto invalid=valid; invalid[6]='X'; bool numeric=false;
    try{(void)parser.parse(invalid,nse::RecordKind::Order,source(2));}catch(const nse::ParseError&){numeric=true;}
    CHECK(numeric);
    auto invalid_activity=valid; invalid_activity[37]='9'; bool activity=false;
    try{(void)parser.parse(invalid_activity,nse::RecordKind::Order,source(3));}catch(const nse::ParseError&){activity=true;}
    CHECK(activity);
}
static void test_plain_and_gzip_streaming() {
    const auto schema=nse::CmSchema::full_for_date(20240410); const auto line=order_record(schema,1,100,Side::Buy,'1');
    const auto plain=fs::temp_directory_path()/"nse_a2_stream.dat";
    const auto gzip=fs::temp_directory_path()/"nse_a2_stream.dat.gz";
    {std::ofstream out(plain,std::ios::binary);out<<line<<'\n';}
    gzFile gz=gzopen(gzip.c_str(),"wb"); CHECK(gz!=nullptr); CHECK(gzputs(gz,(line+"\n").c_str())>0); CHECK_EQ(gzclose(gz),Z_OK);
    nse::NseFileEventStream a(plain,nse::RecordKind::Order,nse::CmRecordParser(schema));
    nse::NseFileEventStream b(gzip,nse::RecordKind::Order,nse::CmRecordParser(schema));
    CHECK_EQ(a.next()->raw_record,b.next()->raw_record); CHECK(!a.next()); CHECK(!b.next());
    fs::remove(plain); fs::remove(gzip);
}
static void test_order_lifecycle() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,100,10),quality);
    CHECK_EQ(*book.snapshot({"TEST","EQ"}).best_bid,100);
    book.apply(event(nse::HistoricalEventType::OrderModify,1,2,Side::Buy,101,6),quality);
    auto snap=book.snapshot({"TEST","EQ"}); CHECK_EQ(*snap.best_bid,101); CHECK_EQ(snap.total_visible_bid,6);
    book.apply(event(nse::HistoricalEventType::OrderCancel,1,3,Side::Buy,101,6),quality);
    CHECK(!book.snapshot({"TEST","EQ"}).best_bid); CHECK_EQ(book.active_order_count(),0U);
}
static void test_partial_execution_reconciliation() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,100,10),quality);
    book.apply(event(nse::HistoricalEventType::OrderAdd,2,2,Side::Sell,101,10),quality);
    auto trade=event(nse::HistoricalEventType::Execution,0,3,Side::Buy,100,4);
    trade.source.record_kind=nse::RecordKind::Trade; trade.buy_order_id=1; trade.sell_order_id=2;
    book.apply(trade,quality); const auto snap=book.snapshot({"TEST","EQ"});
    CHECK_EQ(snap.total_visible_bid,6); CHECK_EQ(snap.total_visible_ask,6);
    CHECK_EQ(quality.executions,1U); CHECK_EQ(quality.count(historical::QualityIssueCode::ExecutionExceedsOrder),0U);
}
static void test_missing_and_excess_references() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,100,2),quality);
    auto trade=event(nse::HistoricalEventType::Execution,0,2,Side::Buy,100,3);
    trade.buy_order_id=1; trade.sell_order_id=999; trade.source.record_kind=nse::RecordKind::Trade;
    book.apply(trade,quality);
    CHECK_EQ(quality.count(historical::QualityIssueCode::ExecutionExceedsOrder),1U);
    CHECK_EQ(quality.count(historical::QualityIssueCode::MissingSellOrderForTrade),1U);
}
static void test_multiple_instruments_and_sessions() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,100,2,"AAA"),quality);
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,2,Side::Sell,200,3,"BBB"),quality);
    CHECK_EQ(book.instrument_count(),2U); CHECK_EQ(*book.snapshot({"AAA","EQ"}).best_bid,100);
    auto next=event(nse::HistoricalEventType::OrderAdd,2,3,Side::Buy,99,1,"AAA"); next.trading_date=20240411;
    book.apply(next,quality); CHECK_EQ(quality.sessions,2U); CHECK_EQ(book.active_order_count(),1U);
    CHECK_EQ(quality.count(historical::QualityIssueCode::SessionResetWithOpenOrders),1U);
}
static void test_locked_crossed_and_timestamp_checks() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,10,Side::Buy,101,1),quality);
    book.apply(event(nse::HistoricalEventType::OrderAdd,2,11,Side::Sell,101,1),quality);
    book.apply(event(nse::HistoricalEventType::OrderAdd,3,9,Side::Buy,102,1),quality);
    CHECK(quality.count(historical::QualityIssueCode::LockedBook)>0);
    CHECK(quality.count(historical::QualityIssueCode::CrossedBook)>0);
    CHECK(quality.count(historical::QualityIssueCode::TimestampRegression)>0);
}

struct Observer final:historical::IHypotheticalExecutionLayer {
    std::size_t calls{}; void on_historical_observation(const nse::HistoricalEvent&,
        const historical::HistoricalSnapshot&) override{++calls;}
};
static void test_replay_ties_determinism_and_isolation() {
    const auto schema=nse::CmSchema::full_for_date(20240410);
    const auto order_path=fs::temp_directory_path()/"nse_a2_orders.dat";
    const auto trade_path=fs::temp_directory_path()/"nse_a2_trades.dat";
    {std::ofstream out(order_path);out<<order_record(schema,1,100,Side::Buy,'1')<<'\n'
       <<order_record(schema,2,100,Side::Sell,'1',"TEST","EQ",10,101)<<'\n';}
    {std::ofstream out(trade_path);out<<trade_record(schema,1,100,1,2)<<'\n';}
    auto run=[&](historical::QualityReport& quality,Observer& observer){
        nse::NseFileEventStream orders(order_path,nse::RecordKind::Order,nse::CmRecordParser(schema));
        nse::NseFileEventStream trades(trade_path,nse::RecordKind::Trade,nse::CmRecordParser(schema));
        historical::HistoricalMarketBook book; historical::HistoricalReplayEngine replay;
        const auto stats=replay.replay(orders,trades,book,quality,nullptr,&observer);
        return std::pair(stats,book.snapshot({"TEST","EQ"}));
    };
    historical::QualityReport qa,qb; Observer oa,ob; const auto a=run(qa,oa),b=run(qb,ob);
    CHECK_EQ(a.first.applied_events,3U); CHECK(a.first.ambiguous_cross_source_ties>0);
    CHECK_EQ(a.second.total_visible_bid,b.second.total_visible_bid); CHECK_EQ(oa.calls,3U);
    CHECK(qa.count(historical::QualityIssueCode::AmbiguousInterleave)>0);
    SimulatedExchange synthetic; synthetic.add_instrument({1,"TEST",1,1});
    CHECK(!synthetic.snapshot(1).best_bid); // historical replay never enters synthetic matcher
    fs::remove(order_path); fs::remove(trade_path);
}
static void test_disclosed_refresh_is_flagged() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    auto buy=event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,100,10); buy.disclosed_quantity=3;
    book.apply(buy,quality); auto sell=event(nse::HistoricalEventType::OrderAdd,2,2,Side::Sell,101,10);
    book.apply(sell,quality); auto trade=event(nse::HistoricalEventType::Execution,0,3,Side::Buy,100,3);
    trade.buy_order_id=1;trade.sell_order_id=2;book.apply(trade,quality);
    CHECK_EQ(book.snapshot({"TEST","EQ"}).total_visible_bid,3);
    CHECK_EQ(quality.count(historical::QualityIssueCode::DisclosedRefreshInferred),1U);
}
static void test_randomized_quantity_conservation() {
    historical::HistoricalMarketBook book; historical::QualityReport quality; std::mt19937 rng(17);
    Quantity expected_bid=0,expected_ask=0; std::uint64_t id=1,jiffy=1;
    for(int i=0;i<500;++i) {
        const Quantity q=1+static_cast<Quantity>(rng()%10); const Side side=i%2?Side::Buy:Side::Sell;
        book.apply(event(nse::HistoricalEventType::OrderAdd,id++,jiffy++,side,
                         side==Side::Buy?99:101,q),quality);
        if(side==Side::Buy)expected_bid+=q;else expected_ask+=q;
    }
    const auto snap=book.snapshot({"TEST","EQ"}); CHECK_EQ(snap.total_visible_bid,expected_bid);
    CHECK_EQ(snap.total_visible_ask,expected_ask); CHECK_EQ(book.active_order_count(),500U);
    CHECK_EQ(quality.count(historical::QualityIssueCode::NegativeQuantity),0U);
}
static void test_checksum_validation() {
    const auto path=fs::temp_directory_path()/"nse_a2_checksum.dat";
    {std::ofstream out(path,std::ios::binary);out<<"abc";}
    CHECK_EQ(nse::md5_file(path),"900150983cd24fb0d6963f7d28e17f72");
    nse::verify_file_integrity(path,"900150983cd24fb0d6963f7d28e17f72",3);
    bool threw=false;try{nse::verify_file_integrity(path,"00000000000000000000000000000000");}
        catch(const std::runtime_error&){threw=true;}CHECK(threw);fs::remove(path);
}
static void test_microstructure_metrics() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    microstructure::AnalyticsCollector analytics({"TEST","EQ"},5);
    for(const auto& e:{event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,99,10),
                       event(nse::HistoricalEventType::OrderAdd,2,2,Side::Sell,101,20)}) {
        book.apply(e,quality); analytics.observe(e,book.snapshot(e.instrument));
    }
    const auto& sample=analytics.samples().back(); CHECK_EQ(*sample.spread_paise,2);
    CHECK_EQ(*sample.mid_paise,100.0L); CHECK(*sample.imbalance<0);
    CHECK(*sample.microprice_paise<100.0L);
}
static void test_effective_dated_instrument_rules() {
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    book.add_instrument_rule({{"TEST","EQ"},20240101,20241231,5,10});
    book.apply(event(nse::HistoricalEventType::OrderAdd,1,1,Side::Buy,101,7),quality);
    CHECK_EQ(quality.count(historical::QualityIssueCode::TickSizeViolation),1U);
    CHECK_EQ(quality.count(historical::QualityIssueCode::LotSizeViolation),1U);
}
static void test_split_stream_replay() {
    const auto schema=nse::CmSchema::full_for_date(20240410);
    const auto o1=fs::temp_directory_path()/"nse_a2_order_01.dat";
    const auto o2=fs::temp_directory_path()/"nse_a2_order_02.dat";
    const auto tr=fs::temp_directory_path()/"nse_a2_trade_01.dat";
    {std::ofstream out(o1);out<<order_record(schema,1,100,Side::Buy,'1')<<'\n';}
    {std::ofstream out(o2);out<<order_record(schema,2,101,Side::Sell,'1',"TEST","EQ",10,12346)<<'\n';}
    {std::ofstream out(tr);out<<trade_record(schema,1,102,1,2)<<'\n';}
    nse::NseFileEventStream so1(o1,nse::RecordKind::Order,nse::CmRecordParser(schema),1);
    nse::NseFileEventStream so2(o2,nse::RecordKind::Order,nse::CmRecordParser(schema),2);
    nse::NseFileEventStream st(tr,nse::RecordKind::Trade,nse::CmRecordParser(schema),1);
    historical::HistoricalMarketBook book; historical::QualityReport quality;
    historical::HistoricalReplayEngine replay;
    auto stats=replay.replay(std::vector<nse::NseFileEventStream*>{&so1,&so2},
                             std::vector<nse::NseFileEventStream*>{&st},book,quality);
    CHECK_EQ(stats.parsed_order_records,2U); CHECK_EQ(stats.parsed_trade_records,1U);
    CHECK_EQ(book.snapshot({"TEST","EQ"}).total_visible_bid,6);
    CHECK_EQ(book.snapshot({"TEST","EQ"}).total_visible_ask,6);
    fs::remove(o1);fs::remove(o2);fs::remove(tr);
}

int main(){
    const std::vector<std::pair<const char*,std::function<void()>>> tests={
      {"schema date transitions",test_schema_date_transitions},{"full fixed width",test_full_fixed_width_parsing},
      {"later and trimmed schemas",test_later_and_trimmed_parsing},{"v1.19 closing auction",test_v119_closing_auction_versioning},
      {"jiffy conversion",test_jiffy_conversion},{"strict invalid records",test_strict_invalid_records},
      {"plain and gzip streaming",test_plain_and_gzip_streaming},{"order lifecycle",test_order_lifecycle},
      {"partial execution",test_partial_execution_reconciliation},{"missing and excess refs",test_missing_and_excess_references},
      {"multi instrument sessions",test_multiple_instruments_and_sessions},{"locked crossed timestamp",test_locked_crossed_and_timestamp_checks},
      {"replay ties isolation",test_replay_ties_determinism_and_isolation},{"disclosed refresh",test_disclosed_refresh_is_flagged},
      {"randomized conservation",test_randomized_quantity_conservation},{"checksum",test_checksum_validation},
      {"microstructure metrics",test_microstructure_metrics},{"effective dated rules",test_effective_dated_instrument_rules},
      {"split stream replay",test_split_stream_replay}};
    for(const auto& [name,test]:tests)try{test();std::cout<<"PASS: "<<name<<'\n';}
      catch(const std::exception& e){++failures;std::cerr<<"FAIL: "<<name<<" -- "<<e.what()<<'\n';}
    std::cout<<"NSE A2 tests: "<<tests.size()<<", failures: "<<failures<<'\n';return failures?1:0;
}
