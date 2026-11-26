#include "dataset/catalogue.hpp"
#include "execution/historical_execution.hpp"
#include "market_data/file_integrity.hpp"
#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <map>
#include <regex>
#include <set>
#include <sstream>
#include <tuple>
#include <unistd.h>
#include <zlib.h>

namespace hft::dataset {
namespace {

std::string lower(std::string value) {
    std::transform(value.begin(),value.end(),value.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));});
    return value;
}
std::string json_escape(std::string_view value) {
    std::string out;
    for(const char c:value) switch(c) {
      case '"':out+="\\\"";break;case '\\':out+="\\\\";break;
      case '\n':out+="\\n";break;case '\r':out+="\\r";break;case '\t':out+="\\t";break;
      default:out+=c;
    }
    return out;
}
std::string csv(std::string_view value) {
    std::string out="\"";for(const char c:value){if(c=='"')out+='"';out+=c;}return out+'"';
}
std::uint64_t resident_kib() {
    std::ifstream status("/proc/self/statm");std::uint64_t ignored=0,resident=0;
    if(!(status>>ignored>>resident))return 0;
    const long page=sysconf(_SC_PAGESIZE);
    return page>0?resident*static_cast<std::uint64_t>(page)/1024U:0;
}
bool plausible_date(std::uint32_t date) {
    const auto year=date/10000U,month=(date/100U)%100U,day=date%100U;
    return year>=1980U&&year<=2200U&&month>=1U&&month<=12U&&day>=1U&&day<=31U;
}
std::optional<std::uint32_t> filename_date(const std::filesystem::path& path) {
    const std::string name=path.filename().string();std::smatch match;
    if(std::regex_search(name,match,std::regex("(20[0-9]{6})"))) {
        const auto value=static_cast<std::uint32_t>(std::stoul(match[1].str()));
        if(plausible_date(value))return value;
    }
    if(std::regex_search(name,match,std::regex("([0-3][0-9])([01][0-9])(20[0-9]{2})"))) {
        const auto value=static_cast<std::uint32_t>(std::stoul(match[3].str()+match[2].str()+match[1].str()));
        if(plausible_date(value))return value;
    }
    return {};
}
std::optional<nse::RecordKind> file_kind(const std::filesystem::path& path) {
    const auto name=lower(path.filename().string());
    if(name.find("order")!=std::string::npos)return nse::RecordKind::Order;
    if(name.find("trade")!=std::string::npos)return nse::RecordKind::Trade;
    return {};
}
bool data_extension(const std::filesystem::path& path) {
    const auto name=lower(path.filename().string());
    return name.ends_with(".txt")||name.ends_with(".dat")||name.ends_with(".txt.gz")||name.ends_with(".dat.gz");
}
std::optional<std::string> sidecar_checksum(const std::filesystem::path& path,std::string& algorithm) {
    for(const auto& suffix:{std::string(".sha256"),std::string(".md5")}) {
        const std::filesystem::path sidecar=path.string()+suffix;
        if(!std::filesystem::exists(sidecar))continue;
        std::ifstream input(sidecar);std::string value;if(!(input>>value))throw std::runtime_error("empty checksum sidecar: "+sidecar.string());
        algorithm=suffix==".sha256"?"sha256":"md5";return lower(value);
    }
    return {};
}
std::size_t first_record_length(const std::filesystem::path& path) {
    std::string line;const auto name=lower(path.string());
    if(name.ends_with(".gz")) {
        gzFile file=gzopen(path.c_str(),"rb");if(!file)throw std::runtime_error("cannot open gzip input: "+path.string());
        std::array<char,4096> buffer{};char* got=gzgets(file,buffer.data(),static_cast<int>(buffer.size()));
        if(!got){int code=Z_OK;const char* message=gzerror(file,&code);gzclose(file);
            throw std::runtime_error("cannot read gzip input: "+std::string(message?message:"unknown"));}
        line=got;int code=Z_OK;(void)gzerror(file,&code);gzclose(file);
        if(code!=Z_OK&&code!=Z_STREAM_END)throw std::runtime_error("corrupt gzip stream: "+path.string());
    } else {std::ifstream input(path,std::ios::binary);if(!std::getline(input,line))throw std::runtime_error("empty data file: "+path.string());}
    if(!line.empty()&&line.back()=='\n')line.pop_back();
    if(!line.empty()&&line.back()=='\r')line.pop_back();
    return line.size();
}
nse::CmSchema detect_schema(std::uint32_t date,const std::filesystem::path& order_file) {
    const auto length=first_record_length(order_file);const auto full=nse::CmSchema::full_for_date(date);
    if(length==full.order_record_length)return full;
    const auto trimmed=nse::CmSchema::trimmed(date);
    if(length==trimmed.order_record_length)return trimmed;
    throw std::runtime_error("unsupported order record length "+std::to_string(length)+" for "+std::to_string(date));
}

struct SessionFiles {std::uint32_t date{};std::vector<std::filesystem::path> orders,trades;std::optional<bool> complete;};
struct ObservationCounts {std::uint64_t orders{},trades{},total{},blocked{},usable{};};
struct CountingObserver final:historical::IHypotheticalExecutionLayer {
    std::unordered_map<nse::InstrumentKey,ObservationCounts,nse::InstrumentKeyHash> counts;
    execution::HistoricalQualityGate gate;
    void on_historical_observation(const nse::HistoricalEvent& event,
                                   const historical::HistoricalSnapshot& book) override {
        auto& count=counts[event.instrument];++count.total;
        if(event.type==nse::HistoricalEventType::Execution)++count.trades;
        else if(event.type==nse::HistoricalEventType::OrderAdd||
                event.type==nse::HistoricalEventType::OrderModify||
                event.type==nse::HistoricalEventType::OrderCancel)++count.orders;
        if(gate.evaluate(event,book).tradable)++count.usable;else ++count.blocked;
    }
};

std::vector<std::filesystem::path> discover_files(const std::filesystem::path& root) {
    if(!std::filesystem::exists(root))throw std::runtime_error("input root does not exist: "+root.string());
    std::vector<std::filesystem::path> out;
    for(const auto& item:std::filesystem::recursive_directory_iterator(root))
        if(item.is_regular_file()&&data_extension(item.path())&&file_kind(item.path()))out.push_back(std::filesystem::absolute(item.path()));
    std::sort(out.begin(),out.end());return out;
}
std::map<std::string,std::string> read_checkpoint(const std::filesystem::path& path) {
    std::map<std::string,std::string> result;std::ifstream input(path);std::string line;
    while(std::getline(input,line)){const auto tab=line.find('\t');
        if(tab!=std::string::npos)result[line.substr(0,tab)]=line.substr(tab+1);}
    return result;
}
void append_checkpoint(const std::filesystem::path& path,const std::filesystem::path& source,
                       const std::string& digest) {
    std::ofstream out(path,std::ios::app);if(!out)throw std::runtime_error("cannot write ingestion checkpoint");
    out<<source.string()<<'\t'<<digest<<'\n';out.flush();if(!out)throw std::runtime_error("cannot flush ingestion checkpoint");
}
std::string join_anomalies(const CatalogueEntry& e) {
    std::vector<std::string> items;
    auto add=[&](std::uint64_t value,std::string_view name){if(value)items.push_back(std::string(name)+"="+std::to_string(value));};
    add(e.missing_order_references,"missing_refs");add(e.modification_anomalies,"modify_anomalies");
    add(e.cancellation_anomalies,"cancel_anomalies");add(e.quantity_reconciliation_failures,"quantity_failures");
    add(e.crossed_states,"crossed");add(e.locked_states,"locked");add(e.invalid_timestamps,"invalid_time");
    add(e.invalid_tick_events,"invalid_tick");add(e.unexpected_session_gaps,"session_gaps");
    if(!e.complete_session)items.emplace_back("session_completeness_unknown");
    else if(!*e.complete_session)items.emplace_back("incomplete_session");
    if(items.empty())return "none";
    std::string out;
    for(const auto& item:items){if(!out.empty())out+=';';out+=item;}return out;
}
void classify(CatalogueEntry& entry,const QualificationPolicy& policy) {
    const bool severe=entry.missing_order_references||entry.modification_anomalies||
        entry.cancellation_anomalies||entry.quantity_reconciliation_failures||
        entry.crossed_states||entry.invalid_timestamps||entry.invalid_tick_events||
        entry.unexpected_session_gaps;
    const bool confirmed_complete=entry.complete_session&&*entry.complete_session;
    if(entry.usable_observations==0||severe||entry.blocked_percentage>policy.maximum_partial_blocked_percentage) {
        entry.quality_status=QualityStatus::Rejected;entry.execution_evaluation_permitted=false;
        entry.supported_research_use="audit_only";
        entry.classification_reason=entry.usable_observations==0?"no_usable_intervals":
            severe?"integrity_anomaly":"blocked_percentage_above_partial_limit";
    } else if((!policy.require_confirmed_complete_session||confirmed_complete)&&
              entry.total_observations>=policy.minimum_qualified_observations&&
              entry.blocked_percentage<=policy.maximum_qualified_blocked_percentage&&entry.locked_states==0) {
        entry.quality_status=QualityStatus::Qualified;entry.execution_evaluation_permitted=true;
        entry.supported_research_use="descriptive_microstructure_and_quality_gated_execution";
        entry.classification_reason="meets_configured_integrity_and_coverage_policy";
    } else {
        entry.quality_status=QualityStatus::Partial;entry.execution_evaluation_permitted=false;
        entry.supported_research_use="limited_descriptive_research_only";
        entry.classification_reason=!confirmed_complete&&policy.require_confirmed_complete_session
            ?"session_completeness_not_confirmed":"coverage_or_blocked_percentage_below_qualified_standard";
    }
    entry.major_anomalies=join_anomalies(entry);
}
CatalogueEntry make_entry(const std::string& session_id,std::uint32_t date,const std::string& schema,
                          const nse::InstrumentKey& instrument,const ObservationCounts& observed,
                          const historical::QualityReport& report,std::optional<bool> complete,
                          const QualificationPolicy& policy) {
    CatalogueEntry e;e.session_id=session_id;e.instrument=instrument;e.trading_date=date;e.dataset_version=schema;
    e.order_records=observed.orders;e.trade_records=observed.trades;e.total_observations=observed.total;
    e.blocked_observations=observed.blocked;e.usable_observations=observed.usable;
    e.blocked_percentage=observed.total?100.0L*observed.blocked/observed.total:100.0L;e.complete_session=complete;
    auto count=[&](historical::QualityIssueCode code){return report.count(instrument,code);};
    e.missing_order_references=count(historical::QualityIssueCode::MissingBuyOrderForTrade)+
        count(historical::QualityIssueCode::MissingSellOrderForTrade)+count(historical::QualityIssueCode::DuplicateOrder);
    e.modification_anomalies=count(historical::QualityIssueCode::MissingOrderForModify);
    e.cancellation_anomalies=count(historical::QualityIssueCode::MissingOrderForCancel);
    e.quantity_reconciliation_failures=count(historical::QualityIssueCode::ExecutionExceedsOrder)+
        count(historical::QualityIssueCode::NegativeQuantity);
    e.crossed_states=count(historical::QualityIssueCode::CrossedBook);e.locked_states=count(historical::QualityIssueCode::LockedBook);
    e.invalid_timestamps=count(historical::QualityIssueCode::TimestampRegression);
    e.invalid_tick_events=count(historical::QualityIssueCode::TickSizeViolation);
    classify(e,policy);return e;
}

void atomic_text(const std::filesystem::path& path,const std::string& content) {
    std::filesystem::create_directories(path.parent_path());const auto temporary=path.string()+".tmp";
    {std::ofstream out(temporary,std::ios::binary);if(!out)throw std::runtime_error("cannot write "+temporary);
     out<<content;out.flush();if(!out)throw std::runtime_error("cannot flush "+temporary);}
    std::filesystem::rename(temporary,path);
}

} // namespace

std::string_view processing_status_name(ProcessingStatus value) noexcept {
    switch(value){case ProcessingStatus::Discovered:return "discovered";case ProcessingStatus::Processing:return "processing";
    case ProcessingStatus::Complete:return "complete";case ProcessingStatus::Skipped:return "skipped";
    case ProcessingStatus::Quarantined:return "quarantined";case ProcessingStatus::Failed:return "failed";
    case ProcessingStatus::Interrupted:return "interrupted";}return "unknown";
}
std::string_view quality_status_name(QualityStatus value) noexcept {
    switch(value){case QualityStatus::Qualified:return "QUALIFIED";case QualityStatus::Partial:return "PARTIAL";
    case QualityStatus::Rejected:return "REJECTED";case QualityStatus::Unknown:return "UNKNOWN";}return "UNKNOWN";
}

std::vector<CatalogueEntry> DatasetCatalogue::filter(const CatalogueFilter& filter) const {
    std::vector<CatalogueEntry> result;
    for(const auto& entry:entries_) {
        if(filter.symbol&&entry.instrument.symbol!=*filter.symbol)continue;
        if(filter.series&&entry.instrument.series!=*filter.series)continue;
        if(filter.date_from&&entry.trading_date<*filter.date_from)continue;
        if(filter.date_to&&entry.trading_date>*filter.date_to)continue;
        if(filter.schema_version&&entry.dataset_version!=*filter.schema_version)continue;
        if(filter.quality_status&&entry.quality_status!=*filter.quality_status)continue;
        if(filter.require_execution_permission&&!entry.execution_evaluation_permitted)continue;
        result.push_back(entry);
    }
    return result;
}

IngestionResult MultiSessionIngestor::ingest(const std::filesystem::path& input_root,
                                              const std::filesystem::path& managed_root,
                                              IngestionOptions options) const {
    const auto started=std::chrono::steady_clock::now();IngestionResult result;
    for(const auto& name:{"raw","manifests","normalized","quality","quarantine"})
        std::filesystem::create_directories(managed_root/name);
    const auto files=discover_files(input_root);result.statistics.discovered_files=files.size();
    std::map<std::uint32_t,SessionFiles> grouped;
    for(const auto& path:files) {
        auto date=filename_date(path);if(!date)date=options.default_trading_date;
        if(!date) {
            SessionManifest unresolved;unresolved.session_id="UNASSIGNED-"+path.filename().string();
            unresolved.provider=options.provider;unresolved.data_product=options.data_product;
            unresolved.license_identifier=options.license_identifier;unresolved.source_provenance=options.source_provenance;
            unresolved.processing_status=ProcessingStatus::Quarantined;
            unresolved.data_quality_status=QualityStatus::Rejected;
            unresolved.status_detail="trading date cannot be identified from filename and no default was supplied";
            try {ManifestFile file;file.kind=*file_kind(path);file.path=path;file.size_bytes=std::filesystem::file_size(path);
                file.checksum.algorithm="sha256";file.checksum.actual=nse::sha256_file(path);unresolved.files.push_back(std::move(file));}
            catch(...) {/* primary identification error is retained */}
            ++result.statistics.sessions_quarantined;result.manifests.push_back(unresolved);
            std::ostringstream marker;marker<<"{\n  \"session_id\": \""<<json_escape(unresolved.session_id)
                <<"\",\n  \"reason\": \""<<json_escape(unresolved.status_detail)<<"\"\n}\n";
            atomic_text(managed_root/"quarantine"/("UNASSIGNED-"+path.filename().string()+".json"),marker.str());
            continue;
        }
        auto& session=grouped[*date];session.date=*date;
        if(*file_kind(path)==nse::RecordKind::Order)session.orders.push_back(path);else session.trades.push_back(path);
    }
    for(auto& [date,session]:grouped) {
        std::sort(session.orders.begin(),session.orders.end());std::sort(session.trades.begin(),session.trades.end());
        const auto marker_a=input_root/(std::to_string(date)+".complete");
        const auto marker_b=input_root/("session_"+std::to_string(date)+".complete");
        if(std::filesystem::exists(marker_a)||std::filesystem::exists(marker_b))session.complete=true;
    }
    result.statistics.sessions_discovered=grouped.size();
    const auto checkpoint_path=managed_root/"manifests"/"ingestion_checkpoint.tsv";
    auto checkpoint=read_checkpoint(checkpoint_path);std::set<std::string> global_digests;
    std::size_t newly_validated=0;
    for(const auto& [date,session]:grouped) {
        SessionManifest manifest;manifest.session_id="CM-"+std::to_string(date);manifest.provider=options.provider;
        manifest.data_product=options.data_product;manifest.license_identifier=options.license_identifier;
        manifest.source_provenance=options.source_provenance;manifest.trading_date=date;manifest.complete_session=session.complete;
        manifest.processing_status=ProcessingStatus::Processing;
        try {
            if(session.orders.empty()||session.trades.empty())throw std::runtime_error("missing required order or trade companion file");
            const auto schema=detect_schema(date,session.orders.front());manifest.record_schema_version=schema.label();
            bool all_checkpointed=true;
            for(const auto kind:{nse::RecordKind::Order,nse::RecordKind::Trade}) {
                const auto& paths=kind==nse::RecordKind::Order?session.orders:session.trades;
                std::set<std::string> same_kind_digests;
                for(const auto& path:paths) {
                    ManifestFile file;file.kind=kind;file.path=path;file.size_bytes=std::filesystem::file_size(path);
                    std::string expected_algorithm;file.checksum.expected=sidecar_checksum(path,expected_algorithm);
                    file.checksum.algorithm=file.checksum.expected?expected_algorithm:"sha256";
                    file.checksum.actual=file.checksum.algorithm=="md5"?nse::md5_file(path):nse::sha256_file(path);
                    if(file.checksum.expected&&lower(*file.checksum.expected)!=file.checksum.actual)
                        throw std::runtime_error("checksum mismatch: "+path.string());
                    if(!same_kind_digests.insert(file.checksum.actual).second)
                        throw std::runtime_error("duplicate file content in session: "+path.string());
                    if(global_digests.contains(file.checksum.actual))
                        throw std::runtime_error("duplicate file content across sessions: "+path.string());
                    global_digests.insert(file.checksum.actual);
                    const auto prior=checkpoint.find(path.string());
                    if(prior==checkpoint.end()||prior->second!=file.checksum.actual) {
                        all_checkpointed=false;append_checkpoint(checkpoint_path,path,file.checksum.actual);
                        checkpoint[path.string()]=file.checksum.actual;++newly_validated;
                    }
                    nse::NseFileEventStream stream(path,kind,nse::CmRecordParser(schema));
                    while(stream.next())++result.statistics.records_validated;
                    file.record_count=stream.records_read();manifest.files.push_back(std::move(file));
                    if(options.interrupt_after_validated_files&&newly_validated>=*options.interrupt_after_validated_files) {
                        manifest.processing_status=ProcessingStatus::Interrupted;
                        manifest.status_detail="ingestion interrupted after durable file checkpoint";
                        result.manifests.push_back(manifest);result.statistics.elapsed=std::chrono::steady_clock::now()-started;
                        result.statistics.peak_resident_kib=resident_kib();
                        write_manifest_json(managed_root/"manifests"/"dataset_manifest.json",result.manifests);return result;
                    }
                }
            }
            std::vector<std::unique_ptr<nse::NseFileEventStream>> order_storage,trade_storage;
            std::vector<nse::NseFileEventStream*> order_streams,trade_streams;
            for(std::size_t i=0;i<session.orders.size();++i){order_storage.push_back(std::make_unique<nse::NseFileEventStream>(
                session.orders[i],nse::RecordKind::Order,nse::CmRecordParser(schema),static_cast<std::uint32_t>(i+1)));
                order_streams.push_back(order_storage.back().get());}
            for(std::size_t i=0;i<session.trades.size();++i){trade_storage.push_back(std::make_unique<nse::NseFileEventStream>(
                session.trades[i],nse::RecordKind::Trade,nse::CmRecordParser(schema),static_cast<std::uint32_t>(i+1)));
                trade_streams.push_back(trade_storage.back().get());}
            historical::HistoricalMarketBook book;historical::QualityReport quality;quality.issue_retention_limit=1'000;
            CountingObserver observer;historical::HistoricalReplayEngine replay;
            (void)replay.replay(order_streams,trade_streams,book,quality,nullptr,&observer);
            bool any_partial=false,any_rejected=false;
            for(const auto& [instrument,counts]:observer.counts) {
                auto entry=make_entry(manifest.session_id,date,schema.label(),instrument,counts,quality,
                                      session.complete,options.qualification);
                any_partial|=entry.quality_status==QualityStatus::Partial;
                any_rejected|=entry.quality_status==QualityStatus::Rejected;
                result.catalogue.push_back(std::move(entry));
            }
            manifest.data_quality_status=any_rejected&&!any_partial?QualityStatus::Rejected:
                (any_partial||any_rejected?QualityStatus::Partial:QualityStatus::Qualified);
            manifest.processing_status=all_checkpointed?ProcessingStatus::Skipped:ProcessingStatus::Complete;
            manifest.status_detail=all_checkpointed?"file validation resumed from durable checkpoint; quality replayed":"validated and catalogued";
            if(all_checkpointed)++result.statistics.sessions_skipped;else ++result.statistics.sessions_completed;
        } catch(const std::exception& error) {
            if(manifest.files.empty()) {
                for(const auto kind:{nse::RecordKind::Order,nse::RecordKind::Trade}) {
                    const auto& paths=kind==nse::RecordKind::Order?session.orders:session.trades;
                    for(const auto& path:paths) try {
                        ManifestFile file;file.kind=kind;file.path=path;
                        file.size_bytes=std::filesystem::file_size(path);std::string algorithm;
                        file.checksum.expected=sidecar_checksum(path,algorithm);
                        file.checksum.algorithm=file.checksum.expected?algorithm:"sha256";
                        file.checksum.actual=file.checksum.algorithm=="md5"?nse::md5_file(path):nse::sha256_file(path);
                        manifest.files.push_back(std::move(file));
                    } catch(...) { /* primary quarantine reason is retained */ }
                }
            }
            manifest.processing_status=ProcessingStatus::Quarantined;manifest.data_quality_status=QualityStatus::Rejected;
            manifest.status_detail=error.what();++result.statistics.sessions_quarantined;
            std::ostringstream marker;marker<<"{\n  \"session_id\": \""<<json_escape(manifest.session_id)
                <<"\",\n  \"reason\": \""<<json_escape(error.what())<<"\"\n}\n";
            atomic_text(managed_root/"quarantine"/(manifest.session_id+".json"),marker.str());
        }
        result.manifests.push_back(std::move(manifest));
        result.statistics.peak_resident_kib=std::max(result.statistics.peak_resident_kib,resident_kib());
    }
    std::uint64_t missing_expected=0;
    for(const auto expected:options.expected_trading_dates)if(!grouped.contains(expected))++missing_expected;
    if(missing_expected)for(auto& entry:result.catalogue) {
        entry.unexpected_session_gaps=missing_expected;classify(entry,options.qualification);
    }
    if(missing_expected)for(auto& manifest:result.manifests) {
        if(manifest.processing_status==ProcessingStatus::Quarantined||
           manifest.processing_status==ProcessingStatus::Interrupted)continue;
        manifest.data_quality_status=QualityStatus::Rejected;
        manifest.status_detail+="; caller-supplied expected trading dates are missing";
    }
    std::sort(result.catalogue.begin(),result.catalogue.end(),[](const auto& a,const auto& b){
        return std::tie(a.trading_date,a.instrument.symbol,a.instrument.series)<
               std::tie(b.trading_date,b.instrument.symbol,b.instrument.series);});
    result.statistics.elapsed=std::chrono::steady_clock::now()-started;
    result.statistics.peak_resident_kib=std::max(result.statistics.peak_resident_kib,resident_kib());
    write_manifest_json(managed_root/"manifests"/"dataset_manifest.json",result.manifests);
    write_catalogue_json(managed_root/"quality"/"catalogue.json",result.catalogue);
    write_catalogue_csv(managed_root/"quality"/"catalogue.csv",result.catalogue);
    write_catalogue_markdown(managed_root/"quality"/"catalogue.md",result.catalogue);return result;
}

QualifiedReplayResult QualifiedReplayPipeline::replay(
    const std::vector<SessionManifest>& manifests,const DatasetCatalogue& catalogue,
    const CatalogueFilter& requested,historical::IHypotheticalExecutionLayer* observer) const {
    CatalogueFilter permitted=requested;permitted.require_execution_permission=true;
    const auto selected=catalogue.filter(permitted);QualifiedReplayResult result;
    for(const auto& entry:selected) {
        const auto manifest=std::find_if(manifests.begin(),manifests.end(),[&](const auto& value){
            return value.session_id==entry.session_id&&value.trading_date==entry.trading_date&&
                (value.processing_status==ProcessingStatus::Complete||value.processing_status==ProcessingStatus::Skipped);});
        if(manifest==manifests.end())throw std::runtime_error("catalogue entry has no replayable manifest: "+entry.session_id);
        std::vector<std::filesystem::path> order_paths,trade_paths;
        for(const auto& file:manifest->files)(file.kind==nse::RecordKind::Order?order_paths:trade_paths).push_back(file.path);
        if(order_paths.empty()||trade_paths.empty())throw std::runtime_error("replayable manifest lacks companion files");
        const auto schema=detect_schema(entry.trading_date,order_paths.front());
        std::vector<std::unique_ptr<nse::NseFileEventStream>> order_storage,trade_storage;
        std::vector<nse::NseFileEventStream*> order_streams,trade_streams;
        for(std::size_t i=0;i<order_paths.size();++i){order_storage.push_back(std::make_unique<nse::NseFileEventStream>(
            order_paths[i],nse::RecordKind::Order,nse::CmRecordParser(schema),static_cast<std::uint32_t>(i+1)));
            order_streams.push_back(order_storage.back().get());}
        for(std::size_t i=0;i<trade_paths.size();++i){trade_storage.push_back(std::make_unique<nse::NseFileEventStream>(
            trade_paths[i],nse::RecordKind::Trade,nse::CmRecordParser(schema),static_cast<std::uint32_t>(i+1)));
            trade_streams.push_back(trade_storage.back().get());}
        historical::HistoricalMarketBook book;historical::QualityReport quality;quality.issue_retention_limit=100;
        historical::HistoricalReplayEngine engine({entry.instrument,true,5});
        const auto stats=engine.replay(order_streams,trade_streams,book,quality,nullptr,observer);
        ++result.instrument_sessions_replayed;result.applied_events+=stats.applied_events;
        result.parsed_records+=stats.parsed_order_records+stats.parsed_trade_records;
    }
    return result;
}

void write_manifest_json(const std::filesystem::path& path,const std::vector<SessionManifest>& manifests) {
    std::ostringstream out;out<<"{\n  \"manifest_version\": \"nse-dataset-manifest-v1\",\n  \"sessions\": [\n";
    for(std::size_t i=0;i<manifests.size();++i){const auto& m=manifests[i];if(i)out<<",\n";
        out<<"    {\n      \"session_id\": \""<<json_escape(m.session_id)<<"\",\n"
           <<"      \"provider\": \""<<json_escape(m.provider)<<"\",\n"
           <<"      \"data_product\": \""<<json_escape(m.data_product)<<"\",\n"
           <<"      \"license_identifier\": ";if(m.license_identifier)out<<'"'<<json_escape(*m.license_identifier)<<'"';else out<<"null";
        out<<",\n      \"source_provenance\": ";if(m.source_provenance)out<<'"'<<json_escape(*m.source_provenance)<<'"';else out<<"null";
        out<<",\n      \"trading_date\": "<<m.trading_date<<",\n      \"market_segment\": \""<<m.market_segment
           <<"\",\n      \"symbol\": ";if(m.symbol)out<<'"'<<json_escape(*m.symbol)<<'"';else out<<"null";
        out<<",\n      \"series\": ";if(m.series)out<<'"'<<json_escape(*m.series)<<'"';else out<<"null";
        out<<",\n      \"record_schema_version\": \""<<json_escape(m.record_schema_version)<<"\",\n"
           <<"      \"processing_status\": \""<<processing_status_name(m.processing_status)<<"\",\n"
           <<"      \"data_quality_status\": \""<<quality_status_name(m.data_quality_status)<<"\",\n"
           <<"      \"complete_session\": ";if(m.complete_session)out<<(*m.complete_session?"true":"false");else out<<"null";
        out<<",\n      \"status_detail\": \""<<json_escape(m.status_detail)<<"\",\n      \"files\": [";
        for(std::size_t j=0;j<m.files.size();++j){const auto& f=m.files[j];if(j)out<<',';out<<"\n        {\"kind\": \""
            <<(f.kind==nse::RecordKind::Order?"order":"trade")<<"\", \"path\": \""<<json_escape(f.path.string())
            <<"\", \"size_bytes\": "<<f.size_bytes<<", \"checksum_algorithm\": \""<<f.checksum.algorithm
            <<"\", \"expected_checksum\": ";if(f.checksum.expected)out<<'"'<<*f.checksum.expected<<'"';else out<<"null";
            out<<", \"actual_checksum\": \""<<f.checksum.actual<<"\", \"record_count\": "<<f.record_count<<'}';}
        out<<"\n      ]\n    }";}
    out<<"\n  ]\n}\n";atomic_text(path,out.str());
}

void write_catalogue_json(const std::filesystem::path& path,const std::vector<CatalogueEntry>& entries) {
    std::ostringstream out;out<<std::setprecision(15)<<"{\n  \"catalogue_version\": \"nse-research-catalogue-v1\",\n  \"entries\": [\n";
    for(std::size_t i=0;i<entries.size();++i){const auto& e=entries[i];if(i)out<<",\n";out<<"    {\"session_id\": \""
      <<json_escape(e.session_id)<<"\", \"symbol\": \""<<json_escape(e.instrument.symbol)<<"\", \"series\": \""
      <<json_escape(e.instrument.series)<<"\", \"trading_date\": "<<e.trading_date<<", \"dataset_version\": \""
      <<json_escape(e.dataset_version)<<"\", \"reconstruction_status\": \""<<json_escape(e.reconstruction_status)
      <<"\", \"quality_status\": \""<<quality_status_name(e.quality_status)
      <<"\", \"order_records\": "<<e.order_records<<", \"trade_records\": "<<e.trade_records
      <<", \"missing_order_references\": "<<e.missing_order_references
      <<", \"modification_anomalies\": "<<e.modification_anomalies
      <<", \"cancellation_anomalies\": "<<e.cancellation_anomalies
      <<", \"quantity_reconciliation_failures\": "<<e.quantity_reconciliation_failures
      <<", \"crossed_states\": "<<e.crossed_states<<", \"locked_states\": "<<e.locked_states
      <<", \"invalid_timestamps\": "<<e.invalid_timestamps<<", \"invalid_tick_events\": "<<e.invalid_tick_events
      <<", \"unexpected_session_gaps\": "<<e.unexpected_session_gaps<<", \"complete_session\": ";
      if(e.complete_session)out<<(*e.complete_session?"true":"false");else out<<"null";
      out<<", \"total_observations\": "<<e.total_observations<<", \"blocked_observations\": "<<e.blocked_observations
      <<", \"usable_observations\": "<<e.usable_observations<<", \"blocked_percentage\": "<<e.blocked_percentage
      <<", \"major_anomalies\": \""<<json_escape(e.major_anomalies)<<"\", \"supported_research_use\": \""
      <<json_escape(e.supported_research_use)<<"\", \"execution_evaluation_permitted\": "
      <<(e.execution_evaluation_permitted?"true":"false")<<", \"classification_reason\": \""
      <<json_escape(e.classification_reason)<<"\"}";}
    out<<"\n  ]\n}\n";atomic_text(path,out.str());
}

void write_catalogue_csv(const std::filesystem::path& path,const std::vector<CatalogueEntry>& entries) {
    std::filesystem::create_directories(path.parent_path());std::ofstream out(path);if(!out)throw std::runtime_error("cannot write catalogue CSV");
    out<<"session_id,symbol,series,trading_date,dataset_version,reconstruction_status,quality_status,order_records,trade_records,missing_order_references,modification_anomalies,cancellation_anomalies,quantity_reconciliation_failures,crossed_states,locked_states,invalid_timestamps,invalid_tick_events,unexpected_session_gaps,complete_session,total_observations,blocked_observations,usable_observations,blocked_percentage,major_anomalies,supported_research_use,execution_evaluation_permitted,classification_reason\n"<<std::setprecision(15);
    for(const auto& e:entries)out<<csv(e.session_id)<<','<<csv(e.instrument.symbol)<<','<<csv(e.instrument.series)<<','
      <<e.trading_date<<','<<csv(e.dataset_version)<<','<<csv(e.reconstruction_status)<<','
      <<quality_status_name(e.quality_status)<<','<<e.order_records<<','
      <<e.trade_records<<','<<e.missing_order_references<<','<<e.modification_anomalies<<','<<e.cancellation_anomalies<<','
      <<e.quantity_reconciliation_failures<<','<<e.crossed_states<<','<<e.locked_states<<','<<e.invalid_timestamps<<','
      <<e.invalid_tick_events<<','<<e.unexpected_session_gaps<<','<<(e.complete_session?(*e.complete_session?"true":"false"):"unknown")
      <<','<<e.total_observations<<','<<e.blocked_observations<<','<<e.usable_observations<<','<<e.blocked_percentage<<','
      <<csv(e.major_anomalies)<<','<<csv(e.supported_research_use)<<','<<(e.execution_evaluation_permitted?"true":"false")
      <<','<<csv(e.classification_reason)<<'\n';
}

void write_catalogue_markdown(const std::filesystem::path& path,const std::vector<CatalogueEntry>& entries) {
    std::ostringstream out;out<<"# NSE Research Dataset Catalogue\n\nGenerated from validated manifests. Unknown metadata remains unknown.\n\n"
      <<"| Date | Symbol | Series | Schema | Status | Usable / Total | Blocked | Execution | Major anomalies |\n"
      <<"|---:|---|---|---|---|---:|---:|---|---|\n"<<std::setprecision(5);
    for(const auto& e:entries)out<<'|'<<e.trading_date<<'|'<<e.instrument.symbol<<'|'<<e.instrument.series<<'|'
      <<e.dataset_version<<'|'<<quality_status_name(e.quality_status)<<'|'<<e.usable_observations<<" / "<<e.total_observations
      <<'|'<<e.blocked_percentage<<"%|"<<(e.execution_evaluation_permitted?"permitted":"not permitted")<<'|'
      <<e.major_anomalies<<"|\n";atomic_text(path,out.str());
}

} // namespace hft::dataset
