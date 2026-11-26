#include "dataset/catalogue.hpp"
#include "market_data/file_integrity.hpp"
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <unistd.h>
#include <zlib.h>

using namespace hft;
namespace fs=std::filesystem;
namespace ds=hft::dataset;

static int failures=0;
#define CHECK(x) do{if(!(x))throw std::runtime_error(std::string("CHECK failed: ")+#x);}while(0)
#define CHECK_EQ(a,b) CHECK((a)==(b))

struct TempDir {
    fs::path path;
    explicit TempDir(std::string name):path(fs::temp_directory_path()/("nse_a32_"+name+"_"+std::to_string(getpid()))) {
        fs::remove_all(path);fs::create_directories(path);
    }
    ~TempDir(){std::error_code error;fs::remove_all(path,error);fs::remove_all(path.string()+"_managed",error);
        fs::remove_all(path.string()+"_a",error);fs::remove_all(path.string()+"_b",error);}
};
static std::string digits(std::uint64_t value,std::size_t width) {
    std::ostringstream out;out<<std::setw(static_cast<int>(width))<<std::setfill('0')<<value;
    if(out.str().size()!=width)throw std::runtime_error("fixture overflow");return out.str();
}
static std::string fixed(std::string value,std::size_t width) {
    if(value.size()>width)throw std::runtime_error("fixture text overflow");return std::string(width-value.size(),' ')+value;
}
static std::string order_record(const nse::CmSchema& schema,std::uint64_t id,std::uint64_t time,
                                Side side,char activity,Price price,Quantity quantity=10) {
    std::string out="RMCASH"+digits(id,16)+digits(time,14)+(side==Side::Buy?"B":"S")+
        std::string(1,activity)+fixed("TEST",10)+fixed("EQ",2);
    if(schema.variant==nse::DatasetVariant::Trimmed)
        out+=digits(static_cast<std::uint64_t>(quantity),10)+digits(static_cast<std::uint64_t>(price),8);
    else out+=digits(0,schema.order_quantity_width)+digits(static_cast<std::uint64_t>(quantity),schema.order_quantity_width)+
        digits(static_cast<std::uint64_t>(price),8)+digits(0,8)+"NNN03";
    CHECK_EQ(out.size(),schema.order_record_length);return out;
}
static std::string trade_record(const nse::CmSchema& schema,std::uint64_t trade,std::uint64_t time,
                                std::uint64_t buy,std::uint64_t sell,Price price=100,Quantity quantity=2) {
    std::string out="RMCASH";if(schema.variant==nse::DatasetVariant::Full)out+=digits(trade,schema.trade_id_width);
    out+=digits(time,14)+fixed("TEST",10)+fixed("EQ",2)+digits(static_cast<std::uint64_t>(price),8)+
        digits(static_cast<std::uint64_t>(quantity),schema.trade_quantity_width)+digits(buy,16);
    if(schema.variant==nse::DatasetVariant::Full)out+="03";out+=digits(sell,16);
    if(schema.variant==nse::DatasetVariant::Full)out+="03";CHECK_EQ(out.size(),schema.trade_record_length);return out;
}
static void text_file(const fs::path& path,const std::vector<std::string>& lines) {
    std::ofstream out(path,std::ios::binary);for(const auto& line:lines)out<<line<<'\n';
}
static void gzip_file(const fs::path& path,const std::vector<std::string>& lines) {
    gzFile file=gzopen(path.c_str(),"wb");CHECK(file!=nullptr);
    for(const auto& line:lines)CHECK(gzputs(file,(line+"\n").c_str())>0);CHECK_EQ(gzclose(file),Z_OK);
}
static void session(const fs::path& input,std::uint32_t date,std::uint64_t seed=0,bool gzip=false,
                    bool complete=true,bool missing_reference=false) {
    const auto schema=nse::CmSchema::full_for_date(date);const auto suffix=gzip?".txt.gz":".txt";
    const auto order=input/("CASH_Orders_"+std::to_string(date)+suffix);
    const auto trade=input/("CASH_Trades_"+std::to_string(date)+suffix);
    const std::uint64_t buy=seed+1,sell=seed+2;
    const std::vector<std::string> orders={order_record(schema,buy,100+seed,Side::Buy,'1',99),
                                           order_record(schema,sell,101+seed,Side::Sell,'1',101)};
    const std::vector<std::string> trades={trade_record(schema,seed+10,102+seed,buy,missing_reference?999999:sell)};
    if(gzip){gzip_file(order,orders);gzip_file(trade,trades);}else{text_file(order,orders);text_file(trade,trades);}
    if(complete){std::ofstream marker(input/(std::to_string(date)+".complete"));marker<<"caller-confirmed synthetic fixture\n";}
}
static ds::IngestionOptions qualified_options() {
    ds::IngestionOptions options;options.provider="synthetic-test-provider";options.data_product="synthetic-fixture";
    options.license_identifier="synthetic-no-license";options.source_provenance="generated_by_test_nse_a3_2";
    options.qualification.minimum_qualified_observations=1;
    options.qualification.maximum_qualified_blocked_percentage=100;
    options.qualification.maximum_partial_blocked_percentage=100;return options;
}

static void test_multiday_and_session_boundaries() {
    TempDir t("multiday");session(t.path,20240410,0);session(t.path,20240411,100);
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK_EQ(result.manifests.size(),2U);CHECK_EQ(result.catalogue.size(),2U);
    CHECK_EQ(result.catalogue[0].quality_status,ds::QualityStatus::Qualified);
    CHECK_EQ(result.catalogue[1].missing_order_references,0U); // reused lifecycle shape cannot leak across dates
}
static void test_missing_companion_quarantine() {
    TempDir t("missing");const auto schema=nse::CmSchema::full_for_date(20240410);
    text_file(t.path/"CASH_Orders_20240410.txt",{order_record(schema,1,100,Side::Buy,'1',99)});
    const auto managed=t.path.string()+"_managed";const auto result=ds::MultiSessionIngestor{}.ingest(t.path,managed,qualified_options());
    CHECK_EQ(result.statistics.sessions_quarantined,1U);CHECK_EQ(result.manifests[0].processing_status,ds::ProcessingStatus::Quarantined);
    CHECK(fs::exists(fs::path(managed)/"quarantine"/"CM-20240410.json"));
}
static void test_unidentified_date_quarantine() {
    TempDir t("undated");const auto schema=nse::CmSchema::full_for_date(20240410);
    text_file(t.path/"CASH_Orders_UNKNOWN.txt",{order_record(schema,1,100,Side::Buy,'1',99)});
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK_EQ(result.statistics.sessions_quarantined,1U);CHECK_EQ(result.manifests.size(),1U);
    CHECK(result.manifests[0].status_detail.find("date cannot be identified")!=std::string::npos);
}
static void test_duplicate_files() {
    TempDir t("duplicate");const auto schema=nse::CmSchema::full_for_date(20240410);
    const auto record=order_record(schema,1,100,Side::Buy,'1',99);
    text_file(t.path/"CASH_Orders_20240410_01.txt",{record});text_file(t.path/"CASH_Orders_20240410_02.txt",{record});
    text_file(t.path/"CASH_Trades_20240410.txt",{trade_record(schema,1,101,1,2)});
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK_EQ(result.manifests[0].processing_status,ds::ProcessingStatus::Quarantined);
    CHECK(result.manifests[0].status_detail.find("duplicate")!=std::string::npos);
}
static void test_checksum_mismatch() {
    TempDir t("checksum");session(t.path,20240410);
    std::ofstream sidecar((t.path/"CASH_Orders_20240410.txt").string()+".sha256");sidecar<<std::string(64,'0')<<'\n';sidecar.close();
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK_EQ(result.manifests[0].processing_status,ds::ProcessingStatus::Quarantined);
    CHECK(result.manifests[0].status_detail.find("checksum mismatch")!=std::string::npos);
}
static void test_schema_versions() {
    TempDir t("schemas");session(t.path,20240410,0);session(t.path,20250616,100);
    const auto trimmed=nse::CmSchema::trimmed(20260518);const std::uint32_t trim_date=20260518;
    text_file(t.path/"CASH_Orders_20260518.txt",{
        order_record(trimmed,201,200,Side::Buy,'1',99),order_record(trimmed,202,201,Side::Sell,'1',101)});
    text_file(t.path/"CASH_Trades_20260518.txt",{trade_record(trimmed,0,202,201,202)});
    {std::ofstream marker(t.path/(std::to_string(trim_date)+".complete"));marker<<"synthetic\n";}
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK(result.manifests[0].record_schema_version!=result.manifests[1].record_schema_version);
    CHECK(result.manifests[2].record_schema_version.find("trim")!=std::string::npos);
    CHECK_EQ(result.statistics.sessions_completed,3U);
}
static void test_compressed_and_corrupt_streams() {
    TempDir good("gzip_good");session(good.path,20240410,0,true);
    const auto valid=ds::MultiSessionIngestor{}.ingest(good.path,good.path.string()+"_managed",qualified_options());
    CHECK_EQ(valid.statistics.sessions_completed,1U);
    TempDir bad("gzip_bad");session(bad.path,20240410);
    fs::remove(bad.path/"CASH_Orders_20240410.txt");
    {std::ofstream out(bad.path/"CASH_Orders_20240410.txt.gz",std::ios::binary);out<<"not-gzip";}
    const auto corrupt=ds::MultiSessionIngestor{}.ingest(bad.path,bad.path.string()+"_managed",qualified_options());
    CHECK_EQ(corrupt.statistics.sessions_quarantined,1U);
}
static void test_interruption_and_resume() {
    TempDir t("resume");session(t.path,20240410);const fs::path managed=t.path.string()+"_managed";
    auto interrupted=qualified_options();interrupted.interrupt_after_validated_files=1;
    const auto first=ds::MultiSessionIngestor{}.ingest(t.path,managed,interrupted);
    CHECK_EQ(first.manifests[0].processing_status,ds::ProcessingStatus::Interrupted);
    const auto resumed=ds::MultiSessionIngestor{}.ingest(t.path,managed,qualified_options());
    CHECK_EQ(resumed.statistics.sessions_completed,1U);CHECK_EQ(resumed.catalogue.size(),1U);
    const auto repeated=ds::MultiSessionIngestor{}.ingest(t.path,managed,qualified_options());
    CHECK_EQ(repeated.statistics.sessions_skipped,1U);
    const auto schema=nse::CmSchema::full_for_date(20240410);
    text_file(t.path/"CASH_Trades_20240410.txt",{trade_record(schema,10,102,1,2,100,1)});
    const auto incremental=ds::MultiSessionIngestor{}.ingest(t.path,managed,qualified_options());
    CHECK_EQ(incremental.statistics.sessions_completed,1U);CHECK_EQ(incremental.statistics.sessions_skipped,0U);
}
static void test_expected_session_gap() {
    TempDir t("gap");session(t.path,20240410);auto options=qualified_options();
    options.expected_trading_dates={20240410,20240411};
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",options);
    CHECK_EQ(result.catalogue[0].unexpected_session_gaps,1U);
    CHECK_EQ(result.catalogue[0].quality_status,ds::QualityStatus::Rejected);
}
static void test_incorrect_pairing() {
    TempDir t("pairing");const auto s1=nse::CmSchema::full_for_date(20240410),s2=nse::CmSchema::full_for_date(20240411);
    text_file(t.path/"CASH_Orders_20240410.txt",{order_record(s1,1,100,Side::Buy,'1',99)});
    text_file(t.path/"CASH_Trades_20240411.txt",{trade_record(s2,1,101,1,2)});
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK_EQ(result.statistics.sessions_quarantined,2U);
}
static void test_provenance_and_null_metadata() {
    TempDir t("provenance");session(t.path,20240410);auto options=qualified_options();options.license_identifier.reset();
    const auto managed=fs::path(t.path.string()+"_managed");const auto result=ds::MultiSessionIngestor{}.ingest(t.path,managed,options);
    CHECK_EQ(result.manifests[0].provider,"synthetic-test-provider");CHECK(!result.manifests[0].license_identifier);
    std::ifstream json(managed/"manifests"/"dataset_manifest.json");std::ostringstream content;content<<json.rdbuf();
    CHECK(content.str().find("\"license_identifier\": null")!=std::string::npos);
    CHECK(!result.manifests[0].files[0].checksum.actual.empty());
}
static void test_quality_rejection() {
    TempDir t("quality");session(t.path,20240410,0,false,true,true);
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK(result.catalogue[0].missing_order_references>0);
    CHECK_EQ(result.catalogue[0].quality_status,ds::QualityStatus::Rejected);
    CHECK(!result.catalogue[0].execution_evaluation_permitted);
}
static void test_catalogue_filters() {
    ds::CatalogueEntry a;a.instrument={"AAA","EQ"};a.trading_date=20240101;a.dataset_version="v1";
    a.quality_status=ds::QualityStatus::Qualified;a.execution_evaluation_permitted=true;
    ds::CatalogueEntry b=a;b.instrument.symbol="BBB";b.trading_date=20240102;b.quality_status=ds::QualityStatus::Partial;
    b.execution_evaluation_permitted=false;ds::DatasetCatalogue catalogue({a,b});
    ds::CatalogueFilter filter;filter.symbol="AAA";filter.require_execution_permission=true;
    CHECK_EQ(catalogue.filter(filter).size(),1U);filter.symbol.reset();CHECK_EQ(catalogue.filter(filter).size(),1U);
    filter.require_execution_permission=false;filter.quality_status=ds::QualityStatus::Partial;CHECK_EQ(catalogue.filter(filter).size(),1U);
}
struct Observer final:historical::IHypotheticalExecutionLayer {
    std::uint64_t calls{};void on_historical_observation(const nse::HistoricalEvent&,
        const historical::HistoricalSnapshot&)override{++calls;}
};
static void test_qualified_replay_and_immutability() {
    TempDir t("replay");session(t.path,20240410);const auto result=ds::MultiSessionIngestor{}.ingest(
        t.path,t.path.string()+"_managed",qualified_options());
    Observer observer;ds::CatalogueFilter filter;filter.symbol="TEST";
    const auto replay=ds::QualifiedReplayPipeline{}.replay(result.manifests,ds::DatasetCatalogue(result.catalogue),filter,&observer);
    CHECK_EQ(replay.instrument_sessions_replayed,1U);CHECK_EQ(replay.applied_events,3U);CHECK_EQ(observer.calls,3U);
    auto denied=result.catalogue;denied[0].execution_evaluation_permitted=false;Observer blocked;
    const auto none=ds::QualifiedReplayPipeline{}.replay(result.manifests,ds::DatasetCatalogue(denied),filter,&blocked);
    CHECK_EQ(none.instrument_sessions_replayed,0U);CHECK_EQ(blocked.calls,0U);
}
static std::string read_all(const fs::path& path){std::ifstream in(path);std::ostringstream out;out<<in.rdbuf();return out.str();}
static void test_deterministic_outputs() {
    TempDir t("deterministic");session(t.path,20240411,100);session(t.path,20240410,0);
    const fs::path a=t.path.string()+"_a",b=t.path.string()+"_b";
    const auto first=ds::MultiSessionIngestor{}.ingest(t.path,a,qualified_options());
    const auto second=ds::MultiSessionIngestor{}.ingest(t.path,b,qualified_options());
    CHECK_EQ(first.catalogue.size(),second.catalogue.size());
    CHECK_EQ(read_all(a/"quality"/"catalogue.csv"),read_all(b/"quality"/"catalogue.csv"));
}
static void test_actual_checksum_success() {
    TempDir t("checksum_ok");session(t.path,20240410);const auto order=t.path/"CASH_Orders_20240410.txt";
    {std::ofstream sidecar(order.string()+".sha256");sidecar<<nse::sha256_file(order)<<'\n';}
    const auto result=ds::MultiSessionIngestor{}.ingest(t.path,t.path.string()+"_managed",qualified_options());
    CHECK_EQ(result.statistics.sessions_completed,1U);
    const auto found=std::find_if(result.manifests[0].files.begin(),result.manifests[0].files.end(),
        [](const auto& file){return file.kind==nse::RecordKind::Order;});
    CHECK(found!=result.manifests[0].files.end());CHECK(found->checksum.expected.has_value());
}

int main(){const std::vector<std::pair<const char*,std::function<void()>>> tests={
 {"multi-day boundaries",test_multiday_and_session_boundaries},{"missing companion",test_missing_companion_quarantine},
 {"unidentified date",test_unidentified_date_quarantine},
 {"duplicate files",test_duplicate_files},{"checksum mismatch",test_checksum_mismatch},
 {"schema versions",test_schema_versions},{"compressed corruption",test_compressed_and_corrupt_streams},
 {"interrupt resume",test_interruption_and_resume},{"missing sessions",test_expected_session_gap},
 {"incorrect pairing",test_incorrect_pairing},{"provenance null metadata",test_provenance_and_null_metadata},
 {"quality rejection",test_quality_rejection},{"catalogue filters",test_catalogue_filters},
 {"qualified immutable replay",test_qualified_replay_and_immutability},{"deterministic output",test_deterministic_outputs},
 {"checksum success",test_actual_checksum_success}};
 for(const auto& [name,test]:tests)try{test();std::cout<<"PASS: "<<name<<'\n';}
 catch(const std::exception& error){++failures;std::cerr<<"FAIL: "<<name<<" -- "<<error.what()<<'\n';}
 std::cout<<"NSE A3.2 tests: "<<tests.size()<<", failures: "<<failures<<'\n';return failures?1:0;}
