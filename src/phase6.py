"""Phase 6 nested walk-forward research engine.

This module is intentionally separate from the Phase 5 implementation.  It
adds drift-aware execution and nested parameter selection without changing the
reproducible Phase 5 baseline.
"""
from dataclasses import dataclass, asdict
from itertools import product
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from src.config import (
    TICKERS, TRADING_DAYS, TRANSACTION_COST, RISK_AVERSION,
    CONFIDENCE_THRESHOLD_2_STATE, CONFIDENCE_THRESHOLD_3_STATE,
    PHASE6_INNER_VALIDATION_DAYS, PHASE6_DRAWDOWN_LIMIT,
    PHASE6_REBALANCE_FREQUENCIES, PHASE6_NO_TRADE_BANDS,
    PHASE6_TURNOVER_PENALTIES, PHASE6_RETURN_SHRINKAGES,
    PHASE6_COVARIANCE_SHRINKAGES, PHASE6_WEIGHT_BOUNDS,
    PHASE6_RISK_AVERSIONS, PHASE6_FIXED_HYBRID_STRENGTHS,
    PHASE6_CONFIDENCE_QUANTILE, PHASE6_UTILITY_UNCERTAINTY_Z,
)
from src.hmm_model import train_hmm, get_state_statistics, label_2_state_model, label_3_state_model
from src.allocation import (
    calculate_regime_mvo_weights, calculate_regime_return_moments,
    predictive_return_moments, predict_next_state_probabilities,
    confidence_adjustment,
)
from src.walk_forward import prepare_causal_features, _filtered_test_probabilities, _allocation
from src.model_selection import calculate_metrics, build_metrics_table


@dataclass(frozen=True)
class StrategySpec:
    family: str
    frequency: str = "daily"
    no_trade_band: float = 0.05
    turnover_penalty: float = 0.0
    return_shrinkage: float = 0.0
    covariance_shrinkage: float = 0.0
    min_weight: float = 0.0
    max_weight: float = 1.0
    risk_aversion: float = RISK_AVERSION
    hybrid_method: str = "none"
    hybrid_strength: float = 1.0

    @property
    def key(self):
        bits = [self.family, f"freq={self.frequency}", f"band={self.no_trade_band:.2f}"]
        if self.turnover_penalty: bits.append(f"turn={self.turnover_penalty:g}")
        if self.return_shrinkage: bits.append(f"muShrink={self.return_shrinkage:.2f}")
        if self.covariance_shrinkage: bits.append(f"covShrink={self.covariance_shrinkage:.2f}")
        if (self.min_weight, self.max_weight) != (0.0, 1.0):
            bits.append(f"bounds={self.min_weight:.2f}-{self.max_weight:.2f}")
        if self.risk_aversion != RISK_AVERSION: bits.append(f"risk={self.risk_aversion:g}")
        if self.hybrid_method != "none":
            bits.append(f"hybrid={self.hybrid_method}")
            if self.hybrid_method == "fixed": bits.append(f"lambda={self.hybrid_strength:.2f}")
        return "|".join(bits)


def experiment_grids():
    a = [StrategySpec("turnover", f, b, p) for f, b, p in product(
        PHASE6_REBALANCE_FREQUENCIES, PHASE6_NO_TRADE_BANDS,
        PHASE6_TURNOVER_PENALTIES)]
    baseline = StrategySpec("robust")
    b = [baseline]
    b += [StrategySpec("robust", return_shrinkage=x) for x in PHASE6_RETURN_SHRINKAGES[1:]]
    b += [StrategySpec("robust", covariance_shrinkage=x) for x in PHASE6_COVARIANCE_SHRINKAGES[1:]]
    b += [StrategySpec("robust", min_weight=lo, max_weight=hi)
          for lo, hi in PHASE6_WEIGHT_BOUNDS[1:]]
    b += [StrategySpec("robust", risk_aversion=x) for x in PHASE6_RISK_AVERSIONS
          if x != RISK_AVERSION]
    c = [StrategySpec("hybrid", hybrid_method="fixed", hybrid_strength=x)
         for x in PHASE6_FIXED_HYBRID_STRENGTHS]
    c += [StrategySpec("hybrid", hybrid_method="confidence"),
          StrategySpec("hybrid", hybrid_method="utility")]
    return {"turnover": a, "robust": b, "hybrid": c}


def shrink_covariance(covariance, strength):
    """PSD-preserving shrinkage toward the diagonal, using training moments only."""
    cov = np.asarray(covariance, dtype=float)
    if not 0 <= strength <= 1:
        raise ValueError("Covariance shrinkage must be in [0, 1].")
    target = np.diag(np.maximum(np.diag(cov), 0.0))
    shrunk = (1 - strength) * cov + strength * target
    shrunk = (shrunk + shrunk.T) / 2
    eigen_min = np.linalg.eigvalsh(shrunk).min()
    if eigen_min < 0:
        shrunk += np.eye(len(shrunk)) * (-eigen_min + 1e-12)
    return shrunk


def optimize_two_asset(mu, covariance, risk_aversion=RISK_AVERSION,
                       bounds=(0.0, 1.0), previous=None, turnover_penalty=0.0):
    """Exact candidate solution for concave two-asset quadratic utility + L1 cost."""
    mu = np.asarray(mu, dtype=float); cov = np.asarray(covariance, dtype=float)
    lo, hi = bounds
    if not (0 <= lo <= hi <= 1 and lo <= 0.5 <= hi):
        raise ValueError("Infeasible two-asset bounds.")
    a = cov[0, 0] - 2 * cov[0, 1] + cov[1, 1]
    b = 2 * (cov[0, 1] - cov[1, 1])
    dmu = mu[0] - mu[1]
    prev_x = 0.5 if previous is None else float(previous[0])
    candidates = [lo, hi, float(np.clip(prev_x, lo, hi))]
    if a > 1e-14 and risk_aversion > 0:
        for sign in (-1.0, 1.0):
            x = (dmu - risk_aversion * b - 2 * turnover_penalty * sign) / (2 * risk_aversion * a)
            if lo <= x <= hi and (x - prev_x) * sign >= -1e-12:
                candidates.append(float(x))
    def utility(x):
        w = np.array([x, 1 - x])
        return float(w @ mu - risk_aversion * (w @ cov @ w)
                     - turnover_penalty * np.abs(w - np.array([prev_x, 1-prev_x])).sum())
    x = max(candidates, key=utility)
    return np.array([x, 1 - x])


def hybrid_weights(static_weights, hmm_weights, tactical_strength):
    strength = float(np.clip(tactical_strength, 0, 1))
    result = (1 - strength) * np.asarray(static_weights) + strength * np.asarray(hmm_weights)
    return result / result.sum()


def rebalance_due(date, previous_date, frequency):
    if previous_date is None or frequency == "daily": return True
    if frequency == "weekly":
        return tuple(date.isocalendar()[:2]) != tuple(previous_date.isocalendar()[:2])
    if frequency == "monthly": return (date.year, date.month) != (previous_date.year, previous_date.month)
    raise ValueError(f"Unknown rebalancing frequency: {frequency}")


def simulate_applied_targets(asset_log_returns, targets, frequency="daily",
                             no_trade_band=0.0):
    """Trade toward targets, charge costs, and drift actual holdings with prices.

    The no-trade rule is L1(target - pretrade_actual) >= band.  Targets are
    already lagged decisions for the return date supplied by the caller.
    """
    idx = asset_log_returns.index.intersection(targets.index)
    simple = np.expm1(asset_log_returns.loc[idx, TICKERS])
    targets = targets.loc[idx, ["NIFTYBEES_weight", "GOLDBEES_weight"]]
    actual = np.array([0.5, 0.5]); previous_date = None; wealth = 1.0
    net, curves, turns, costs, actual_rows, trades = [], [], [], [], [], []
    for dt in idx:
        target = targets.loc[dt].to_numpy(dtype=float)
        turn = 0.0
        if rebalance_due(dt, previous_date, frequency):
            required = float(np.abs(target - actual).sum())
            if required + 1e-12 >= no_trade_band:
                turn = required; actual = target.copy()
        cost = TRANSACTION_COST * turn
        row = simple.loc[dt].to_numpy(dtype=float)
        gross = float(actual @ row)
        daily_net = gross - cost
        wealth *= 1 + daily_net
        grown = actual * (1 + row)
        actual = grown / grown.sum()
        net.append(daily_net); curves.append(wealth); turns.append(turn); costs.append(cost)
        actual_rows.append(actual.copy()); trades.append(int(turn > 1e-12))
        previous_date = dt
    columns = ["NIFTYBEES_weight", "GOLDBEES_weight"]
    return {
        "returns": pd.Series(np.log1p(net), index=idx),
        "cumulative": pd.Series(curves, index=idx),
        "turnover": pd.Series(turns, index=idx),
        "costs": pd.Series(costs, index=idx),
        "actual_weights": pd.DataFrame(actual_rows, index=idx, columns=columns),
        "trades": int(sum(trades)),
    }


def _fit_context(features, returns, n_states, n_initializations, max_iterations):
    model, result = train_hmm(features, n_states, n_initializations=n_initializations,
                              max_iterations=max_iterations)
    summary = get_state_statistics(result)
    labels = label_2_state_model(summary) if n_states == 2 else label_3_state_model(summary)
    regime_weights = calculate_regime_mvo_weights(result, labels, returns.loc[features.index], n_states)
    means, covs, counts = calculate_regime_return_moments(
        returns.loc[features.index], result["state"], n_states)
    columns = ["log_return", "rolling_vol", "trend"]
    scaler = StandardScaler().fit(features[columns])
    scaled = scaler.transform(features[columns])
    posterior = model.predict_proba(scaled)
    predicted_train = posterior @ model.transmat_
    return {
        "n_states": n_states,
        "model": model, "result": result, "labels": labels,
        "regime_weights": regime_weights, "means": means, "covs": covs,
        "counts": counts, "overall_mean": returns.loc[features.index].mean().to_numpy(),
        "scaler": scaler, "scaled_train": scaled, "last_posterior": posterior[-1],
        "confidence_cutoff": float(np.quantile(predicted_train.max(axis=1),
                                                PHASE6_CONFIDENCE_QUANTILE)),
        "n_training": len(features),
    }


def _forecast_frame(context, future_features):
    columns = ["log_return", "rolling_vol", "trend"]
    scaled_test = context["scaler"].transform(future_features[columns])
    filtered = _filtered_test_probabilities(context["model"], context["scaled_train"], scaled_test)
    index = future_features.index
    posteriors = np.vstack([context["last_posterior"], filtered])
    decision_index = index.insert(0, context["result"].index[-1])
    rows = []
    for dt, posterior in zip(decision_index, posteriors):
        next_p = predict_next_state_probabilities(posterior, context["model"].transmat_)
        mu, cov = predictive_return_moments(next_p, context["means"], context["covs"])
        original = _allocation(posterior, context["regime_weights"], context["labels"], len(next_p))
        rows.append({"date": dt, "posterior": posterior, "next_p": next_p,
                     "mu": mu, "cov": cov, "original": original})
    return rows


def _targets_for_spec(forecasts, context, spec):
    previous = np.array([0.5, 0.5]); values = []
    threshold = context["confidence_cutoff"]
    for row in forecasts:
        mu = ((1 - spec.return_shrinkage) * row["mu"]
              + spec.return_shrinkage * context["overall_mean"])
        cov = shrink_covariance(row["cov"], spec.covariance_shrinkage)
        annual_mu, annual_cov = mu * TRADING_DAYS, cov * TRADING_DAYS
        hmm = optimize_two_asset(annual_mu, annual_cov, spec.risk_aversion,
                                 (spec.min_weight, spec.max_weight), previous,
                                 spec.turnover_penalty)
        confidence_threshold = (CONFIDENCE_THRESHOLD_2_STATE
                                if context["n_states"] == 2
                                else CONFIDENCE_THRESHOLD_3_STATE)
        hmm = confidence_adjustment(hmm, float(row["next_p"].max()),
                                    confidence_threshold)
        if spec.hybrid_method == "fixed":
            strength = spec.hybrid_strength
        elif spec.hybrid_method == "confidence":
            confidence = float(row["next_p"].max())
            strength = np.clip((confidence - threshold) / max(1 - threshold, 1e-12), 0, 1)
        elif spec.hybrid_method == "utility":
            static = np.array([0.5, 0.5]); delta = hmm - static
            advantage = (hmm @ annual_mu - spec.risk_aversion * hmm @ annual_cov @ hmm
                         - (static @ annual_mu - spec.risk_aversion * static @ annual_cov @ static)
                         - TRANSACTION_COST * np.abs(hmm - previous).sum())
            uncertainty = PHASE6_UTILITY_UNCERTAINTY_Z * np.sqrt(
                max(delta @ annual_cov @ delta, 0) / max(context["n_training"], 1))
            strength = np.clip((advantage - uncertainty) / max(abs(advantage) + uncertainty, 1e-12), 0, 1)
        else:
            strength = 1.0
        target = hybrid_weights([0.5, 0.5], hmm, strength)
        values.append(target); previous = target
    return pd.DataFrame(values, index=[r["date"] for r in forecasts],
                        columns=["NIFTYBEES_weight", "GOLDBEES_weight"])


def _applied_from_decisions(decisions, test_index):
    applied = decisions.shift(1).reindex(test_index)
    if applied.isna().any().any(): raise AssertionError("Missing prior-date Phase 6 decision.")
    return applied


def _select_spec(candidates, forecasts, context, validation_returns):
    scored = []
    for spec in candidates:
        decisions = _targets_for_spec(forecasts, context, spec)
        applied = _applied_from_decisions(decisions, validation_returns.index)
        perf = simulate_applied_targets(validation_returns, applied, spec.frequency,
                                        spec.no_trade_band)
        metrics = calculate_metrics(perf["returns"], perf["cumulative"],
                                    perf["turnover"], perf["costs"])
        scored.append((spec, metrics))
    feasible = [x for x in scored if x[1]["Max Drawdown"] >= PHASE6_DRAWDOWN_LIMIT]
    pool = feasible or scored
    return max(pool, key=lambda x: (np.nan_to_num(x[1]["Sharpe Ratio"], nan=-np.inf),
                                    x[1]["Annual Return"]))[0], scored


def validate_nested_boundaries(inner_train_end, inner_validation_start,
                               inner_validation_end, outer_test_start):
    """Fail closed if an inner/outer chronology could contaminate selection."""
    values = map(pd.Timestamp, (inner_train_end, inner_validation_start,
                                inner_validation_end, outer_test_start))
    train_end, validation_start, validation_end, test_start = values
    if not (train_end < validation_start <= validation_end < test_start):
        raise ValueError("Nested validation boundaries are not strictly chronological.")
    return True


def _benchmark_results(returns):
    simple = np.expm1(returns[TICKERS]); growth = (1 + simple).cumprod()
    out = {}
    for ticker, name in zip(TICKERS, ["NIFTY Buy & Hold", "GOLD Buy & Hold"]):
        curve = growth[ticker]
        out[name] = {"returns": np.log(curve / curve.shift().fillna(1)), "cumulative": curve,
                     "turnover": pd.Series(0.0, index=curve.index),
                     "costs": pd.Series(0.0, index=curve.index), "trades": 0,
                     "actual_weights": pd.DataFrame(index=curve.index)}
    curve = .5 * growth[TICKERS[0]] + .5 * growth[TICKERS[1]]
    equity_weight = .5 * growth[TICKERS[0]] / curve
    out["Static 50-50"] = {"returns": np.log(curve / curve.shift().fillna(1)),
                            "cumulative": curve, "turnover": pd.Series(0.0, index=curve.index),
                            "costs": pd.Series(0.0, index=curve.index), "trades": 0,
                            "actual_weights": pd.DataFrame({"NIFTYBEES_weight": equity_weight,
                                                             "GOLDBEES_weight": 1-equity_weight})}
    target = pd.DataFrame(.5, index=returns.index,
                          columns=["NIFTYBEES_weight", "GOLDBEES_weight"])
    out["Rebalanced 50-50"] = simulate_applied_targets(returns, target, "daily", 0.0)
    return out


@dataclass
class Phase6Result:
    metrics: pd.DataFrame
    curves: pd.DataFrame
    selected_parameters: pd.DataFrame
    inner_candidate_scores: pd.DataFrame
    weights: dict
    folds: pd.DataFrame


def run_phase6(prices, initial_train_end="2017-12-31", retrain_every=126,
               n_initializations=3, max_iterations=250, verbose=True):
    features, returns = prepare_causal_features(prices)
    first = int(features.index.searchsorted(pd.Timestamp(initial_train_end), side="right"))
    if first < 378 or first >= len(features):
        raise ValueError("Phase 6 needs at least 378 training feature rows and unseen data.")
    grids = experiment_grids()
    selected_targets = {(family, n): {} for family in grids for n in (2, 3)}
    selected_settings = {(family, n): {} for family in grids for n in (2, 3)}
    original_targets = {2: {}, 3: {}}; predictive_targets = {2: {}, 3: {}}
    selection_rows, candidate_rows, fold_rows = [], [], []
    for fold, start in enumerate(range(first, len(features), retrain_every), 1):
        end = min(start + retrain_every, len(features)); train = features.iloc[:start]
        test = features.iloc[start:end]; inner_days = min(PHASE6_INNER_VALIDATION_DAYS, len(train)//3)
        inner_train = train.iloc[:-inner_days]; inner_val = train.iloc[-inner_days:]
        validate_nested_boundaries(inner_train.index[-1], inner_val.index[0],
                                   inner_val.index[-1], test.index[0])
        if verbose: print(f"Phase6 fold {fold}: train through {train.index[-1].date()}, test {test.index[0].date()}-{test.index[-1].date()}")
        for n_states in (2, 3):
            inner_context = _fit_context(inner_train, returns, n_states,
                                         n_initializations, max_iterations)
            inner_forecasts = _forecast_frame(inner_context, inner_val)
            outer_context = _fit_context(train, returns, n_states,
                                         n_initializations, max_iterations)
            outer_forecasts = _forecast_frame(outer_context, test)
            # Phase 5-style original and predictive targets, evaluated by the
            # same Phase 6 drift-aware accounting layer.
            for row in outer_forecasts:
                original_targets[n_states][row["date"]] = row["original"]
            baseline_spec = StrategySpec("predictive")
            base = _targets_for_spec(outer_forecasts, outer_context, baseline_spec)
            predictive_targets[n_states].update({d: w for d, w in zip(base.index, base.to_numpy())})
            for family, candidates in grids.items():
                selected, inner_scores = _select_spec(
                    candidates, inner_forecasts, inner_context,
                    returns.loc[inner_val.index]
                )
                targets = _targets_for_spec(outer_forecasts, outer_context, selected)
                selected_targets[(family, n_states)].update(
                    {d: w for d, w in zip(targets.index, targets.to_numpy())})
                for dt in test.index:
                    selected_settings[(family, n_states)][dt] = selected
                chosen_metrics = next(m for s, m in inner_scores if s == selected)
                for candidate, candidate_metrics in inner_scores:
                    candidate_rows.append({
                        "fold": fold, "n_states": n_states, "family": family,
                        "candidate": candidate.key, "selected": candidate == selected,
                        "inner_sharpe": candidate_metrics["Sharpe Ratio"],
                        "inner_annual_return": candidate_metrics["Annual Return"],
                        "inner_max_drawdown": candidate_metrics["Max Drawdown"],
                        "inner_annual_turnover": candidate_metrics["Annual Turnover"],
                        "inner_transaction_costs": candidate_metrics["Estimated Transaction Costs"],
                    })
                selection_rows.append({"fold": fold, "n_states": n_states,
                                       "family": family, "selected": selected.key,
                                       "inner_train_end": inner_train.index[-1],
                                       "inner_validation_start": inner_val.index[0],
                                       "inner_validation_end": inner_val.index[-1],
                                       "outer_test_start": test.index[0],
                                       "outer_test_end": test.index[-1],
                                       "inner_sharpe": chosen_metrics["Sharpe Ratio"],
                                       "inner_max_drawdown": chosen_metrics["Max Drawdown"]})
        fold_rows.append({"fold": fold, "train_end": train.index[-1],
                          "test_start": test.index[0], "test_end": test.index[-1],
                          "inner_validation_days": inner_days})

    test_index = features.index[first:]; all_results = _benchmark_results(returns.loc[test_index])
    weights = {}
    for n in (2, 3):
        for targets_dict, name in [(original_targets[n], f"Original {n}-State HMM"),
                                   (predictive_targets[n], f"Predictive {n}-State HMM")]:
            decisions = pd.DataFrame.from_dict(targets_dict, orient="index",
                columns=["NIFTYBEES_weight", "GOLDBEES_weight"]).sort_index()
            applied = _applied_from_decisions(decisions, test_index)
            perf = simulate_applied_targets(returns.loc[test_index], applied, "daily", 0.05)
            all_results[name] = perf; weights[name] = perf["actual_weights"]
        for family, label in [("turnover", "Turnover-Controlled Predictive"),
                              ("robust", "Robust-MVO Predictive"),
                              ("hybrid", "Hybrid Predictive")]:
            decisions = pd.DataFrame.from_dict(selected_targets[(family, n)], orient="index",
                columns=["NIFTYBEES_weight", "GOLDBEES_weight"]).sort_index()
            applied = _applied_from_decisions(decisions, test_index)
            # Settings can change only at outer-fold boundaries. Simulate one
            # continuous account while applying the frozen setting for each day.
            actual = np.array([.5, .5]); wealth=1.; previous_date=None
            net=[]; curve=[]; turns=[]; costs=[]; rows=[]; trade_count=0
            simple = np.expm1(returns.loc[test_index, TICKERS])
            previous_spec = None
            for dt in test_index:
                spec = selected_settings[(family, n)][dt]
                due = (previous_spec != spec or rebalance_due(dt, previous_date, spec.frequency))
                target = applied.loc[dt].to_numpy(float); turn=0.
                if due and np.abs(target-actual).sum()+1e-12 >= spec.no_trade_band:
                    turn=float(np.abs(target-actual).sum()); actual=target.copy(); trade_count += 1
                cost=TRANSACTION_COST*turn; r=simple.loc[dt].to_numpy(float)
                daily=float(actual@r-cost); wealth*=1+daily
                grown=actual*(1+r); actual=grown/grown.sum()
                net.append(daily); curve.append(wealth); turns.append(turn); costs.append(cost); rows.append(actual.copy())
                previous_date=dt; previous_spec=spec
            perf={"returns":pd.Series(np.log1p(net),index=test_index),
                  "cumulative":pd.Series(curve,index=test_index),
                  "turnover":pd.Series(turns,index=test_index),
                  "costs":pd.Series(costs,index=test_index),
                  "actual_weights":pd.DataFrame(rows,index=test_index,
                    columns=["NIFTYBEES_weight","GOLDBEES_weight"]), "trades":trade_count}
            name=f"{label} {n}-State HMM"; all_results[name]=perf; weights[name]=perf["actual_weights"]
    metrics = build_metrics_table(all_results)
    metrics["Average NIFTYBEES Weight"] = [
        (data["actual_weights"]["NIFTYBEES_weight"].mean()
         if "NIFTYBEES_weight" in data["actual_weights"] else (1.0 if name.startswith("NIFTY") else 0.0))
        for name, data in all_results.items()]
    metrics["Average GOLDBEES Weight"] = 1 - metrics["Average NIFTYBEES Weight"]
    metrics["Rebalancing Trades"] = [data.get("trades", 0) for data in all_results.values()]
    curves = pd.DataFrame({name: data["cumulative"] for name, data in all_results.items()})
    return Phase6Result(metrics, curves, pd.DataFrame(selection_rows),
                        pd.DataFrame(candidate_rows), weights, pd.DataFrame(fold_rows))
