#include "dataset/catalogue.hpp"
#include <iostream>

using namespace hft;
namespace fs=std::filesystem;

namespace {
struct Args {
    fs::path input,managed,export_root;
    dataset::IngestionOptions options;
    bool replay_qualified{};
    dataset::CatalogueFilter replay_filter;
};
Args parse(int argc,char** argv) {
    Args out;out.export_root=".";
    for(int i=1;i<argc;++i){const std::string arg=argv[i];
        auto value=[&](){if(++i>=argc)throw std::invalid_argument("missing value after "+arg);return std::string(argv[i]);};
        if(arg=="--input")out.input=value();else if(arg=="--managed-root")out.managed=value();
        else if(arg=="--export-root")out.export_root=value();
        else if(arg=="--default-date")out.options.default_trading_date=static_cast<std::uint32_t>(std::stoul(value()));
        else if(arg=="--expected-date")out.options.expected_trading_dates.push_back(static_cast<std::uint32_t>(std::stoul(value())));
        else if(arg=="--provider")out.options.provider=value();else if(arg=="--product")out.options.data_product=value();
        else if(arg=="--license-id")out.options.license_identifier=value();
        else if(arg=="--provenance")out.options.source_provenance=value();
        else if(arg=="--replay-qualified")out.replay_qualified=true;
        else if(arg=="--symbol")out.replay_filter.symbol=value();
        else if(arg=="--series")out.replay_filter.series=value();
        else if(arg=="--date-from")out.replay_filter.date_from=static_cast<std::uint32_t>(std::stoul(value()));
        else if(arg=="--date-to")out.replay_filter.date_to=static_cast<std::uint32_t>(std::stoul(value()));
        else if(arg=="--schema")out.replay_filter.schema_version=value();
        else throw std::invalid_argument("unknown argument: "+arg);
    }
    if(out.input.empty()||out.managed.empty())throw std::invalid_argument("required: --input DIR --managed-root DIR");
    return out;
}
}

int main(int argc,char** argv) try {
    const auto args=parse(argc,argv);dataset::MultiSessionIngestor ingestor;
    const auto result=ingestor.ingest(args.input,args.managed,args.options);
    fs::create_directories(args.export_root);
    dataset::write_manifest_json(args.export_root/"NSE_A3_2_DATASET_MANIFEST.json",result.manifests);
    dataset::write_catalogue_json(args.export_root/"NSE_A3_2_DATA_CATALOGUE.json",result.catalogue);
    dataset::write_catalogue_csv(args.export_root/"NSE_A3_2_DATA_CATALOGUE.csv",result.catalogue);
    dataset::write_catalogue_markdown(args.export_root/"NSE_A3_2_DATA_CATALOGUE.md",result.catalogue);
    std::optional<dataset::QualifiedReplayResult> replay;
    if(args.replay_qualified)replay=dataset::QualifiedReplayPipeline{}.replay(
        result.manifests,dataset::DatasetCatalogue(result.catalogue),args.replay_filter);
    const long double seconds=static_cast<long double>(result.statistics.elapsed.count())/1'000'000'000.0L;
    std::cout<<"Discovered files: "<<result.statistics.discovered_files<<'\n'
             <<"Sessions: "<<result.statistics.sessions_discovered<<'\n'
             <<"Completed/skipped/quarantined: "<<result.statistics.sessions_completed<<'/'
             <<result.statistics.sessions_skipped<<'/'<<result.statistics.sessions_quarantined<<'\n'
             <<"Catalogue instrument-sessions: "<<result.catalogue.size()<<'\n'
             <<"Validated records: "<<result.statistics.records_validated<<'\n'
             <<"Records/second: "<<(seconds>0?result.statistics.records_validated/seconds:0)<<'\n'
             <<"Peak resident KiB: "<<result.statistics.peak_resident_kib<<'\n';
    if(replay)std::cout<<"Qualified instrument-sessions replayed: "<<replay->instrument_sessions_replayed<<'\n'
                       <<"Qualified applied events: "<<replay->applied_events<<'\n';
    return 0;
} catch(const std::exception& error) {
    std::cerr<<"Dataset catalogue failed: "<<error.what()<<'\n';return 1;
}
