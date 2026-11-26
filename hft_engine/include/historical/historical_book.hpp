#pragma once

#include "market_data/nse_types.hpp"
#include <map>
#include <unordered_map>
#include <vector>

namespace hft::historical {

enum class HistoricalStateFlag : std::uint32_t {
    None=0, AmbiguousSequence=1U<<0U, MissingReference=1U<<1U,
    ExecutionOverrun=1U<<2U, TimestampRegression=1U<<3U,
    Crossed=1U<<4U, Locked=1U<<5U, EmptyBid=1U<<6U,
    EmptyAsk=1U<<7U, InvalidQuantity=1U<<8U
};

constexpr HistoricalStateFlag operator|(HistoricalStateFlag left,HistoricalStateFlag right) noexcept {
    return static_cast<HistoricalStateFlag>(static_cast<std::uint32_t>(left)|
                                            static_cast<std::uint32_t>(right));
}
constexpr HistoricalStateFlag& operator|=(HistoricalStateFlag& left,HistoricalStateFlag right) noexcept {
    left=left|right; return left;
}
constexpr bool has_flag(HistoricalStateFlag value,HistoricalStateFlag flag) noexcept {
    return (static_cast<std::uint32_t>(value)&static_cast<std::uint32_t>(flag))!=0;
}

enum class IssueSeverity { Information, Warning, Error };
enum class QualityIssueCode {
    DuplicateOrder, MissingOrderForModify, MissingOrderForCancel,
    MissingBuyOrderForTrade, MissingSellOrderForTrade, ExecutionExceedsOrder,
    SideMismatch, InstrumentMismatch, NegativeQuantity, CrossedBook, LockedBook,
    TimestampRegression, AmbiguousInterleave, SessionResetWithOpenOrders,
    NonRestingMarketOrder, DisclosedRefreshInferred, TickSizeViolation,
    LotSizeViolation, ParseFailure
};

struct QualityIssue {
    QualityIssueCode code{};
    IssueSeverity severity{IssueSeverity::Warning};
    nse::SourceLocation source;
    nse::InstrumentKey instrument;
    std::string message;
};

struct QualityReport {
    std::uint64_t records_seen{};
    std::uint64_t events_applied{};
    std::uint64_t events_filtered{};
    std::uint64_t order_adds{};
    std::uint64_t order_modifications{};
    std::uint64_t order_cancellations{};
    std::uint64_t executions{};
    std::uint64_t uncertain_events{};
    std::uint64_t sessions{};
    std::unordered_map<QualityIssueCode,std::uint64_t> issue_counts;
    std::unordered_map<nse::InstrumentKey,
        std::unordered_map<QualityIssueCode,std::uint64_t>,nse::InstrumentKeyHash>
        instrument_issue_counts;
    std::vector<QualityIssue> issues;
    std::size_t issue_retention_limit{10'000};

    void add(QualityIssue issue);
    [[nodiscard]] std::uint64_t count(QualityIssueCode code) const;
    [[nodiscard]] std::uint64_t count(const nse::InstrumentKey&,QualityIssueCode) const;
};

struct HistoricalDepthLevel {
    Price price_paise{};
    Quantity visible_quantity{};
    std::size_t order_count{};
};

struct HistoricalSnapshot {
    nse::InstrumentKey instrument;
    std::uint32_t trading_date{};
    nse::MarketPhase phase{nse::MarketPhase::Unknown};
    std::uint64_t raw_jiffies{};
    std::int64_t unix_time_micros{};
    std::optional<Price> best_bid;
    std::optional<Price> best_ask;
    Quantity total_visible_bid{};
    Quantity total_visible_ask{};
    std::vector<HistoricalDepthLevel> bids;
    std::vector<HistoricalDepthLevel> asks;
    bool uncertain{};
    bool reference_integrity{true};
    HistoricalStateFlag state_flags{HistoricalStateFlag::None};
};

class HistoricalMarketBook {
public:
    struct InstrumentRule {
        nse::InstrumentKey instrument; std::uint32_t effective_from{};
        std::uint32_t effective_to{99'991'231}; Price tick_size_paise{1}; Quantity lot_size{1};
    };
    void add_instrument_rule(InstrumentRule);
    void apply(const nse::HistoricalEvent& event, QualityReport& report);
    [[nodiscard]] HistoricalSnapshot snapshot(const nse::InstrumentKey& instrument,
                                              std::size_t levels=5) const;
    [[nodiscard]] std::size_t active_order_count() const noexcept { return orders_.size(); }
    [[nodiscard]] std::size_t instrument_count() const noexcept { return books_.size(); }
    void begin_session(std::uint32_t trading_date, QualityReport& report,
                       const nse::SourceLocation& source={});

private:
    struct OrderKey {
        nse::InstrumentKey instrument;
        std::uint64_t order_id{};
        friend bool operator==(const OrderKey&,const OrderKey&)=default;
    };
    struct OrderKeyHash {
        std::size_t operator()(const OrderKey& key) const noexcept;
    };
    struct RestingOrder {
        Side side{Side::Buy}; Price price{}; Quantity total_remaining{};
        Quantity visible_remaining{}; Quantity disclosed_peak{}; bool on_book{};
    };
    struct Level { Quantity quantity{}; std::size_t orders{}; };
    struct InstrumentState {
        std::map<Price,Level,std::greater<Price>> bids;
        std::map<Price,Level,std::less<Price>> asks;
        Quantity total_bid{}; Quantity total_ask{};
        std::uint64_t last_jiffies{}; bool has_time{}; bool uncertain{};
        bool reference_integrity{true};
        HistoricalStateFlag current_flags{HistoricalStateFlag::None};
        nse::MarketPhase phase{nse::MarketPhase::Unknown};
    };

    std::unordered_map<OrderKey,RestingOrder,OrderKeyHash> orders_;
    std::unordered_map<nse::InstrumentKey,InstrumentState,nse::InstrumentKeyHash> books_;
    std::uint32_t session_date_{};
    std::unordered_map<nse::InstrumentKey,std::vector<InstrumentRule>,nse::InstrumentKeyHash> rules_;

    void apply_order(const nse::HistoricalEvent&,QualityReport&);
    void apply_trade(const nse::HistoricalEvent&,QualityReport&);
    void add_level(const OrderKey&,const RestingOrder&);
    void remove_level(const OrderKey&,const RestingOrder&);
    void execute_reference(const nse::HistoricalEvent&,std::uint64_t,Side,QualityIssueCode,
                           QualityReport&);
    void check_book(const nse::HistoricalEvent&,QualityReport&);
    void validate_reference_data(const nse::HistoricalEvent&,QualityReport&) const;
};

[[nodiscard]] std::string_view issue_code_name(QualityIssueCode) noexcept;
[[nodiscard]] std::string_view severity_name(IssueSeverity) noexcept;

} // namespace hft::historical
