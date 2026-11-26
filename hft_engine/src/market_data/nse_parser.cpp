#include "market_data/nse_parser.hpp"
#include <charconv>
#include <fstream>
#include <limits>
#include <sstream>
#include <zlib.h>

namespace hft::nse {
namespace {

std::string trim_spaces(std::string_view value) {
    const auto first=value.find_first_not_of(' ');
    if(first==std::string_view::npos) return {};
    const auto last=value.find_last_not_of(' ');
    return std::string(value.substr(first,last-first+1));
}

template<typename T>
T numeric(std::string_view value, std::string_view field) {
    if(value.empty()) throw std::invalid_argument(std::string(field)+" is empty");
    for(const char c:value) if(c<'0'||c>'9')
        throw std::invalid_argument(std::string(field)+" is not unsigned decimal");
    T result{}; const auto [ptr,ec]=std::from_chars(value.data(),value.data()+value.size(),result);
    if(ec!=std::errc{}||ptr!=value.data()+value.size())
        throw std::out_of_range(std::string(field)+" overflows");
    return result;
}

class Cursor {
public:
    explicit Cursor(std::string_view line):line_(line){}
    std::string_view take(std::size_t size, std::string_view field) {
        if(offset_+size>line_.size()) throw std::invalid_argument(std::string(field)+" is truncated");
        const auto value=line_.substr(offset_,size); offset_+=size; return value;
    }
    [[nodiscard]] std::size_t offset() const noexcept { return offset_; }
private:
    std::string_view line_; std::size_t offset_{};
};

MarketPhase phase(std::string_view value, bool closing_allowed) {
    if(value=="PO") return MarketPhase::PreOpen;
    if(value=="RM") return MarketPhase::Regular;
    if(value=="CA"&&closing_allowed) return MarketPhase::ClosingAuction;
    throw std::invalid_argument("invalid record indicator for selected schema");
}

TriStateFlag yes_no(std::string_view value, std::string_view field) {
    if(value=="Y") return TriStateFlag::Yes;
    if(value=="N") return TriStateFlag::No;
    throw std::invalid_argument(std::string("invalid ")+std::string(field));
}

HistoricalEventType activity(std::string_view value) {
    if(value=="1") return HistoricalEventType::OrderAdd;
    if(value=="3") return HistoricalEventType::OrderCancel;
    if(value=="4") return HistoricalEventType::OrderModify;
    throw std::invalid_argument("invalid order activity type");
}

Side side(std::string_view value) {
    if(value=="B") return Side::Buy;
    if(value=="S") return Side::Sell;
    throw std::invalid_argument("invalid buy/sell indicator");
}

std::uint8_t small_digit(std::string_view value, std::uint8_t maximum,
                         std::string_view field) {
    const auto parsed=numeric<unsigned>(value,field);
    if(parsed>maximum) throw std::invalid_argument(std::string(field)+" outside valid range");
    return static_cast<std::uint8_t>(parsed);
}

} // namespace

CmSchema CmSchema::full_for_date(std::uint32_t date, SpecVersion documentation) {
    if(date<19800101U) throw std::invalid_argument("invalid CM trading date");
    CmSchema out{documentation,DatasetVariant::Full,date};
    out.closing_auction_allowed=documentation==SpecVersion::V1_19&&date>=20260803U;
    if(date<20240701U) {
        out.order_record_length=87; out.trade_record_length=100;
        out.order_quantity_width=8; out.trade_quantity_width=8; out.trade_id_width=16;
    } else if(date==20250328U||date>=20250616U) {
        out.order_record_length=91; out.trade_record_length=103;
        out.order_quantity_width=10; out.trade_quantity_width=10; out.trade_id_width=17;
    } else {
        out.order_record_length=87; out.trade_record_length=101;
        out.order_quantity_width=8; out.trade_quantity_width=8; out.trade_id_width=17;
    }
    return out;
}

CmSchema CmSchema::trimmed(std::uint32_t date, SpecVersion version) {
    if(date<20260518U) throw std::invalid_argument("CM trimmed format was introduced 2026-05-18");
    if(version!=SpecVersion::V1_18&&version!=SpecVersion::V1_19)
        throw std::invalid_argument("trimmed CM requires specification 1.18 or 1.19");
    return {version,DatasetVariant::Trimmed,date,68,82,10,10,0,
            version==SpecVersion::V1_19};
}

std::string CmSchema::label() const {
    if(variant==DatasetVariant::Trimmed)
        return specification==SpecVersion::V1_19?"nse-cm-trim-v1.19":"nse-cm-trim-v1.18";
    if(trade_record_length==100) return "nse-cm-full-pre-v1.13";
    if(trade_record_length==101) return "nse-cm-full-v1.13";
    return specification==SpecVersion::V1_19?"nse-cm-full-v1.19-layout-103"
                                               :"nse-cm-full-v1.14-layout-103";
}

std::size_t InstrumentKeyHash::operator()(const InstrumentKey& key) const noexcept {
    const auto a=std::hash<std::string>{}(key.symbol);
    const auto b=std::hash<std::string>{}(key.series);
    return a^(b+0x9e3779b9U+(a<<6U)+(a>>2U));
}

std::int64_t unix_micros_from_jiffies(std::uint64_t jiffies) {
    // NSE v1.19 section 4 specifies 315,513,000 seconds between its jiffy epoch
    // and Unix UTC. __int128 prevents overflow before division.
    constexpr std::int64_t epoch_micros=315'513'000'000'000LL;
    const auto delta=static_cast<__int128>(jiffies)*1'000'000/65'536;
    const auto total=delta+epoch_micros;
    if(total>std::numeric_limits<std::int64_t>::max()) throw std::overflow_error("jiffy timestamp overflow");
    return static_cast<std::int64_t>(total);
}

std::string_view event_type_name(HistoricalEventType type) noexcept {
    switch(type) {
    case HistoricalEventType::OrderAdd:return "order_add";
    case HistoricalEventType::OrderModify:return "order_modify";
    case HistoricalEventType::OrderCancel:return "order_cancel";
    case HistoricalEventType::Execution:return "execution";
    case HistoricalEventType::MarketStatus:return "market_status";
    case HistoricalEventType::SessionBoundary:return "session_boundary";
    case HistoricalEventType::ReferenceData:return "reference_data";
    case HistoricalEventType::Unknown:return "unknown";
    }
    return "unknown";
}

std::string_view market_phase_name(MarketPhase value) noexcept {
    switch(value) {
    case MarketPhase::PreOpen:return "pre_open";
    case MarketPhase::Regular:return "regular";
    case MarketPhase::ClosingAuction:return "closing_auction";
    case MarketPhase::Unknown:return "unknown";
    }
    return "unknown";
}

ParseError::ParseError(std::string file,std::uint64_t record,std::string message)
    :std::runtime_error(file+":"+std::to_string(record)+": "+message),
     file_(std::move(file)),record_(record){}

HistoricalEvent CmRecordParser::parse(std::string_view record, RecordKind kind,
                                      const SourceLocation& source) const {
    const std::size_t expected=kind==RecordKind::Order?schema_.order_record_length
                                                       :schema_.trade_record_length;
    if(record.size()!=expected)
        throw ParseError(source.file,source.record_number,"record length "+
                         std::to_string(record.size())+"; expected "+std::to_string(expected));
    try {
        Cursor cursor(record); HistoricalEvent event;
        event.schema_version=schema_.label(); event.source=source;
        event.trading_date=schema_.trading_date; event.raw_record=std::string(record);
        event.phase=phase(cursor.take(2,"record indicator"),schema_.closing_auction_allowed);
        if(cursor.take(4,"segment")!="CASH") throw std::invalid_argument("segment is not CASH");
        if(kind==RecordKind::Order) {
            event.order_id=numeric<std::uint64_t>(cursor.take(16,"order number"),"order number");
            event.raw_jiffies=numeric<std::uint64_t>(cursor.take(14,"transaction time"),"transaction time");
            event.side=side(cursor.take(1,"side"));
            event.type=activity(cursor.take(1,"activity type"));
            event.instrument.symbol=trim_spaces(cursor.take(10,"symbol"));
            event.instrument.series=trim_spaces(cursor.take(2,"series"));
            if(schema_.variant==DatasetVariant::Trimmed) {
                event.original_quantity=numeric<Quantity>(cursor.take(10,"order quantity"),"order quantity");
                event.quantity=event.original_quantity;
                event.price_paise=numeric<Price>(cursor.take(8,"order price"),"order price");
            } else {
                event.disclosed_quantity=numeric<Quantity>(
                    cursor.take(schema_.order_quantity_width,"volume disclosed"),"volume disclosed");
                event.original_quantity=numeric<Quantity>(
                    cursor.take(schema_.order_quantity_width,"volume original"),"volume original");
                event.quantity=event.original_quantity;
                event.price_paise=numeric<Price>(cursor.take(8,"limit price"),"limit price");
                event.trigger_price_paise=numeric<Price>(cursor.take(8,"trigger price"),"trigger price");
                event.market_order=yes_no(cursor.take(1,"market order flag"),"market order flag");
                event.stop_loss=yes_no(cursor.take(1,"stop loss flag"),"stop loss flag");
                event.immediate_or_cancel=yes_no(cursor.take(1,"IOC flag"),"IOC flag");
                event.algo_indicator=small_digit(cursor.take(1,"algo indicator"),3,"algo indicator");
                const auto client=small_digit(cursor.take(1,"client identity"),3,"client identity");
                if(client<1) throw std::invalid_argument("client identity outside valid range");
                event.client_identity=client;
            }
            if(event.order_id==0) throw std::invalid_argument("zero order number");
            if(event.type!=HistoricalEventType::OrderCancel&&event.original_quantity<=0)
                throw std::invalid_argument("non-positive order quantity");
            if(event.instrument.symbol.empty()||event.instrument.series.empty())
                throw std::invalid_argument("empty instrument identity");
        } else {
            event.type=HistoricalEventType::Execution;
            if(schema_.variant==DatasetVariant::Full) {
                event.trade_id=numeric<std::uint64_t>(
                    cursor.take(schema_.trade_id_width,"trade number"),"trade number");
                event.has_trade_id=true;
            }
            event.raw_jiffies=numeric<std::uint64_t>(cursor.take(14,"trade time"),"trade time");
            event.instrument.symbol=trim_spaces(cursor.take(10,"symbol"));
            event.instrument.series=trim_spaces(cursor.take(2,"series"));
            event.price_paise=numeric<Price>(cursor.take(8,"trade price"),"trade price");
            event.quantity=numeric<Quantity>(
                cursor.take(schema_.trade_quantity_width,"trade quantity"),"trade quantity");
            event.original_quantity=event.quantity;
            event.buy_order_id=numeric<std::uint64_t>(cursor.take(16,"buy order number"),"buy order number");
            if(schema_.variant==DatasetVariant::Full) {
                event.buy_algo_indicator=small_digit(cursor.take(1,"buy algo indicator"),3,"buy algo indicator");
                const auto buy_client=small_digit(cursor.take(1,"buy client identity"),3,"buy client identity");
                if(buy_client<1) throw std::invalid_argument("buy client identity outside valid range");
                event.buy_client_identity=buy_client;
            }
            event.sell_order_id=numeric<std::uint64_t>(cursor.take(16,"sell order number"),"sell order number");
            if(schema_.variant==DatasetVariant::Full) {
                event.sell_algo_indicator=small_digit(cursor.take(1,"sell algo indicator"),3,"sell algo indicator");
                const auto sell_client=small_digit(cursor.take(1,"sell client identity"),3,"sell client identity");
                if(sell_client<1) throw std::invalid_argument("sell client identity outside valid range");
                event.sell_client_identity=sell_client;
            }
            if(event.quantity<=0||event.price_paise<=0) throw std::invalid_argument("non-positive trade price/quantity");
            if(event.buy_order_id==0||event.sell_order_id==0) throw std::invalid_argument("zero trade order reference");
        }
        if(cursor.offset()!=record.size()) throw std::logic_error("schema did not consume complete record");
        event.unix_time_micros=unix_micros_from_jiffies(event.raw_jiffies);
        return event;
    } catch(const ParseError&) { throw; }
      catch(const std::exception& error) {
        throw ParseError(source.file,source.record_number,error.what());
    }
}

class NseFileEventStream::Impl {
public:
    Impl(std::filesystem::path input,RecordKind input_kind,CmRecordParser input_parser,
         std::uint32_t stream)
      :file_path(std::move(input)),kind(input_kind),parser(std::move(input_parser)),stream_number(stream) {
        gzip=file_path.extension()==".gz";
        if(gzip) {
            gz=gzopen(file_path.c_str(),"rb");
            if(!gz) throw std::runtime_error("cannot open gzip NSE file: "+file_path.string());
        } else {
            plain.open(file_path,std::ios::binary);
            if(!plain) throw std::runtime_error("cannot open NSE file: "+file_path.string());
        }
    }
    ~Impl(){ if(gz) gzclose(gz); }

    std::optional<HistoricalEvent> next() {
        std::string line;
        if(gzip) {
            char buffer[512];
            while(true) {
                char* result=gzgets(gz,buffer,static_cast<int>(sizeof(buffer)));
                if(!result) {
                    int code=Z_OK; const char* message=gzerror(gz,&code);
                    if(code!=Z_OK&&code!=Z_STREAM_END)
                        throw std::runtime_error("gzip read error: "+std::string(message));
                    if(line.empty()) return std::nullopt;
                    break;
                }
                line+=result;
                if(!line.empty()&&line.back()=='\n') break;
                if(line.size()>4096) throw ParseError(file_path.string(),record_number+1,"record exceeds safety limit");
            }
        } else {
            if(!std::getline(plain,line)) {
                if(plain.bad()) throw std::runtime_error("I/O error reading NSE file: "+file_path.string());
                return std::nullopt;
            }
        }
        if(!line.empty()&&line.back()=='\n') line.pop_back();
        if(!line.empty()&&line.back()=='\r') line.pop_back();
        ++record_number;
        SourceLocation source{file_path.string(),record_number,kind,stream_number};
        return parser.parse(line,kind,source);
    }

    std::filesystem::path file_path; RecordKind kind; CmRecordParser parser;
    std::uint32_t stream_number{}; bool gzip{}; std::ifstream plain; gzFile gz{};
    std::uint64_t record_number{};
};

NseFileEventStream::NseFileEventStream(std::filesystem::path path,RecordKind kind,
                                       CmRecordParser parser,std::uint32_t stream)
 :impl_(std::make_unique<Impl>(std::move(path),kind,std::move(parser),stream)){}
NseFileEventStream::~NseFileEventStream()=default;
NseFileEventStream::NseFileEventStream(NseFileEventStream&&) noexcept=default;
NseFileEventStream& NseFileEventStream::operator=(NseFileEventStream&&) noexcept=default;
std::optional<HistoricalEvent> NseFileEventStream::next(){ return impl_->next(); }
std::uint64_t NseFileEventStream::records_read() const noexcept{return impl_->record_number;}
const std::filesystem::path& NseFileEventStream::path() const noexcept{return impl_->file_path;}

} // namespace hft::nse
