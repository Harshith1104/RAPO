from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from research.nse_alpha_repair.filtering import SessionClock
from research.nse_alpha_repair.provenance import PriceConvention, PriceEvidence, ExecutionPriceError
from research.nse_alpha_repair.valuation import ShareAccount, ValuationError, ValuationState


DATES = pd.bdate_range("2020-01-01", periods=10)
HASH = "a" * 64


def evidence(convention=PriceConvention.SYNTHETIC):
    return PriceEvidence("A", HASH, convention, True, "synthetic_known_fixture",
                         str(DATES[0].date()), str(DATES[-1].date()))


def account(stale=0, cash=10000):
    ledger = ShareAccount(cash, SessionClock(DATES, "synthetic_trading_sessions"), max_stale_sessions=stale)
    ledger.trade("A", 10, 100, DATES[1], decision_session=DATES[0], evidence=evidence(), dataset_sha256=HASH, synthetic=True)
    return ledger


def test_fresh_marks_reconcile_cash_shares_and_nav():
    ledger = account()
    mark = ledger.mark(DATES[1], {"A": 110})
    assert ledger.cash == 9000 and ledger.shares["A"] == 10
    assert mark.nav == 10100 and mark.states["A"] == ValuationState.FRESH


def test_missing_mark_invalidates_nav_instead_of_zero_return():
    ledger = account()
    with pytest.raises(ValuationError):
        ledger.mark(DATES[2], {"A": np.nan})
    assert ledger.valuations[-1].nav is None
    assert ledger.valuations[-1].states["A"] == ValuationState.UNAVAILABLE
    assert ledger.shares["A"] == 10 and ledger.cash == 9000


def test_open_execution_quote_cannot_silently_replace_missing_close():
    ledger = account()
    with pytest.raises(ValuationError):
        ledger.mark(DATES[1], {})
    assert ledger.valuations[-1].nav is None


def test_stale_mark_is_bounded_and_recovers_without_future_fill():
    ledger = account(stale=1)
    old = ledger.mark(DATES[2], {})
    assert old.nav == 10000 and old.states["A"] == ValuationState.STALE
    unavailable = ledger.mark(DATES[3], {}, fail_on_invalid=False)
    assert not unavailable.valid and unavailable.nav is None
    fresh = ledger.mark(DATES[4], {"A": 125})
    assert fresh.nav == 10250 and fresh.states["A"] == ValuationState.FRESH
    assert old.nav == 10000  # The resumed future quote does not rewrite history.


def test_long_gap_counts_admitted_sessions_not_calendar_days():
    dates = pd.DatetimeIndex(["2020-01-01", "2020-01-02", "2020-01-20", "2020-02-05"])
    ledger = ShareAccount(10000, SessionClock(dates, "synthetic_irregular"), max_stale_sessions=1)
    ledger.trade("A", 10, 100, dates[1], decision_session=dates[0], evidence=evidence(), dataset_sha256=HASH, synthetic=True)
    assert ledger.mark(dates[2], {}).states["A"] == ValuationState.STALE
    assert not ledger.mark(dates[3], {}, fail_on_invalid=False).valid


def test_missing_quote_immediately_before_sale_cannot_execute():
    ledger = account(stale=1)
    ledger.mark(DATES[2], {})
    with pytest.raises(ExecutionPriceError):
        ledger.trade("A", -10, 100, DATES[3], decision_session=DATES[2], evidence=evidence(), dataset_sha256=HASH,
                     synthetic=True, mark_is_fresh=False)
    assert ledger.shares["A"] == 10


def test_future_mark_is_invalid_and_does_not_update_known_price():
    ledger = account(stale=1)
    result = ledger.mark(DATES[2], {"A": 200}, as_of={"A": DATES[3]}, fail_on_invalid=False)
    assert not result.valid and result.states["A"] == ValuationState.INVALID
    assert ledger.marks["A"][0] == 100


@pytest.mark.parametrize("bad", [-1, 0, float("inf")])
def test_invalid_mark_rejected(bad):
    ledger = account()
    with pytest.raises(ValuationError):
        ledger.mark(DATES[2], {"A": bad})


def test_verified_split_conserves_value_and_shares():
    ledger = account()
    ledger.corporate_action("split", "A", DATES[2], split_ratio=2, verified=True)
    assert ledger.shares["A"] == 20 and ledger.cash == 9000
    result = ledger.mark(DATES[2], {"A": 50})
    assert result.nav == 10000 and result.states["A"] == ValuationState.CORPORATE_ACTION
    with pytest.raises(ValueError, match="already applied"):
        ledger.corporate_action("split", "A", DATES[3], split_ratio=2, verified=True)


def test_split_adjusted_carry_is_flagged_and_not_executable():
    ledger = account(stale=1)
    ledger.corporate_action("split", "A", DATES[2], split_ratio=2, verified=True)
    result = ledger.mark(DATES[2], {})
    assert result.nav == 10000 and result.states["A"] == ValuationState.CORPORATE_ACTION
    with pytest.raises(ExecutionPriceError):
        ledger.trade("A", -20, 50, DATES[3], decision_session=DATES[2], evidence=evidence(), dataset_sha256=HASH,
                     synthetic=True, mark_is_fresh=False)


def test_dividend_receivable_not_spendable_before_payment():
    ledger = account(cash=1000)
    ledger.corporate_action("dividend", "A", DATES[2], dividend_per_pre_action_share=2,
                           dividend_payment_session=DATES[4], verified=True)
    assert ledger.cash == 0 and sum(x["amount"] for x in ledger.receivables) == 20
    ex_date = ledger.mark(DATES[2], {"A": 98})
    assert ex_date.nav == 1000
    with pytest.raises(ValueError, match="cash"):
        ledger.trade("A", 1, 20, DATES[3], decision_session=DATES[2], evidence=evidence(), dataset_sha256=HASH, synthetic=True)
    paid = ledger.mark(DATES[4], {"A": 98})
    assert paid.nav == 1000 and ledger.cash == 20 and ledger.receivables == []


def test_dividend_missing_payment_terms_fails_before_mutation():
    ledger = account()
    with pytest.raises(ValuationError):
        ledger.corporate_action("dividend", "A", DATES[2], dividend_per_pre_action_share=2, verified=True)
    assert ledger.cash == 9000 and ledger.shares["A"] == 10


def test_unverified_corporate_action_blocks_valuation():
    ledger = account()
    with pytest.raises(ValuationError):
        ledger.corporate_action("unknown_split", "A", DATES[2], split_ratio=10)
    assert ledger.shares["A"] == 10
    assert not ledger.mark(DATES[2], {"A": 10}, fail_on_invalid=False).valid


def test_delisted_or_suspended_name_not_silently_liquidated():
    ledger = account()
    invalid = ledger.mark(DATES[2], {}, fail_on_invalid=False)
    assert not invalid.valid and ledger.shares["A"] == 10 and ledger.cash == 9000


def test_fee_funding_rejected_atomically_and_sell_fee_reconciles():
    ledger = ShareAccount(1000, SessionClock(DATES, "synthetic"))
    with pytest.raises(ValueError, match="cash"):
        ledger.trade("A", 10, 100, DATES[1], decision_session=DATES[0], evidence=evidence(), dataset_sha256=HASH,
                     synthetic=True, fee_rate=.01)
    assert ledger.cash == 1000 and ledger.trades == [] and ledger.shares == {}
    ledger.trade("A", 9, 100, DATES[1], decision_session=DATES[0], evidence=evidence(), dataset_sha256=HASH,
                 synthetic=True, fee_rate=.01)
    ledger.trade("A", -9, 100, DATES[2], decision_session=DATES[1], evidence=evidence(), dataset_sha256=HASH,
                 synthetic=True, fee_rate=.01)
    assert ledger.cash == 982 and ledger.shares["A"] == 0
    assert sum(t["fee"] for t in ledger.trades) == 18
    assert ledger.mark(DATES[2], {}).nav == 982


def test_participation_partial_fill_and_next_session():
    ledger = ShareAccount(10000, SessionClock(DATES, "synthetic"))
    executed = ledger.trade("A", 50, 100, DATES[1], decision_session=DATES[0], evidence=evidence(), dataset_sha256=HASH,
                            synthetic=True, participation_cap=.01, admissible_volume=1000)
    assert executed == 10 and ledger.cash == 9000
    assert sum(abs(t["notional"]) for t in ledger.trades) / 10000 == .1
    with pytest.raises(ValueError, match="follow"):
        ledger.trade("A", 1, 100, DATES[2], decision_session=DATES[2], evidence=evidence(), dataset_sha256=HASH, synthetic=True)


def test_no_short_or_financing_and_explicit_zero_cash_interest():
    ledger = account()
    with pytest.raises(ValueError, match="short"):
        ledger.trade("A", -11, 100, DATES[2], decision_session=DATES[1], evidence=evidence(), dataset_sha256=HASH, synthetic=True)
    ledger.mark(DATES[2], {"A": 100})
    assert ledger.mark(DATES[5], {"A": 100}).nav == 10000
    assert ledger.cash == 9000


@pytest.mark.parametrize("convention", [PriceConvention.SPLIT_ADJUSTED, PriceConvention.DIVIDEND_ADJUSTED,
                                        PriceConvention.TOTAL_RETURN, PriceConvention.UNKNOWN])
def test_unverified_price_conventions_block_realistic_execution(convention):
    ledger = ShareAccount(10000, SessionClock(DATES, "synthetic"))
    with pytest.raises(ExecutionPriceError):
        ledger.trade("A", 1, 100, DATES[1], decision_session=DATES[0], evidence=evidence(convention), dataset_sha256=HASH)
    assert not ledger.trades


def test_price_provenance_binds_symbol_dataset_date_and_units():
    trusted = evidence(PriceConvention.EXCHANGE_TRADED)
    trusted.require_execution(HASH, DATES[1])
    with pytest.raises(ExecutionPriceError): trusted.require_execution("b" * 64, DATES[1])
    with pytest.raises(ExecutionPriceError): trusted.require_execution(HASH, "2021-01-01")
    with pytest.raises(ExecutionPriceError): replace(trusted, price_unit="adjusted_units").require_execution(HASH, DATES[1])
    with pytest.raises(ExecutionPriceError): replace(trusted, verified=False).require_execution(HASH, DATES[1])


def test_stale_as_of_cannot_reset_price_age():
    ledger = account(stale=1)
    result = ledger.mark(DATES[3], {"A": 100}, as_of={"A": DATES[1]}, fail_on_invalid=False)
    assert not result.valid


def test_action_cannot_rewrite_already_executed_session():
    ledger = account()
    with pytest.raises(ValueError, match="precede"):
        ledger.corporate_action("retroactive", "A", DATES[1], split_ratio=2, verified=True)
