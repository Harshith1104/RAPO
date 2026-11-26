import unittest
import numpy as np
import pandas as pd

from src.allocation import (
    calculate_regime_return_moments, markowitz_optimize,
    predict_next_state_probabilities, predictive_return_moments,
)
from src.config import TRANSACTION_COST
from src.walk_forward import _benchmarks, _out_of_sample_strategy


class PredictiveAllocationTests(unittest.TestCase):
    def test_next_day_regime_probability_is_matrix_product(self):
        posterior = np.array([0.7, 0.3])
        transition = np.array([[0.9, 0.1], [0.2, 0.8]])
        actual = predict_next_state_probabilities(posterior, transition)
        np.testing.assert_allclose(actual, [0.69, 0.31])
        self.assertAlmostEqual(actual.sum(), 1.0)

    def test_predicted_return_and_total_covariance(self):
        p = np.array([0.25, 0.75])
        means = np.array([[0.01, 0.00], [0.00, 0.02]])
        covs = np.array([np.eye(2) * 0.001, np.eye(2) * 0.002])
        mu, covariance = predictive_return_moments(p, means, covs)
        np.testing.assert_allclose(mu, [0.0025, 0.015])
        self.assertTrue(np.all(np.linalg.eigvalsh(covariance) >= -1e-12))

    def test_regime_moments_only_use_supplied_training_rows(self):
        idx = pd.bdate_range('2020-01-01', periods=50)
        returns = pd.DataFrame({'NIFTYBEES.NS': np.arange(50) / 10000,
                                'GOLDBEES.NS': np.arange(50)[::-1] / 10000}, index=idx)
        states = pd.Series(np.arange(50) % 2, index=idx)
        means, _, counts = calculate_regime_return_moments(returns, states, 2)
        future = returns.copy()
        future.loc[pd.Timestamp('2030-01-01')] = [99, 99]
        means_again, _, _ = calculate_regime_return_moments(
            future.loc[idx], states, 2
        )
        np.testing.assert_allclose(means, means_again)
        np.testing.assert_array_equal(counts, [25, 25])

    def test_optimizer_weights_are_long_only_and_sum_to_one(self):
        weights = markowitz_optimize([0.1, 0.05], [[0.04, 0.01], [0.01, 0.02]])
        self.assertAlmostEqual(weights.sum(), 1.0)
        self.assertTrue(((weights >= 0) & (weights <= 1)).all())

    def test_execution_lag_and_transaction_cost(self):
        idx = pd.bdate_range('2025-01-01', periods=3)
        returns = pd.DataFrame(0.0, index=idx,
                               columns=['NIFTYBEES.NS', 'GOLDBEES.NS'])
        decisions = pd.DataFrame([[1, 0], [0, 1], [0, 1]], index=idx,
                                 columns=['NIFTYBEES_weight', 'GOLDBEES_weight'])
        log_net, _, turnover, applied = _out_of_sample_strategy(
            returns, decisions, idx[1:]
        )
        np.testing.assert_allclose(applied.iloc[0], [1, 0])
        self.assertAlmostEqual(turnover.iloc[0], 1.0)
        self.assertAlmostEqual(np.expm1(log_net.iloc[0]), -TRANSACTION_COST)

    def test_benchmarks_distinguish_buy_hold_and_rebalanced(self):
        idx = pd.bdate_range('2025-01-01', periods=2)
        simple = pd.DataFrame([[0.10, 0.0], [0.0, 0.10]], index=idx,
                              columns=['NIFTYBEES.NS', 'GOLDBEES.NS'])
        benchmarks = _benchmarks(np.log1p(simple))
        self.assertIn('Static 50-50', benchmarks)
        self.assertIn('Rebalanced 50-50', benchmarks)
        self.assertFalse(np.isclose(
            benchmarks['Static 50-50']['cumulative'].iloc[-1],
            benchmarks['Rebalanced 50-50']['cumulative'].iloc[-1],
        ))


if __name__ == '__main__':
    unittest.main()
