#pragma once

#include "orderbook/order_book.hpp"
#include "risk/risk_manager.hpp"
#include <filesystem>
#include <memory>
#include <unordered_map>
#include <unordered_set>
#include <string_view>

namespace hft {

struct InstrumentConfig {
    InstrumentId instrument_id{};
    std::string symbol;
    Price tick_size{1};
    Quantity lot_size{1};
};

enum class EventType { Submit, Cancel, Replace };
inline constexpr std::string_view EVENT_JOURNAL_SCHEMA = "hft.event_journal.v2";
struct MarketEvent {
    EventType type{EventType::Submit};
    OrderRequest order;
    OrderId order_id{};
    ParticipantId participant_id{};
    Price new_price{};
    Quantity new_quantity{};
    Timestamp timestamp{};
};

struct EventRecord {
    std::string schema_version{EVENT_JOURNAL_SCHEMA};
    Sequence sequence{};
    MarketEvent input;
    bool accepted{};
    OrderStatus status{OrderStatus::Rejected};
    std::string reason;
    std::vector<Trade> executions;
};

[[nodiscard]] MarketEvent reconstruct_event(const EventRecord& record);

class IMarketEventAdapter {
public:
    virtual ~IMarketEventAdapter() = default;
    virtual std::optional<MarketEvent> next() = 0;
};

class IExchange {
public:
    virtual ~IExchange() = default;
    virtual OperationResult submit(const OrderRequest&) = 0;
    virtual OperationResult cancel(OrderId, ParticipantId, Timestamp) = 0;
    virtual OperationResult replace(OrderId, ParticipantId, Price, Quantity, Timestamp) = 0;
    [[nodiscard]] virtual BookSnapshot snapshot(InstrumentId, std::size_t = 5) const = 0;
    [[nodiscard]] virtual Quantity position(ParticipantId, InstrumentId) const = 0;
};

class SimulatedExchange final : public IExchange {
public:
    void add_instrument(InstrumentConfig config);
    void add_participant(ParticipantId, Money initial_cash, RiskLimits,
                         FeeSchedule fees = {});
    OperationResult submit(const OrderRequest&) override;
    OperationResult cancel(OrderId, ParticipantId, Timestamp) override;
    OperationResult replace(OrderId, ParticipantId, Price, Quantity, Timestamp) override;
    OperationResult process(const MarketEvent&);
    void replay(IMarketEventAdapter&);
    [[nodiscard]] BookSnapshot snapshot(InstrumentId, std::size_t levels = 5) const override;
    [[nodiscard]] Quantity position(ParticipantId, InstrumentId) const override;
    [[nodiscard]] const Account& account(ParticipantId) const;
    void emergency_stop(ParticipantId, std::string reason);
    void reset_emergency_stop(ParticipantId);
    void mark_to_mid(InstrumentId);
    [[nodiscard]] Money executable_liquidation_value(ParticipantId) const;
    [[nodiscard]] const std::vector<EventRecord>& event_log() const noexcept { return log_; }
    [[nodiscard]] const std::vector<Trade>& trades() const noexcept { return trades_; }
    void write_event_log_csv(const std::filesystem::path&) const;
    [[nodiscard]] Timestamp now() const noexcept { return now_; }
    [[nodiscard]] Sequence sequence() const noexcept { return sequence_; }

private:
    std::unordered_map<InstrumentId, InstrumentConfig> instruments_;
    std::unordered_map<InstrumentId, OrderBook> books_;
    std::unordered_map<ParticipantId, Account> accounts_;
    std::unordered_map<ParticipantId, RiskManager> risks_;
    std::unordered_map<OrderId, InstrumentId> order_instruments_;
    std::unordered_set<OrderId> global_order_ids_;
    struct Reservation { ParticipantId participant; InstrumentId instrument; Side side;
                         Price price; Quantity quantity; };
    std::unordered_map<OrderId, Reservation> reservations_;
    std::vector<EventRecord> log_;
    std::vector<Trade> trades_;
    Timestamp now_{};
    Sequence sequence_{};

    OperationResult reject(const MarketEvent&, std::string);
    bool advance_time(Timestamp);
    void record(const MarketEvent&, const OperationResult&);
    void account_for(const std::vector<Trade>&);
    [[nodiscard]] RiskDecision reserved_risk_check(const OrderRequest&,
                                                   std::optional<OrderId> exclude = std::nullopt) const;
    void update_reservations_for_trades(const std::vector<Trade>&);
};

} // namespace hft

