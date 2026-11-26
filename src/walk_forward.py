"""Causal, expanding-window out-of-sample HMM + Markowitz backtest.

Information set at decision date t:
  * prices/features up to and including t, NEVER later observations
  * HMM, StandardScaler and regime MVO fitted at the most recent cutoff <= t
  * filtered probabilities p(z_t | x_{<=t}), NEVER smoothed test probabilities
Decision at close t is executed for close(t)->close(t+1) returns.
"""

from dataclasses import dataclass
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from sklearn.preprocessing import StandardScaler

from src.config import (
    MARKET_TICKER, TICKERS, ROLLING_VOL_WINDOW, TRANSACTION_COST,
    CONFIDENCE_THRESHOLD_2_STATE, CONFIDENCE_THRESHOLD_3_STATE,
    NO_TRADE_BAND,
)
from src.hmm_model import (
    train_hmm, get_state_statistics, label_2_state_model, label_3_state_model,
)
from src.allocation import (
    calculate_regime_mvo_weights, confidence_adjustment, identify_states,
    calculate_regime_return_moments, predictive_markowitz_weights,
)
from src.model_selection import build_metrics_table, add_model_selection_score


@dataclass
class WalkForwardResult:
    metrics: pd.DataFrame
    curves: pd.DataFrame
    daily_returns: pd.DataFrame
    weights_2: pd.DataFrame
    weights_3: pd.DataFrame
    filtered_probabilities_2: pd.DataFrame
    filtered_probabilities_3: pd.DataFrame
    predictive_weights_2: pd.DataFrame
    predictive_weights_3: pd.DataFrame
    predicted_probabilities_2: pd.DataFrame
    predicted_probabilities_3: pd.DataFrame
    audit: pd.DataFrame
    first_test_date: pd.Timestamp
    last_test_date: pd.Timestamp


def prepare_causal_features(prices):
    """Rolling features only. No full-sample quantile clipping or return exclusions.

    Fixed prior bounds cap MODEL inputs, not realized investable asset returns.
    It is permissible to compute backward-looking rolling values on the whole
    price series, because each day's feature depends only on dates <= that day.
    """
    prices = prices.loc[:, TICKERS].sort_index().astype(float).dropna()
    if not prices.index.is_unique:
        raise ValueError('Price index must have unique timestamps.')
    if (prices <= 0).any().any():
        raise ValueError('Price series contains non-positive prices.')
    log_returns = np.log(prices / prices.shift(1))
    market = log_returns[MARKET_TICKER]
    features = pd.DataFrame(index=prices.index)
    features['log_return'] = market.clip(lower=-0.20, upper=0.20)
    features['rolling_vol'] = market.rolling(ROLLING_VOL_WINDOW).std()
    features['trend'] = market.rolling(ROLLING_VOL_WINDOW).mean()
    features['drawdown'] = prices[MARKET_TICKER] / prices[MARKET_TICKER].rolling(60).max() - 1
    features = features.replace([np.inf, -np.inf], np.nan).dropna()
    # Never exclude test days due to their realized price move.
    asset_returns = log_returns.loc[features.index, TICKERS].replace([np.inf, -np.inf], np.nan)
    valid = asset_returns.notna().all(axis=1)
    return features.loc[valid], asset_returns.loc[valid]


def _emission_log_likelihood(model, scaled_features):
    """GaussianHMM diagonal-covariance emissions, independent of private APIs."""
    means = np.asarray(model.means_, dtype=float)
    covars = np.asarray(model.covars_, dtype=float)
    if covars.ndim == 3:
        covars = np.diagonal(covars, axis1=1, axis2=2)
    if covars.shape != means.shape:
        raise ValueError(f'Unexpected GaussianHMM covariance shape {covars.shape}')
    covars = np.maximum(covars, 1e-8)
    x = np.asarray(scaled_features, dtype=float)
    term = ((x[:, None, :] - means[None, :, :]) ** 2) / covars[None, :, :]
    return -0.5 * (np.log(2.0 * np.pi * covars)[None, :, :] + term).sum(axis=2)


def _filtered_test_probabilities(model, train_scaled, test_scaled):
    """Forward filtering, never Viterbi or forward-backward on test segment."""
    # The final posterior on training data is filtered (there is no later
    # training observation after its final timestamp). No test data is used.
    alpha = np.asarray(model.predict_proba(train_scaled)[-1], dtype=float)
    if not np.isfinite(alpha).all() or alpha.sum() <= 0:
        raise ValueError('HMM produced an invalid final training posterior.')
    alpha = np.maximum(alpha, 1e-300)
    alpha /= alpha.sum()
    log_transition = np.log(np.maximum(np.asarray(model.transmat_, dtype=float), 1e-300))
    log_emissions = _emission_log_likelihood(model, test_scaled)
    results = []
    for log_emission in log_emissions:
        # Exact zeros can arise from exp underflow in an extremely unlikely
        # state; the 1e-300 floor is numerical log-domain protection only.
        log_alpha = logsumexp(np.log(np.maximum(alpha, 1e-300))[:, None]
                              + log_transition, axis=0) + log_emission
        log_alpha -= logsumexp(log_alpha)
        alpha = np.exp(log_alpha)
        results.append(alpha.copy())
    return np.asarray(results)


def _allocation(probabilities, regime_weights, labels, n_states):
    state_names = identify_states(labels, n_states)
    raw = np.zeros(len(TICKERS), dtype=float)
    for name, state_id in state_names.items():
        raw += float(probabilities[state_id]) * regime_weights[name]
    threshold = CONFIDENCE_THRESHOLD_2_STATE if n_states == 2 else CONFIDENCE_THRESHOLD_3_STATE
    return confidence_adjustment(raw, float(np.max(probabilities)), threshold)


def _no_trade_band_series(proposed):
    """Apply band forward in time, never peeking at later target weights."""
    out = proposed.sort_index().copy()
    current = np.array([0.50, 0.50], dtype=float)
    for t in out.index:
        proposed_t = out.loc[t].to_numpy(dtype=float)
        if np.abs(proposed_t - current).sum() >= NO_TRADE_BAND:
            current = proposed_t
        out.loc[t] = current
    return out


def _out_of_sample_strategy(asset_returns, decision_weights, test_index):
    """Weights decided at close(t-1) earn date-t returns; charge trade at t."""
    # Include final training-day signal, which earns FIRST out-of-sample return.
    applied = decision_weights.shift(1).reindex(test_index)
    if applied.isna().any().any():
        missing = applied.index[applied.isna().any(axis=1)]
        raise AssertionError(f'Missing prior-day trade decision for {missing[:3].tolist()}')
    prev = applied.shift(1)
    if len(prev):
        prev.iloc[0] = [0.50, 0.50]  # initial equal-weight reference
    turnover = (applied - prev).abs().sum(axis=1)
    # Exact arithmetic portfolio daily return; original asset_returns are logs.
    simple_asset_returns = np.expm1(asset_returns.reindex(test_index).to_numpy(dtype=float))
    gross_simple = (applied.to_numpy(dtype=float) * simple_asset_returns).sum(axis=1)
    net_simple = gross_simple - TRANSACTION_COST * turnover.to_numpy()
    if np.any(net_simple <= -1):
        raise ValueError('Loss exceeded portfolio wealth')
    log_net = pd.Series(np.log1p(net_simple), index=test_index)
    curve = (1 + pd.Series(net_simple, index=test_index)).cumprod()
    return log_net, curve, turnover, applied


def _benchmarks(asset_returns):
    """Buy-and-hold assets, initial 50/50 buy-and-hold, and daily 50/50."""
    cumulative_assets = np.exp(asset_returns.cumsum())
    levels = {
        'Static 50-50': 0.5 * cumulative_assets[TICKERS[0]] + 0.5 * cumulative_assets[TICKERS[1]],
        'NIFTY Buy & Hold': cumulative_assets[TICKERS[0]],
        'GOLD Buy & Hold': cumulative_assets[TICKERS[1]],
    }
    result = {}
    for name, curve in levels.items():
        previous_level = curve.shift(1).fillna(1.0)
        result[name] = {'returns': np.log(curve / previous_level), 'cumulative': curve}
    # A maintained equal-weight portfolio is different from initial 50/50 B&H.
    # Turnover is measured against weights drifted by the previous day's move.
    simple = np.expm1(asset_returns)
    target = np.array([0.5, 0.5])
    net, turns, costs = [], [], []
    pretrade = target.copy()
    for row in simple.to_numpy(dtype=float):
        turn = float(np.abs(target - pretrade).sum())
        cost = TRANSACTION_COST * turn
        portfolio_return = float(target @ row - cost)
        net.append(portfolio_return); turns.append(turn); costs.append(cost)
        grown = target * (1 + row)
        pretrade = grown / grown.sum()
    net = pd.Series(net, index=asset_returns.index)
    result['Rebalanced 50-50'] = {
        'returns': np.log1p(net), 'cumulative': (1 + net).cumprod(),
        'turnover': pd.Series(turns, index=asset_returns.index),
        'costs': pd.Series(costs, index=asset_returns.index),
    }
    return result


def run_walk_forward(
    prices, initial_train_end='2017-12-31', retrain_every=126,
    n_initializations=3, max_iterations=250, verbose=True,
):
    """True walk-forward evaluation: expanding training, contiguous test folds.

    Refit every ``retrain_every`` trading days using *all* available historical
    data up to the fold cutoff. No information from any test date is used for
    fitting, regime labeling, scaling, or MVO estimation.
    """
    if retrain_every < 1 or n_initializations < 1 or max_iterations < 1:
        raise ValueError('retrain_every, n_initializations, max_iterations must be positive')
    features, returns = prepare_causal_features(prices)
    first_test_pos = int(features.index.searchsorted(pd.Timestamp(initial_train_end), side='right'))
    if first_test_pos < 252 or first_test_pos >= len(features):
        raise ValueError('Need >=252 past feature days and >=1 unseen test day; adjust training cutoff.')

    proposals = {2: {}, 3: {}}
    predictive_proposals = {2: {}, 3: {}}
    posterior_rows = {2: {}, 3: {}}
    predicted_rows = {2: {}, 3: {}}
    fold_audit = []
    columns = ['log_return', 'rolling_vol', 'trend']
    n_folds = (len(features) - first_test_pos + retrain_every - 1) // retrain_every

    for fold_id, start in enumerate(range(first_test_pos, len(features), retrain_every), 1):
        end = min(start + retrain_every, len(features))
        train = features.iloc[:start].copy()
        test = features.iloc[start:end].copy()
        train_end_day = features.index[start - 1]
        if verbose:
            print(f'Fold {fold_id}/{n_folds}: fit THROUGH {train_end_day.date()}; '
                  f'test {test.index[0].date()} - {test.index[-1].date()}')
        for n_states in (2, 3):
            model, train_result = train_hmm(
                train, n_states, n_initializations=n_initializations,
                max_iterations=max_iterations,
            )
            summary = get_state_statistics(train_result)
            labels = label_2_state_model(summary) if n_states == 2 else label_3_state_model(summary)
            # ALL covariance, return and state calculations use TRAIN-ONLY dates.
            regime_weights = calculate_regime_mvo_weights(
                train_result, labels, returns.loc[train.index], n_states=n_states,
            )
            state_means, state_covariances, state_counts = calculate_regime_return_moments(
                returns.loc[train.index], train_result['state'], n_states
            )
            scaler = StandardScaler().fit(train[columns])  # training only
            scaled_train = scaler.transform(train[columns])
            scaled_test = scaler.transform(test[columns])
            prob_test = _filtered_test_probabilities(model, scaled_train, scaled_test)
            prob_train_last = model.predict_proba(scaled_train)[-1]

            # At the train/test boundary, recompute trade signal using all data
            # through training cutoff. Overwriting the earlier fold's proposal
            # for this same date is legal (date is now observed).
            proposals[n_states][train_end_day] = _allocation(
                prob_train_last, regime_weights, labels, n_states,
            )
            threshold = (CONFIDENCE_THRESHOLD_2_STATE if n_states == 2
                         else CONFIDENCE_THRESHOLD_3_STATE)
            predictive_proposals[n_states][train_end_day], next_p, _ = (
                predictive_markowitz_weights(
                    prob_train_last, model.transmat_, state_means,
                    state_covariances, threshold
                )
            )
            predicted_rows[n_states][train_end_day] = next_p
            for dt, pr in zip(test.index, prob_test):
                proposals[n_states][dt] = _allocation(pr, regime_weights, labels, n_states)
                posterior_rows[n_states][dt] = pr
                predictive_proposals[n_states][dt], next_p, _ = predictive_markowitz_weights(
                    pr, model.transmat_, state_means, state_covariances, threshold
                )
                predicted_rows[n_states][dt] = next_p

        fold_audit.append({
            'fold': fold_id,
            'train_start': train.index[0], 'train_end': train_end_day,
            'test_start': test.index[0], 'test_end': test.index[-1],
            'training_days': len(train), 'unseen_test_days': len(test),
        })

    test_index = features.index[first_test_pos:]
    model_results = {}
    weights_output = {}
    probs_output = {}
    predictive_weights_output = {}
    predicted_probs_output = {}
    full_curves = pd.DataFrame(index=test_index)
    full_returns = pd.DataFrame(index=test_index)
    for n_states in (2, 3):
        proposed = pd.DataFrame.from_dict(
            proposals[n_states], orient='index',
            columns=['NIFTYBEES_weight', 'GOLDBEES_weight'],
        ).sort_index()
        weights_output[n_states] = _no_trade_band_series(proposed)
        log_r, curve, turnover, applied = _out_of_sample_strategy(
            returns, weights_output[n_states], test_index,
        )
        name = f'{n_states}-State Confidence HMM'
        model_results[name] = {'returns': log_r, 'cumulative': curve, 'turnover': turnover}
        model_results[name]['costs'] = TRANSACTION_COST * turnover
        full_curves[name] = curve
        full_returns[name] = log_r
        probs_output[n_states] = pd.DataFrame.from_dict(
            posterior_rows[n_states], orient='index',
            columns=[f'state_{i}_filtered_prob' for i in range(n_states)],
        ).sort_index()
        # Store actual invested weights on the return date, not decision signals.
        weights_output[n_states] = applied

        predictive = pd.DataFrame.from_dict(
            predictive_proposals[n_states], orient='index',
            columns=['NIFTYBEES_weight', 'GOLDBEES_weight'],
        ).sort_index()
        predictive = _no_trade_band_series(predictive)
        pred_log_r, pred_curve, pred_turnover, pred_applied = _out_of_sample_strategy(
            returns, predictive, test_index,
        )
        pred_name = f'Predictive {n_states}-State HMM-MVO'
        model_results[pred_name] = {
            'returns': pred_log_r, 'cumulative': pred_curve,
            'turnover': pred_turnover, 'costs': TRANSACTION_COST * pred_turnover,
        }
        full_curves[pred_name] = pred_curve
        full_returns[pred_name] = pred_log_r
        predictive_weights_output[n_states] = pred_applied
        predicted_probs_output[n_states] = pd.DataFrame.from_dict(
            predicted_rows[n_states], orient='index',
            columns=[f'state_{i}_next_prob' for i in range(n_states)],
        ).sort_index()

    for name, perf in _benchmarks(returns.loc[test_index]).items():
        model_results[name] = perf
        full_curves[name] = perf['cumulative']
        full_returns[name] = perf['returns']

    metrics = add_model_selection_score(build_metrics_table(model_results))
    return WalkForwardResult(
        metrics=metrics, curves=full_curves, daily_returns=full_returns,
        weights_2=weights_output[2], weights_3=weights_output[3],
        filtered_probabilities_2=probs_output[2],
        filtered_probabilities_3=probs_output[3],
        predictive_weights_2=predictive_weights_output[2],
        predictive_weights_3=predictive_weights_output[3],
        predicted_probabilities_2=predicted_probs_output[2],
        predicted_probabilities_3=predicted_probs_output[3],
        audit=pd.DataFrame(fold_audit),
        first_test_date=test_index[0], last_test_date=test_index[-1],
    )
