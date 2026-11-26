"""Share/cash accounting with explicit daily valuation states and timestamps."""
from dataclasses import dataclass
from enum import StrEnum
import math

import pandas as pd

from .provenance import ExecutionPriceError


class ValuationState(StrEnum):
    FRESH = "fresh_validated"
    STALE = "stale_last_known"
    CORPORATE_ACTION = "corporate_action_adjusted"
    UNAVAILABLE = "unavailable"
    INVALID = "invalid"


class ValuationError(ValueError):
    pass


@dataclass(frozen=True)
class Valuation:
    session: pd.Timestamp
    nav: float | None
    valid: bool
    states: dict
    reason: str = ""


class ShareAccount:
    """One account, INR cash, session shares, zero cash interest.

    Prices are admitted quotes for valuation. Execution also requires matching
    dataset-specific provenance. Missing marks fail NAV by default; bounded
    stale marking is optional, flagged, and never permits execution. Corporate
    actions require verified per-event terms; unverified events invalidate NAV.
    """

    def __init__(self, cash, clock, *, max_stale_sessions=0):
        if not math.isfinite(cash) or cash < 0 or not isinstance(max_stale_sessions, int) or max_stale_sessions < 0:
            raise ValueError("nonnegative finite cash and stale-session bound required")
        self.cash = float(cash)
        self.clock = clock
        self.max_stale_sessions = max_stale_sessions
        self.shares = {}
        self.marks = {}
        self.actions = []
        self.trades = []
        self.valuations = []
        self._action_ids = set()
        self._last_session = None
        self._last_trade_session = None
        self._blocked_symbols = set()
        self._action_mark_session = {}
        self.receivables = []

    def _settle_dividends(self, session):
        remaining = []
        for item in self.receivables:
            if item["payment_session"] <= session:
                self.cash += item["amount"]
            else:
                remaining.append(item)
        self.receivables = remaining

    def _session(self, session):
        session = pd.Timestamp(session)
        if session not in self.clock.sessions:
            raise ValueError("event is not on the admitted session clock")
        return session

    def corporate_action(self, event_id, symbol, session, *, split_ratio=1.0,
                         dividend_per_pre_action_share=0.0, dividend_payment_session=None, verified=False):
        session = self._session(session)
        if event_id in self._action_ids:
            raise ValueError("corporate action already applied")
        if self._last_session is not None and session <= self._last_session:
            raise ValueError("cannot rewrite an already valued session")
        if self._last_trade_session is not None and session <= self._last_trade_session:
            raise ValueError("actions must precede same-session trades")
        if not verified:
            self._blocked_symbols.add(symbol)
            raise ValuationError("unverified action terms; valuation blocked")
        if not math.isfinite(split_ratio) or split_ratio <= 0 or not math.isfinite(dividend_per_pre_action_share) or dividend_per_pre_action_share < 0:
            raise ValueError("invalid corporate-action terms")
        payment_session = None
        if dividend_per_pre_action_share > 0:
            if dividend_payment_session is None:
                raise ValuationError("verified dividend payment session required; no invented cash entitlement")
            payment_session = self._session(dividend_payment_session)
            if payment_session < session:
                raise ValueError("dividend payment cannot precede entitlement")
        before = self.shares.get(symbol, 0.0)
        entitlement = before * dividend_per_pre_action_share
        self._settle_dividends(session)
        self.shares[symbol] = before * split_ratio
        if entitlement:
            self.receivables.append({"symbol": symbol, "payment_session": payment_session, "amount": entitlement})
            self._settle_dividends(session)
        if symbol in self.marks:
            price, as_of = self.marks[symbol]
            adjusted = (price - dividend_per_pre_action_share) / split_ratio
            if adjusted <= 0:
                self._blocked_symbols.add(symbol)
            else:
                # Mathematical carry mark, not a new executable quote.
                self.marks[symbol] = (adjusted, as_of)
        self._action_ids.add(event_id)
        self._action_mark_session[symbol] = session
        self.actions.append({"event_id": event_id, "symbol": symbol, "session": session,
                             "split_ratio": split_ratio, "shares_before": before,
                             "shares_after": self.shares[symbol], "dividend_receivable": entitlement,
                             "payment_session": payment_session})

    def trade(self, symbol, quantity, price, session, *, decision_session,
              evidence, dataset_sha256, fee_rate=0.0, synthetic=False, mark_is_fresh=True,
              participation_cap=None, admissible_volume=None):
        session, decision_session = self._session(session), self._session(decision_session)
        if decision_session >= session:
            raise ValueError("execution must follow information session")
        if self._last_session is not None and session <= self._last_session:
            raise ValueError("cannot execute before/after an already sealed valuation")
        if self._last_trade_session is not None and session < self._last_trade_session:
            raise ValueError("trade time reversal")
        if not mark_is_fresh or symbol in self._blocked_symbols:
            raise ExecutionPriceError("stale/unavailable/invalid quote cannot support execution")
        if evidence.symbol != symbol:
            raise ExecutionPriceError("price evidence symbol mismatch")
        evidence.require_execution(dataset_sha256, session, synthetic=synthetic)
        if not all(math.isfinite(x) for x in [quantity, price, fee_rate]) or price <= 0 or fee_rate < 0:
            raise ValueError("invalid execution quantities/prices/cost")
        if participation_cap is not None:
            if admissible_volume is None or not math.isfinite(admissible_volume) or admissible_volume < 0 or not 0 <= participation_cap <= 1:
                raise ValueError("invalid prior-information participation limit")
            quantity = math.copysign(min(abs(quantity), participation_cap * admissible_volume), quantity)
        notional = quantity * price
        fee = abs(notional) * fee_rate
        # Only verified receivables due by this session become spendable cash.
        due = sum(item["amount"] for item in self.receivables if item["payment_session"] <= session)
        if self.shares.get(symbol, 0) + quantity < -1e-10:
            raise ValueError("no short selling")
        if self.cash + due - notional - fee < -1e-8:
            raise ValueError("insufficient fee-inclusive cash")
        self._settle_dividends(session)
        self.cash -= notional + fee
        self.shares[symbol] = self.shares.get(symbol, 0.0) + quantity
        self.marks[symbol] = (price, session)
        self._last_trade_session = session
        self.trades.append({"symbol": symbol, "quantity": quantity, "price": price,
                            "notional": notional, "fee": fee, "session": session,
                            "decision_session": decision_session, "cash_after": self.cash})
        return quantity

    def mark(self, session, prices, *, as_of=None, validated=None, fail_on_invalid=True):
        session = self._session(session)
        if self._last_session is not None and session <= self._last_session:
            raise ValueError("valuation sessions must increase")
        if self._last_trade_session is not None and session < self._last_trade_session:
            raise ValueError("valuation cannot precede an executed trade")
        self._settle_dividends(session)
        as_of = as_of or {}
        validated = validated or {}
        states, invalid, value = {}, [], self.cash + sum(item["amount"] for item in self.receivables)
        new_marks = dict(self.marks)
        for symbol, quantity in self.shares.items():
            if abs(quantity) < 1e-12:
                continue
            supplied = prices.get(symbol)
            has_price = supplied is not None and not pd.isna(supplied)
            if symbol in self._blocked_symbols:
                states[symbol] = ValuationState.INVALID
                invalid.append(symbol)
                continue
            if has_price:
                timestamp = pd.Timestamp(as_of.get(symbol, session))
                if timestamp > session or not validated.get(symbol, True) or not math.isfinite(float(supplied)) or supplied <= 0:
                    states[symbol] = ValuationState.INVALID
                    invalid.append(symbol)
                    continue
                if timestamp not in self.clock.sessions:
                    raise ValueError("mark timestamp is not an admitted session")
                if timestamp == session:
                    new_marks[symbol] = (float(supplied), timestamp)
                    states[symbol] = ValuationState.CORPORATE_ACTION if self._action_mark_session.get(symbol) == session else ValuationState.FRESH
                    value += quantity * float(supplied)
                    continue
                # An old supplied value does not reset the age of an existing mark.
            prior = self.marks.get(symbol)
            age = self.clock.sessions.get_loc(session) - self.clock.sessions.get_loc(prior[1]) if prior else None
            if prior and self.max_stale_sessions > 0 and 0 <= age <= self.max_stale_sessions:
                states[symbol] = ValuationState.CORPORATE_ACTION if self._action_mark_session.get(symbol) == session else ValuationState.STALE
                value += quantity * prior[0]
            else:
                states[symbol] = ValuationState.UNAVAILABLE
                invalid.append(symbol)
        self.marks = new_marks
        self._last_session = session
        result = Valuation(session, None if invalid else value, not invalid, states,
                           "missing/invalid held valuations: " + ",".join(invalid) if invalid else "")
        self.valuations.append(result)
        if invalid and fail_on_invalid:
            raise ValuationError(result.reason)
        return result


def validate_held_panel(panel):
    """Conservative entry guard for callers adapting an old return panel."""
    for field in ["adjusted_open", "adjusted_close"]:
        values = getattr(panel, field)
        if values.isna().any().any() or not ((values > 0) & (values < float("inf"))).all().all():
            raise ValuationError("panel has missing/invalid prices; explicit session valuation policy required")
