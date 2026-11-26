from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal, assert_series_equal

from research.nse_alpha.backtest import cost_breakdown, run_backtest
from research.nse_alpha.config import CostScenario, ResearchConfig
from research.nse_alpha.data import ResearchPanel, SURVIVORSHIP_WARNING, load_research_panel
from research.nse_alpha.portfolios import apply_equity_exposure
from research.nse_alpha.regimes import (
    equity_exposure, expanding_hmm_probabilities, market_features,
)
from research.nse_alpha.signals import (
    cross_sectional_rank, equal_weight_targets, momentum, monthly_rebalance_dates,
    rank_to_weights,
)


def synthetic_panel(periods: int = 90) -> ResearchPanel:
    dates = pd.bdate_range("2021-01-01", periods=periods)
    symbols = ("A", "B", "C")
    base = np.arange(periods, dtype=float)
    adjusted_close = pd.DataFrame({
        "A": 100 + base * 0.20,
        "B": 80 + base * 0.10,
        "C": 120 - base * 0.05,
    }, index=dates)
    adjusted_open = adjusted_close.shift(1).fillna(adjusted_close.iloc[0]) * 1.001
    raw_open = adjusted_open.copy()
    raw_close = adjusted_close.copy()
    volume = pd.DataFrame(1_000_000.0, index=dates, columns=symbols)
    available = adjusted_close.notna() & adjusted_open.notna()
    factor = pd.DataFrame(1.0, index=dates, columns=symbols)
    nifty = pd.Series(10_000 + base * 2, index=dates, name="NIFTY_50")
    vix = pd.Series(15 + np.sin(base / 10), index=dates, name="INDIA_VIX")
    return ResearchPanel(
        adjusted_close, adjusted_open, raw_open, raw_close, volume, available,
        factor, nifty, nifty.shift(1).fillna(nifty.iloc[0]), vix,
        symbols, pd.DataFrame({"symbol": symbols, "source_id": "synthetic"}),
        "synthetic-manifest",
    )


def small_config(**overrides) -> ResearchConfig:
    base = ResearchConfig(
        top_n=2, max_weight=0.50, liquidity_lookback=1,
        minimum_adv_inr=0, max_participation=1.0,
        min_trade_inr=0, max_one_way_turnover=1.0,
        initial_cash_inr=100_000,
    )
    return replace(base, **overrides)


class SignalSafetyTests(unittest.TestCase):
    def test_future_prices_do_not_change_past_signal(self):
        panel = synthetic_panel(300)
        original = momentum(panel.adjusted_close, 21)
        changed = panel.adjusted_close.copy()
        changed.iloc[-20:] *= 100
        perturbed = momentum(changed, 21)
        assert_frame_equal(original.iloc[:-20], perturbed.iloc[:-20])

    def test_cross_sectional_missing_stock_stays_missing(self):
        values = pd.DataFrame([[1.0, np.nan, 3.0]], columns=["A", "B", "C"])
        ranked = cross_sectional_rank(values)
        self.assertTrue(np.isnan(ranked.loc[0, "B"]))
        self.assertEqual(ranked.loc[0, "C"], 1.0)

    def test_rank_weights_respect_bounds(self):
        values = pd.DataFrame([[0.1, 0.9, 0.8]], columns=["A", "B", "C"])
        weights = rank_to_weights(values, top_n=2, max_weight=0.5)
        self.assertAlmostEqual(weights.sum(axis=1).iloc[0], 1.0)
        self.assertLessEqual(weights.max().max(), 0.5)
        self.assertGreaterEqual(weights.min().min(), 0.0)

    def test_equal_weight_unavailable_asset_is_zero(self):
        available = pd.DataFrame([[True, False, True]], columns=["A", "B", "C"])
        weights = equal_weight_targets(available, max_weight=0.5)
        self.assertEqual(weights.loc[0, "B"], 0)


class RegimeSafetyTests(unittest.TestCase):
    def _features(self) -> pd.DataFrame:
        dates = pd.bdate_range("2017-01-02", "2022-12-30")
        rng = np.random.default_rng(42)
        returns = rng.normal(0.0002, 0.01, len(dates))
        nifty = pd.Series(10_000 * np.cumprod(1 + returns), index=dates)
        vix = pd.Series(16 * np.cumprod(1 + rng.normal(0, 0.015, len(dates))), index=dates)
        return market_features(nifty, vix)

    def test_market_features_are_lagged(self):
        dates = pd.bdate_range("2020-01-01", periods=100)
        nifty = pd.Series(np.arange(100.0) + 1000, index=dates)
        vix = pd.Series(np.arange(100.0) + 10, index=dates)
        features = market_features(nifty, vix)
        expected = nifty.pct_change(fill_method=None).iloc[20]
        self.assertAlmostEqual(features.iloc[21]["nifty_return_lag1"], expected)

    def test_forward_filter_has_no_future_smoothing(self):
        features = self._features()
        first = expanding_hmm_probabilities(
            features, n_states=2, min_train=300, initializations=1,
            first_prediction="2019-01-01", seed=7,
        )
        altered = features.copy()
        altered.loc["2022-07-01":] = altered.loc["2022-07-01":] * 20
        second = expanding_hmm_probabilities(
            altered, n_states=2, min_train=300, initializations=1,
            first_prediction="2019-01-01", seed=7,
        )
        common = first.probabilities.loc[:"2022-06-30"].index
        assert_frame_equal(
            first.probabilities.loc[common], second.probabilities.loc[common],
            check_exact=False, atol=1e-10,
        )
        self.assertTrue(first.no_smoothing)

    def test_training_ends_before_each_refit_year(self):
        result = expanding_hmm_probabilities(
            self._features(), n_states=2, min_train=300,
            initializations=1, first_prediction="2019-01-01", seed=8,
        )
        for _, row in result.diagnostics.iterrows():
            self.assertLess(pd.Timestamp(row["train_end"]).year, int(row["refit_year"]))

    def test_state_alignment_is_ordered_and_complete(self):
        result = expanding_hmm_probabilities(
            self._features(), n_states=3, min_train=300,
            initializations=1, first_prediction="2019-01-01", seed=9,
        )
        for _, group in result.state_statistics.groupby("refit_year"):
            self.assertEqual(set(group["aligned_state"]), {0, 1, 2})
            self.assertIn("Calm/Bull", set(group["label"]))
            self.assertIn("Defensive/Crisis", set(group["label"]))

    def test_missing_vix_is_flagged_not_backfilled(self):
        dates = pd.bdate_range("2020-01-01", periods=100)
        nifty = pd.Series(np.arange(100.0) + 1000, index=dates)
        vix = pd.Series(np.arange(100.0) + 10, index=dates)
        vix.iloc[60] = np.nan
        features = market_features(nifty, vix)
        self.assertTrue(pd.isna(features.iloc[61]["vix_change_lag1"]))

    def test_exposure_is_probability_weighted(self):
        probabilities = pd.DataFrame({"p_state_0": [0.25], "p_state_1": [0.75]})
        self.assertAlmostEqual(equity_exposure(probabilities, (1.0, 0.5)).iloc[0], 0.625)


class ExecutionTests(unittest.TestCase):
    def _targets(self, panel: ResearchPanel) -> pd.DataFrame:
        targets = pd.DataFrame(0.0, index=panel.adjusted_close.index, columns=panel.symbols)
        targets.loc[:, ["A", "B"]] = 0.5
        return targets

    def test_signal_trades_only_next_session(self):
        panel = synthetic_panel(10)
        targets = pd.DataFrame(0.0, index=panel.adjusted_close.index, columns=panel.symbols)
        targets.loc[panel.adjusted_close.index[0], "A"] = 0.5
        execution = panel.adjusted_close.index[1]
        result = run_backtest(
            "timing", targets, panel, small_config(),
            start=str(panel.adjusted_close.index[0].date()), end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([execution]),
        )
        self.assertTrue((result.trades["execution_date"] == execution).all())
        self.assertTrue((result.trades["decision_date"] < result.trades["execution_date"]).all())

    def test_no_same_bar_information_leak(self):
        panel = synthetic_panel(10)
        first = panel.adjusted_close.index[0]
        targets = self._targets(panel)
        result = run_backtest(
            "timing", targets, panel, small_config(), start=str(first.date()),
            end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([first]),
        )
        self.assertTrue(result.trades.empty)

    def test_fees_include_directional_components(self):
        cost = CostScenario(slippage_bps=5)
        buy = cost_breakdown(100_000, "buy", cost)
        sell = cost_breakdown(100_000, "sell", cost)
        self.assertGreater(buy["stamp_duty"], 0)
        self.assertEqual(sell["stamp_duty"], 0)
        self.assertAlmostEqual(buy["total_cost"], 100_000 * cost.rate("buy"))

    def test_order_funding_never_overdraws_cash(self):
        panel = synthetic_panel(15)
        config = small_config(cost=replace(CostScenario(), slippage_bps=1000))
        result = run_backtest(
            "funding", self._targets(panel), panel, config,
            start=str(panel.adjusted_close.index[0].date()), end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([panel.adjusted_close.index[1]]),
        )
        self.assertGreaterEqual(result.daily["cash"].min(), -1e-6)

    def test_nav_equals_cash_plus_holdings(self):
        panel = synthetic_panel(15)
        result = run_backtest(
            "accounting", self._targets(panel), panel, small_config(),
            start=str(panel.adjusted_close.index[0].date()), end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([panel.adjusted_close.index[1]]),
        )
        # Holdings export contains weights; equity exposure times NAV is holdings value.
        reconstructed = result.daily["cash"] + result.daily["equity_exposure"] * result.daily["nav"]
        np.testing.assert_allclose(reconstructed, result.daily["nav"], rtol=1e-10, atol=1e-6)

    def test_no_trade_between_rebalances(self):
        panel = synthetic_panel(20)
        rebalance = panel.adjusted_close.index[2]
        result = run_backtest(
            "rebalance", self._targets(panel), panel, small_config(),
            start=str(panel.adjusted_close.index[0].date()), end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([rebalance]),
        )
        self.assertEqual(set(result.trades["execution_date"]), {rebalance})

    def test_turnover_matches_trade_notional(self):
        panel = synthetic_panel(20)
        result = run_backtest(
            "turnover", self._targets(panel), panel, small_config(),
            start=str(panel.adjusted_close.index[0].date()), end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([panel.adjusted_close.index[2]]),
        )
        row = result.daily.loc[panel.adjusted_close.index[2]]
        self.assertAlmostEqual(row["turnover"], row["gross_trade"] / 100_000, places=3)

    def test_missing_open_prevents_trade(self):
        panel = synthetic_panel(10)
        execution = panel.adjusted_close.index[2]
        panel.raw_open.loc[execution, "A"] = np.nan
        targets = pd.DataFrame(0.0, index=panel.adjusted_close.index, columns=panel.symbols)
        targets.loc[:, "A"] = 0.5
        result = run_backtest(
            "missing", targets, panel, small_config(),
            start=str(panel.adjusted_close.index[0].date()), end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([execution]),
        )
        self.assertTrue(result.trades.empty)

    def test_adjusted_prices_absorb_split_raw_prices_do_not(self):
        panel = synthetic_panel(10)
        date = panel.adjusted_close.index[5]
        panel.raw_open.loc[date:, "A"] /= 2
        panel.raw_close.loc[date:, "A"] /= 2
        panel.adjustment_factor.loc[date:, "A"] *= 2
        # Accounting returns use adjusted values, so the artificial raw split has no P&L effect.
        self.assertLess(abs(panel.overnight_returns.loc[date, "A"]), 0.01)
        self.assertNotEqual(panel.raw_open.loc[date, "A"], panel.adjusted_open.loc[date, "A"])

    def test_deterministic_backtest(self):
        panel = synthetic_panel(20)
        args = dict(
            strategy="deterministic", targets_at_close=self._targets(panel), panel=panel,
            config=small_config(), start=str(panel.adjusted_close.index[0].date()),
            end=str(panel.adjusted_close.index[-1].date()),
            rebalance_dates=pd.DatetimeIndex([panel.adjusted_close.index[2]]),
        )
        one = run_backtest(**args)
        two = run_backtest(**args)
        assert_frame_equal(one.daily, two.daily)
        assert_frame_equal(one.trades, two.trades)


class ContractTests(unittest.TestCase):
    def test_frozen_configuration_rejects_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frozen.json"
            config = small_config()
            config.freeze(path)
            with self.assertRaises(RuntimeError):
                replace(config, risk_free_rate=0.01).freeze(path)
            self.assertEqual(ResearchConfig.from_frozen(path).sha256(), config.sha256())

    def test_survivorship_warning_is_explicit(self):
        self.assertIn("not survivorship-bias-free", SURVIVORSHIP_WARNING)

    def test_real_data_contract_has_40_qualified_equities_and_provenance(self):
        root = Path(__file__).resolve().parents[3]
        config = ResearchConfig(manifest_path=str(root / "FREE_NSE_DATA_MANIFEST.json"))
        panel = load_research_panel(config)
        self.assertEqual(len(panel.symbols), 40)
        self.assertEqual(len(panel.provenance), 40)
        self.assertTrue(panel.provenance["sha256"].str.len().eq(64).all())
        self.assertEqual(str(panel.adjusted_close.index.min().date()), "2017-01-02")
        self.assertEqual(str(panel.adjusted_close.index.max().date()), "2025-12-31")

    def test_missing_sessions_are_not_silently_filled(self):
        panel = synthetic_panel(20)
        panel.adjusted_close.iloc[5, 0] = np.nan
        returns = panel.close_returns
        self.assertTrue(np.isnan(returns.iloc[5, 0]))
        self.assertTrue(np.isnan(returns.iloc[6, 0]))

    def test_hmm_exposure_preserves_long_only_constraints(self):
        weights = pd.DataFrame([[0.5, 0.5]], columns=["A", "B"])
        exposure = pd.Series([0.4])
        conditioned = apply_equity_exposure(weights, exposure)
        self.assertTrue((conditioned >= 0).all().all())
        self.assertLessEqual(conditioned.sum(axis=1).iloc[0], 1)


if __name__ == "__main__":
    unittest.main()
