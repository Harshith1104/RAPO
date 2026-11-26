import unittest
import numpy as np
import pandas as pd

from src.config import TRANSACTION_COST
from src.phase6 import (
    StrategySpec, _applied_from_decisions, hybrid_weights,
    optimize_two_asset, rebalance_due, shrink_covariance,
    simulate_applied_targets,
    validate_nested_boundaries,
)


class Phase6Tests(unittest.TestCase):
    def setUp(self):
        self.idx = pd.bdate_range("2025-01-01", periods=6)
        self.zero_returns = pd.DataFrame(0.0, index=self.idx,
            columns=["NIFTYBEES.NS", "GOLDBEES.NS"])

    def test_hybrid_formula_and_unit_sum(self):
        result = hybrid_weights([.5, .5], [.9, .1], .25)
        np.testing.assert_allclose(result, [.6, .4])
        self.assertAlmostEqual(result.sum(), 1.0)

    def test_optimizer_respects_allocation_limits(self):
        weights = optimize_two_asset([.30, .01], [[.02, 0], [0, .01]],
                                     bounds=(.20, .80))
        self.assertGreaterEqual(weights.min(), .20 - 1e-12)
        self.assertLessEqual(weights.max(), .80 + 1e-12)
        self.assertAlmostEqual(weights.sum(), 1.0)

    def test_no_trade_band_uses_drifted_actual_weight(self):
        targets = pd.DataFrame([[.53, .47]] * len(self.idx), index=self.idx,
            columns=["NIFTYBEES_weight", "GOLDBEES_weight"])
        blocked = simulate_applied_targets(self.zero_returns, targets,
                                           "daily", no_trade_band=.10)
        allowed = simulate_applied_targets(self.zero_returns, targets,
                                           "daily", no_trade_band=.05)
        self.assertEqual(blocked["trades"], 0)  # L1 distance is .06
        self.assertEqual(allowed["trades"], 1)

    def test_transaction_cost_and_turnover(self):
        targets = pd.DataFrame([[1., 0.]] * len(self.idx), index=self.idx,
            columns=["NIFTYBEES_weight", "GOLDBEES_weight"])
        result = simulate_applied_targets(self.zero_returns, targets, "daily", 0)
        self.assertAlmostEqual(result["turnover"].iloc[0], 1.0)
        self.assertAlmostEqual(result["costs"].iloc[0], TRANSACTION_COST)
        self.assertAlmostEqual(np.expm1(result["returns"].iloc[0]), -TRANSACTION_COST)

    def test_rebalancing_schedules(self):
        friday, monday = pd.Timestamp("2025-01-03"), pd.Timestamp("2025-01-06")
        self.assertTrue(rebalance_due(monday, friday, "weekly"))
        self.assertFalse(rebalance_due(pd.Timestamp("2025-01-07"), monday, "weekly"))
        self.assertTrue(rebalance_due(pd.Timestamp("2025-02-03"), monday, "monthly"))
        self.assertFalse(rebalance_due(pd.Timestamp("2025-01-31"), monday, "monthly"))

    def test_next_day_execution_shift(self):
        decisions = pd.DataFrame([[1,0],[0,1],[.5,.5]], index=self.idx[:3],
            columns=["NIFTYBEES_weight", "GOLDBEES_weight"])
        applied = _applied_from_decisions(decisions, self.idx[1:3])
        np.testing.assert_allclose(applied.iloc[0], [1,0])
        np.testing.assert_allclose(applied.iloc[1], [0,1])

    def test_covariance_shrinkage_is_psd_and_does_not_mutate_input(self):
        covariance = np.array([[.04, .03], [.03, .09]])
        original = covariance.copy()
        result = shrink_covariance(covariance, .5)
        np.testing.assert_array_equal(covariance, original)
        self.assertGreaterEqual(np.linalg.eigvalsh(result).min(), -1e-12)

    def test_fixed_seed_math_is_deterministic(self):
        args = ([.12, .08], [[.03, .01], [.01, .02]])
        np.testing.assert_array_equal(optimize_two_asset(*args),
                                      optimize_two_asset(*args))

    def test_spec_grid_identity_is_stable(self):
        a = StrategySpec("turnover", "weekly", .10, .002)
        b = StrategySpec("turnover", "weekly", .10, .002)
        self.assertEqual(a, b)
        self.assertEqual(a.key, b.key)

    def test_nested_windows_are_strictly_chronological(self):
        self.assertTrue(validate_nested_boundaries("2020-01-01", "2020-01-02",
                                                   "2020-06-30", "2020-07-01"))
        with self.assertRaises(ValueError):
            validate_nested_boundaries("2020-01-01", "2020-01-02",
                                       "2020-07-02", "2020-07-01")


if __name__ == "__main__":
    unittest.main()
