#pragma once

#include "accounting/account.hpp"
#include "historical/historical_book.hpp"
#include <deque>
#include <optional>
#include <unordered_map>
#include <unordered_set>

namespace hft::execution {

enum class ExecutionModelKind { Conservative, Reference, OptimisticUpperBound };
enum class HypotheticalOrderState {
    PendingActivation, Resting, PendingCancel, PendingReplace,
    PartiallyFilled, Filled, Canceled, Rejected, Expired
};
enum class ExecutionEvidence {
    ObservedTradeFlow, InferredTradeDirection, DisplayedLiquidityAssumption,
    OptimisticTouchAssumption
};
enum class EndOfSessionPositionTreatment { CarryMarked, MarkAndCancel, LiquidateAtTouch };

struct QualityGateConfig {
    bool regular_phase_only{true};
    bool reject_ambiguous_sequence{true};
    bool reject_persistent_reference_damage{true};
    bool require_prequalified_session{false};
    Quantity minimum_visible_depth_each_side{1};
};

struct QualityGateDecision {
    bool tradable{};
    std::uint32_t reason_mask{};
    std::string reason;
};

class HistoricalQualityGate {
public:
    explicit HistoricalQualityGate(QualityGateConfig config={}):config_(config){}
    void qualify_session(std::uint32_t trading_date,bool complete);
    [[nodiscard]] QualityGateDecision evaluate(const nse::HistoricalEvent&,
                                               const historical::HistoricalSnapshot&) const;
private:
    QualityGateConfig config_;
    std::unordered_map<std::uint32_t,bool> session_readiness_;
};

struct HistoricalExecutionConfig {
    ExecutionModelKind model{ExecutionModelKind::Conservative};
    ParticipantId participant_id{1};
    InstrumentId instrument_id{1};
    Money initial_cash_paise{10'000'000};
    FeeSchedule fees{};
    Quantity maximum_absolute_position{100};
    Quantity maximum_order_quantity{100};
    bool enforce_cash{true};
    std::int64_t submission_latency_micros{100};
    std::int64_t cancellation_latency_micros{100};
    std::int64_t replacement_latency_micros{100};
    long double queue_ahead_fraction{1.0L};
    Quantity additional_queue_ahead{};
    Price taker_slippage_paise{};
    EndOfSessionPositionTreatment end_of_session{EndOfSessionPositionTreatment::MarkAndCancel};
    std::size_t adverse_selection_horizon_events{10};

    [[nodiscard]] static HistoricalExecutionConfig conservative();
    [[nodiscard]] static HistoricalExecutionConfig reference();
    [[nodiscard]] static HistoricalExecutionConfig optimistic_upper_bound();
};

struct HypotheticalOrderRequest {
    OrderId order_id{};
    Side side{Side::Buy};
    OrderType type{OrderType::Limit};
    Price price_paise{};
    Quantity quantity{};
    std::int64_t decision_time_micros{};
};

struct HypotheticalOrderView {
    OrderId order_id{};
    Side side{Side::Buy};
    OrderType type{OrderType::Limit};
    Price price_paise{};
    Quantity original_quantity{};
    Quantity remaining_quantity{};
    Quantity queue_ahead{};
    HypotheticalOrderState state{HypotheticalOrderState::PendingActivation};
    std::int64_t decision_time_micros{};
    std::int64_t activation_time_micros{};
};

struct HypotheticalFill {
    std::uint64_t fill_id{};
    OrderId order_id{};
    Side side{Side::Buy};
    Price price_paise{};
    Quantity quantity{};
    LiquidityRole liquidity_role{LiquidityRole::Maker};
    ExecutionEvidence evidence{ExecutionEvidence::ObservedTradeFlow};
    std::int64_t execution_time_micros{};
    std::uint64_t historical_trade_id{};
    Money fee_paise{};
    std::optional<long double> decision_mid_paise;
};

struct ExecutionOperationResult {
    bool accepted{};
    std::string reason;
    std::optional<HypotheticalOrderView> order;
};

struct ExecutionMetrics {
    Money gross_pnl_paise{};
    Money net_pnl_paise{};
    Money fees_paise{};
    long double spread_capture_paise{};
    long double inventory_pnl_paise{};
    long double fill_ratio{};
    long double cancellation_ratio{};
    long double average_absolute_inventory{};
    Quantity maximum_absolute_inventory{};
    long double maximum_drawdown{};
    long double average_adverse_selection_paise{};
    std::uint64_t queue_uncertain_fills{};
    long double average_execution_latency_micros{};
    std::int64_t p95_execution_latency_micros{};
    std::uint64_t submissions{};
    std::uint64_t cancellations_requested{};
    std::uint64_t cancellations_completed{};
    Quantity submitted_quantity{};
    Quantity filled_quantity{};
    std::uint64_t quality_blocked_observations{};
};

class HistoricalExecutionSimulator {
public:
    HistoricalExecutionSimulator(HistoricalExecutionConfig,
                                 QualityGateConfig={});
    void observe(const nse::HistoricalEvent&,const historical::HistoricalSnapshot&);
    ExecutionOperationResult submit(const HypotheticalOrderRequest&);
    ExecutionOperationResult cancel(OrderId,std::int64_t decision_time_micros);
    ExecutionOperationResult replace(OrderId,Price new_price,Quantity new_quantity,
                                     std::int64_t decision_time_micros);
    void finish_session();

    [[nodiscard]] const Account& account() const noexcept{return account_;}
    [[nodiscard]] HistoricalQualityGate& quality_gate() noexcept{return gate_;}
    [[nodiscard]] const QualityGateDecision& last_gate_decision() const noexcept{return last_gate_;}
    [[nodiscard]] const std::vector<HypotheticalFill>& fills() const noexcept{return fills_;}
    [[nodiscard]] std::optional<HypotheticalOrderView> order(OrderId) const;
    [[nodiscard]] std::vector<HypotheticalOrderView> active_orders() const;
    [[nodiscard]] ExecutionMetrics metrics() const;
    [[nodiscard]] const HistoricalExecutionConfig& config() const noexcept{return config_;}

private:
    struct SimOrder {
        HypotheticalOrderView view;
        std::optional<std::int64_t> cancel_due;
        std::optional<std::int64_t> replace_due;
        Price replacement_price{};
        Quantity replacement_quantity{};
        std::optional<long double> decision_mid;
    };
    struct PendingAdverse { std::size_t due_observation{}; Side side; Price price; };

    HistoricalExecutionConfig config_;
    Account account_;
    HistoricalQualityGate gate_;
    QualityGateDecision last_gate_;
    std::unordered_map<OrderId,SimOrder> orders_;
    std::vector<OrderId> order_sequence_;
    std::vector<HypotheticalFill> fills_;
    std::unordered_set<std::string> consumed_trade_keys_;
    std::optional<historical::HistoricalSnapshot> previous_snapshot_;
    std::optional<historical::HistoricalSnapshot> current_snapshot_;
    std::uint32_t current_session_{};
    std::uint64_t next_fill_id_{1};
    std::uint64_t submissions_{},cancel_requests_{},cancel_completions_{},blocked_{};
    Quantity submitted_quantity_{},filled_quantity_{},max_abs_inventory_{};
    long double inventory_abs_sum_{},spread_capture_{},adverse_sum_{};
    std::uint64_t inventory_samples_{},adverse_count_{},queue_uncertain_fills_{};
    std::vector<std::int64_t> execution_latencies_;
    std::deque<PendingAdverse> pending_adverse_;
    std::size_t observation_index_{};
    std::optional<Price> last_trade_price_;
    std::optional<Side> last_trade_aggressor_;

    void process_commands(std::int64_t time,bool inclusive,
                          const historical::HistoricalSnapshot&);
    void activate(SimOrder&,const historical::HistoricalSnapshot&,std::int64_t);
    void process_observed_trade(const nse::HistoricalEvent&,
                                const historical::HistoricalSnapshot&);
    void fill(SimOrder&,Quantity,Price,LiquidityRole,ExecutionEvidence,
              std::int64_t,std::uint64_t,const historical::HistoricalSnapshot&);
    [[nodiscard]] Quantity depth_at(const historical::HistoricalSnapshot&,Side,Price) const;
    [[nodiscard]] Money reserved_buying_power(std::optional<OrderId> exclude={}) const;
    [[nodiscard]] bool risk_allows(Side,Quantity,Price,OrderType,std::optional<OrderId>,
                                   std::string&) const;
    [[nodiscard]] std::optional<Side> infer_aggressor(const nse::HistoricalEvent&) const;
    void mark_and_sample(const historical::HistoricalSnapshot&);
    void update_adverse_selection(const historical::HistoricalSnapshot&);
    void cancel_all(HypotheticalOrderState);
};

[[nodiscard]] std::string_view execution_model_name(ExecutionModelKind) noexcept;
[[nodiscard]] std::string_view execution_evidence_name(ExecutionEvidence) noexcept;

} // namespace hft::execution
