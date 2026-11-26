"""Tests of chronology using a controlled GaussianHMM-like training double.

The double tests walk-forward plumbing and anti-leakage invariants; it does
NOT replace a real hmmlearn model for production backtesting.
"""
import sys
import types
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd

# Work in CI even before installing hmmlearn (real production requires it).
try:
    import hmmlearn.hmm
except ImportError:
    hmm_mod = types.ModuleType('hmmlearn')
    hmm_hmm_mod = types.ModuleType('hmmlearn.hmm')
    hmm_hmm_mod.GaussianHMM = object
    hmm_mod.hmm = hmm_hmm_mod
    sys.modules['hmmlearn'] = hmm_mod
    sys.modules['hmmlearn.hmm'] = hmm_hmm_mod

from src import walk_forward as w


class FakeGaussian:
    def __init__(self, n_states, n_feats):
        self.means_ = np.array([np.full(n_feats, offset) for offset in
                                np.linspace(-0.9, 0.9, n_states)])
        self.covars_ = np.stack([np.diag(np.ones(n_feats)) for _ in range(n_states)])
        self.transmat_ = np.eye(n_states) * .8 + (np.ones((n_states, n_states)) / n_states) * .2

    def predict_proba(self, x):
        # Deterministic training-last posterior; no future test information.
        scores = -np.abs(x[:, 0, None] - self.means_[:, 0][None, :])
        scores -= scores.max(axis=1, keepdims=True)
        p = np.exp(scores)
        return p / p.sum(axis=1, keepdims=True)


def fake_train_hmm(feat, n_states, **kwargs):
    from sklearn.preprocessing import StandardScaler
    x = StandardScaler().fit_transform(feat[['log_return', 'rolling_vol', 'trend']])
    states = (np.arange(len(x)) * n_states // max(len(x), 1)) % n_states
    # Repeated state sequence guarantees each regime has sufficient past data.
    states = np.arange(len(x)) % n_states
    frame = feat.copy()
    frame['state'] = states
    probs = FakeGaussian(n_states, 3).predict_proba(x)
    for j in range(n_states):
        frame[f'state_{j}_prob'] = probs[:, j]
    return FakeGaussian(n_states, 3), frame


class WalkForwardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(3)
        idx = pd.bdate_range('2015-01-01', periods=900)
        gains = rng.normal([.0003, .0002], [.01, .008], size=(900, 2))
        cls.price = pd.DataFrame(100 * np.exp(gains.cumsum(axis=0)),
                                 index=idx, columns=['NIFTYBEES.NS', 'GOLDBEES.NS'])

    def _run(self, price):
        with patch.object(w, 'train_hmm', side_effect=fake_train_hmm):
            with patch.object(w, 'calculate_regime_mvo_weights') as mvo:
                # In this test the MVO stays constant; HMM inference is still causal.
                mvo.side_effect = lambda result, labels, returns, n_states: {
                    name: np.array([.80, .20]) if name == 'Bull' else
                    np.array([.20, .80]) if name == 'Bear' else np.array([.50, .50])
                    for name in labels.values()
                }
                return w.run_walk_forward(price, initial_train_end='2016-07-01',
                                          retrain_every=120, verbose=False)

    def test_no_future_changes_past_results(self):
        a = self._run(self.price)
        revised = self.price.copy()
        boundary = revised.index[750]
        # Modify ONLY future prices, which can affect future test returns,
        # but must not affect earlier weights/returns/probabilities.
        revised.loc[boundary:, 'NIFTYBEES.NS'] *= np.linspace(1, 1.2, len(revised.loc[boundary:]))
        b = self._run(revised)
        for column in a.curves.columns:
            pd.testing.assert_series_equal(a.curves.loc[a.curves.index < boundary, column],
                                           b.curves.loc[b.curves.index < boundary, column])
        pd.testing.assert_frame_equal(a.weights_2.loc[a.weights_2.index < boundary],
                                      b.weights_2.loc[b.weights_2.index < boundary])
        pd.testing.assert_frame_equal(a.weights_3.loc[a.weights_3.index < boundary],
                                      b.weights_3.loc[b.weights_3.index < boundary])

    def test_first_oos_is_after_initial_training_cutoff(self):
        r = self._run(self.price)
        self.assertGreater(r.first_test_date, pd.Timestamp('2016-07-01'))
        self.assertEqual(r.audit.iloc[0].train_end,
                         self.price.index[self.price.index <= '2016-07-01'][-1])
        self.assertTrue(r.weights_2.index.equals(r.curves.index))
        self.assertTrue(r.weights_3.index.equals(r.curves.index))
        self.assertTrue(np.allclose(r.weights_2.sum(axis=1), 1.0))
        self.assertTrue(np.allclose(r.weights_3.sum(axis=1), 1.0))
        self.assertTrue(np.isfinite(r.curves.to_numpy()).all())

    def test_applied_returns_use_previous_day_decision(self):
        idx = pd.bdate_range('2026-01-01', periods=4)
        r = pd.DataFrame({'NIFTYBEES.NS':np.log([1.01,1.00,1.02,0.99]),
                          'GOLDBEES.NS':np.log([1.00,1.02,1.00,1.02])}, index=idx)
        signals = pd.DataFrame({'NIFTYBEES_weight':[1.,0.,1.,1.],
                                'GOLDBEES_weight':[0.,1.,0.,0.]}, index=idx)
        _, _, turnover, applied = w._out_of_sample_strategy(r, signals, idx[1:])
        np.testing.assert_allclose(applied.iloc[0].values, [1.,0.])
        np.testing.assert_allclose(applied.iloc[1].values, [0.,1.])
        self.assertAlmostEqual(turnover.iloc[0], 1.)  # neutral -> all equity
        self.assertAlmostEqual(turnover.iloc[1], 2.)  # full switch


if __name__ == '__main__':
    unittest.main()
