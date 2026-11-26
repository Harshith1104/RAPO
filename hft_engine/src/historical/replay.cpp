#include "historical/replay.hpp"
#include <algorithm>
#include <fstream>
#include <unistd.h>

namespace hft::historical {
namespace {

long double seconds(std::chrono::nanoseconds value) {
    return static_cast<long double>(value.count())/1'000'000'000.0L;
}

std::uint64_t resident_kib() {
    std::ifstream status("/proc/self/statm"); std::uint64_t virtual_pages=0,resident_pages=0;
    if(!(status>>virtual_pages>>resident_pages)) return 0;
    const long page_size=sysconf(_SC_PAGESIZE); if(page_size<=0) return 0;
    return resident_pages*static_cast<std::uint64_t>(page_size)/1024U;
}

} // namespace

long double ReplayStatistics::parsed_records_per_second() const {
    const auto duration=seconds(elapsed); return duration>0?(parsed_order_records+parsed_trade_records)/duration:0;
}
long double ReplayStatistics::applied_events_per_second() const {
    const auto duration=seconds(elapsed); return duration>0?applied_events/duration:0;
}
long double ReplayStatistics::average_book_update_nanoseconds() const {
    return applied_events?static_cast<long double>(book_update_time.count())/applied_events:0;
}

ReplayStatistics HistoricalReplayEngine::replay(nse::NseFileEventStream& orders,nse::NseFileEventStream& trades,
                                                 HistoricalMarketBook& book,QualityReport& report,
                                                 microstructure::AnalyticsCollector* analytics,
                                                 IHypotheticalExecutionLayer* hypothetical) const {
    return replay(std::vector<nse::NseFileEventStream*>{&orders},
                  std::vector<nse::NseFileEventStream*>{&trades},book,report,analytics,hypothetical);
}

ReplayStatistics HistoricalReplayEngine::replay(
    const std::vector<nse::NseFileEventStream*>& order_streams,
    const std::vector<nse::NseFileEventStream*>& trade_streams,
    HistoricalMarketBook& book,QualityReport& report,
    microstructure::AnalyticsCollector* analytics,
    IHypotheticalExecutionLayer* hypothetical) const {
    if(order_streams.empty()||trade_streams.empty())
        throw std::invalid_argument("historical replay requires order and trade streams");
    ReplayStatistics stats; const auto started=std::chrono::steady_clock::now();
    stats.peak_resident_kib=resident_kib(); std::uint64_t processed=0;
    struct StreamState { nse::NseFileEventStream* stream{}; bool order{};
                         std::optional<nse::HistoricalEvent> next; };
    std::vector<StreamState> streams; streams.reserve(order_streams.size()+trade_streams.size());
    for(auto* stream:order_streams) streams.push_back({stream,true,stream->next()});
    for(auto* stream:trade_streams) streams.push_back({stream,false,stream->next()});
    while(true) {
        std::optional<std::size_t> selected_stream;
        for(std::size_t i=0;i<streams.size();++i) {
            if(!streams[i].next) continue;
            if(!selected_stream) {selected_stream=i;continue;}
            const auto& candidate=*streams[i].next; const auto& current=*streams[*selected_stream].next;
            if(candidate.raw_jiffies<current.raw_jiffies) selected_stream=i;
            else if(candidate.raw_jiffies==current.raw_jiffies) {
                const bool preferred=options_.orders_before_trades_on_tie
                    ?(streams[i].order&&!streams[*selected_stream].order)
                    :(!streams[i].order&&streams[*selected_stream].order);
                if(preferred||(streams[i].order==streams[*selected_stream].order&&
                   candidate.source.stream_number<current.source.stream_number)) selected_stream=i;
            }
        }
        if(!selected_stream) break;
        const auto timestamp=streams[*selected_stream].next->raw_jiffies; std::size_t ties=0;
        for(auto& state:streams) if(state.next&&state.next->raw_jiffies==timestamp) ++ties;
        if(ties>1) {
            for(auto& state:streams) if(state.next&&state.next->raw_jiffies==timestamp)
                state.next->uncertain_sequence=true;
            ++stats.ambiguous_cross_source_ties;
        }
        nse::HistoricalEvent event=std::move(*streams[*selected_stream].next);
        streams[*selected_stream].next=streams[*selected_stream].stream->next();
        if((++processed&4095U)==0) stats.peak_resident_kib=std::max(stats.peak_resident_kib,resident_kib());
        const bool selected=!options_.instrument_filter||event.instrument==*options_.instrument_filter;
        if(!selected) { ++stats.filtered_events; ++report.events_filtered; continue; }
        const auto update_started=std::chrono::steady_clock::now();
        book.apply(event,report);
        stats.book_update_time+=std::chrono::steady_clock::now()-update_started;
        const auto snapshot=book.snapshot(event.instrument,options_.snapshot_levels);
        if(analytics) analytics->observe(event,snapshot);
        if(hypothetical) hypothetical->on_historical_observation(event,snapshot);
        ++stats.applied_events;
    }
    for(auto* stream:order_streams) stats.parsed_order_records+=stream->records_read();
    for(auto* stream:trade_streams) stats.parsed_trade_records+=stream->records_read();
    stats.elapsed=std::chrono::steady_clock::now()-started;
    stats.peak_resident_kib=std::max(stats.peak_resident_kib,resident_kib());
    return stats;
}

} // namespace hft::historical
