from __future__ import annotations

import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

from research.nse_alpha.config import ResearchConfig
from research.nse_alpha.data import load_research_panel


EXPOSED_LABEL = "NON_PRISTINE_PREVIOUSLY_EXAMINED_2024_2025"
DEVELOPMENT_LABEL = "HISTORICAL_EXPLORATORY_2017_2023"


def period_label(date: pd.Timestamp) -> str:
    if date > pd.Timestamp("2025-12-31"):
        return "UNQUALIFIED_POST_2025_NOT_EVALUATED"
    return EXPOSED_LABEL if date >= pd.Timestamp("2024-01-01") else DEVELOPMENT_LABEL


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root: Path) -> dict[str, str]:
    files = sorted((root / "outputs/nse_a3_3").rglob("*"))
    files += sorted((root / "research/nse_alpha").rglob("*.py"))
    files += sorted(root.glob("NSE_A3_3_*.md"))
    files += [root / "research/nse_alpha/configs/frozen_v1.json"]
    return {str(path.relative_to(root)): sha256(path) for path in files if path.is_file()}


def entropy(probabilities: np.ndarray) -> np.ndarray:
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 2 or p.shape[1] < 2 or not np.isfinite(p).all():
        raise ValueError("finite probability matrix required")
    if (p < -1e-10).any() or not np.allclose(p.sum(axis=1), 1, atol=1e-8):
        raise ValueError("probabilities must be nonnegative and sum to one")
    p = np.clip(p, 0, 1)
    return -(p * np.log(np.maximum(p, 1e-300))).sum(axis=1) / np.log(p.shape[1])


def future_volatility(returns: pd.Series, horizon: int = 5) -> pd.Series:
    """Diagnostic label at close t: realized RMS return over t+1,...,t+h.

    Complete future labels only. This function must never supply a feature.
    """
    if horizon < 1:
        raise ValueError("horizon must be positive")
    future_squares = pd.concat([returns.shift(-i).pow(2) for i in range(1, horizon + 1)], axis=1)
    return np.sqrt(future_squares.mean(axis=1).where(future_squares.notna().all(axis=1)) * 252)


def contained_label_mask(index: pd.DatetimeIndex, horizon: int, boundary: str) -> pd.Series:
    """Purge labels that start before a boundary and finish on/after it."""
    end_dates = pd.Series(index, index=index).shift(-horizon)
    cutoff = pd.Timestamp(boundary)
    return end_dates.notna() & ~((index < cutoff) & (end_dates >= cutoff))


def require_stage_one_clearance(gate: dict) -> None:
    if gate.get("stage_0_status") != "PASS" or gate.get("critical_findings", 1) > 0:
        raise RuntimeError("STAGE_1_BLOCKED: unresolved Stage 0 research-integrity findings")


def pnl_attribution(nav: pd.DataFrame, returns: pd.DataFrame, holdings: pd.DataFrame,
                    ledger: pd.DataFrame, panel, initial_cash: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reconcile archived performance, with no new orders or backtest runs.

    Components are daily arithmetic return contributions, not compounded CAGR.
    Market is a descriptive unit-beta exposure proxy, not a causal factor model.
    """
    symbols = list(panel.symbols)
    on = panel.overnight_returns.reindex(nav.index)
    intraday = panel.intraday_returns.reindex(nav.index)
    market_on = panel.nifty_adjusted_open.div(panel.nifty_adjusted_close.shift()).sub(1).reindex(nav.index)
    market_in = panel.nifty_adjusted_close.div(panel.nifty_adjusted_open).sub(1).reindex(nav.index)
    rows = []
    for strategy in nav.columns:
        w = holdings.loc[holdings.strategy == strategy, symbols].reindex(nav.index)
        previous_w = w.shift().fillna(0)
        previous_nav = nav[strategy].shift().fillna(initial_cash)
        trades = ledger[ledger.strategy == strategy].copy()
        trades["signed_notional"] = trades.notional * np.where(trades.side == "buy", 1, -1)
        trade_matrix = trades.pivot_table(index="execution_date", columns="symbol", values="signed_notional", aggfunc="sum").reindex(index=nav.index, columns=symbols).fillna(0)
        fee = trades.groupby("execution_date").total_cost.sum().reindex(nav.index).fillna(0).div(previous_nav)
        pre_trade = previous_w * (1 + on.fillna(0))
        post_trade = pre_trade + trade_matrix.div(previous_nav, axis=0)
        overnight_pnl = (previous_w * on.fillna(0)).sum(axis=1)
        intraday_pnl = (post_trade * intraday.fillna(0)).sum(axis=1)
        gross = overnight_pnl + intraday_pnl
        predicted_net = gross - fee
        exposure_before = previous_w.sum(axis=1)
        exposure_after = post_trade.sum(axis=1)
        market = exposure_before * market_on.fillna(0) + exposure_after * market_in.fillna(0)
        level = exposure_before.mean() * market_on.fillna(0) + exposure_after.mean() * market_in.fillna(0)
        for date in nav.index:
            rows.append({
                "date": date, "strategy": strategy, "evidence_label": period_label(date),
                "net_return": returns.loc[date, strategy], "gross_trading_contribution": gross.loc[date],
                "market_exposure_level": level.loc[date], "market_exposure_timing": market.loc[date] - level.loc[date],
                "stock_selection_residual": gross.loc[date] - market.loc[date],
                "fee_contribution": -fee.loc[date],
                "reconciliation_error": returns.loc[date, strategy] - predicted_net.loc[date],
                "market_price_missing": bool(pd.isna(market_on.loc[date]) or pd.isna(market_in.loc[date])),
                "equity_exposure_close": w.loc[date].sum(),
            })
    daily = pd.DataFrame(rows)
    aggregate = daily.groupby("strategy")[["net_return", "market_exposure_level", "market_exposure_timing", "stock_selection_residual", "fee_contribution"]].sum()
    aggregate["maximum_daily_reconciliation_error"] = daily.groupby("strategy").reconciliation_error.apply(lambda x: x.abs().max())
    return daily, aggregate


def regime_diagnostics(archive: Path, panel, output: Path) -> dict:
    prices = panel.nifty_adjusted_close
    market_returns = prices.pct_change(fill_method=None)
    future_vol = future_volatility(market_returns)
    future_return = prices.shift(-5).div(prices).sub(1)
    market_mask = contained_label_mask(prices.index, 5, "2024-01-01")
    future_vol = future_vol.where(market_mask)
    future_return = future_return.where(market_mask)
    stock_forward = panel.adjusted_close.shift(-5).div(panel.adjusted_close).sub(1).mean(axis=1)
    stock_forward = stock_forward.where(contained_label_mask(panel.adjusted_close.index, 5, "2024-01-01"))
    realized_vol = market_returns.rolling(21, min_periods=21).std() * np.sqrt(252)
    pooled = []
    stability = []
    duration_rows = []
    for states in [2, 3]:
        probabilities = pd.read_csv(archive / f"regime_probabilities_hmm_{states}.csv", index_col=0, parse_dates=True)
        transitions = pd.read_csv(archive / f"hmm_{states}_transitions.csv")
        stats = pd.read_csv(archive / f"hmm_{states}_state_statistics.csv")
        columns = [f"p_state_{i}" for i in range(states)]
        recovered = probabilities[columns].copy() * np.nan
        errors = []
        for year, segment in probabilities.groupby(probabilities.index.year):
            t = transitions[transitions.refit_year == year].pivot(index="from_state", columns="to_state", values="probability").reindex(index=range(states), columns=range(states)).to_numpy()
            # Only for archive audit: q_t = filtered_t @ T, so recover filtered_t.
            inferred = segment[columns].to_numpy() @ np.linalg.pinv(t)
            errors.append(float(np.abs(inferred @ t - segment[columns].to_numpy()).max()))
            recovered.loc[segment.index] = inferred
            for state in range(states):
                duration_rows.append({"model_states": states, "refit_year": int(year), "state": state,
                                      "self_transition": t[state, state], "implied_duration_sessions": 1 / max(1e-12, 1 - t[state, state])})
        if recovered.min().min() < -1e-7:
            raise RuntimeError("archive forecasts do not imply valid filtered probabilities")
        inferred = np.clip(recovered.to_numpy(), 0, 1)
        inferred /= inferred.sum(axis=1, keepdims=True)
        probabilities["inferred_filtered_entropy"] = entropy(inferred)
        probabilities["forecast_entropy"] = entropy(probabilities[columns].to_numpy())
        probabilities["inferred_filtered_max_probability"] = inferred.max(axis=1)
        probabilities["forecast_state"] = probabilities[columns].to_numpy().argmax(axis=1)
        probabilities["forecast_risk_rank"] = probabilities[columns].to_numpy() @ np.linspace(0, 1, states)
        probabilities["inferred_filtered_risk_rank"] = inferred @ np.linspace(0, 1, states)
        for i in range(states):
            probabilities[f"inferred_filtered_p_{i}"] = inferred[:, i]
        probabilities["future_5_session_rms_vol"] = future_vol.reindex(probabilities.index)
        probabilities["future_5_session_market_return"] = future_return.reindex(probabilities.index)
        probabilities["future_5_session_equal_stock_return"] = stock_forward.reindex(probabilities.index)
        probabilities["current_realized_vol_21"] = realized_vol.reindex(probabilities.index)
        probabilities["evidence_label"] = [period_label(date) for date in probabilities.index]
        probabilities.to_csv(output / f"stage0_archived_regime_diagnostics_{states}.csv")
        state = probabilities.forecast_state
        runs = state.ne(state.shift()).cumsum()
        run_lengths = state.groupby(runs).agg(["first", "size"])
        for year, segment in probabilities.groupby(probabilities.index.year):
            year_stats = stats[stats.refit_year == year]
            stability.append({
                "states": states, "year": int(year), "evidence_label": period_label(segment.index[0]),
                "forecast_state_switches": int(segment.forecast_state.ne(segment.forecast_state.shift()).sum() - 1),
                "mean_filtered_entropy": segment.inferred_filtered_entropy.mean(),
                "mean_max_filtered_probability": segment.inferred_filtered_max_probability.mean(),
                "missing_feature_rows": int(segment.feature_missing.sum()),
                "frozen_on_missing_rows": int((segment.feature_missing & segment[columns].diff().abs().sum(axis=1).lt(1e-12)).sum()),
                "risk_rank_corr_current_vol": segment.forecast_risk_rank.corr(segment.current_realized_vol_21),
                "risk_rank_corr_future_5_vol": segment.forecast_risk_rank.corr(segment.future_5_session_rms_vol),
                "risk_rank_corr_future_market_return": segment.forecast_risk_rank.corr(segment.future_5_session_market_return),
                "risk_rank_corr_future_stock_return": segment.forecast_risk_rank.corr(segment.future_5_session_equal_stock_return),
                "minimum_training_state_mean_return": year_stats.mean_nifty_return.min(),
                "forecast_inversion_max_error": max(errors),
            })
        for (label, state_id), segment in probabilities.groupby(["evidence_label", "forecast_state"]):
            pooled.append({"states": states, "evidence_label": label, "forecast_state": int(state_id), "n": len(segment),
                           "current_vol_mean": segment.current_realized_vol_21.mean(), "future_vol_mean": segment.future_5_session_rms_vol.mean(),
                           "future_market_return_mean": segment.future_5_session_market_return.mean(),
                           "future_stock_return_mean": segment.future_5_session_equal_stock_return.mean()})
        run_lengths.to_csv(output / f"stage0_descriptive_state_runs_{states}.csv")
    pd.DataFrame(stability).to_csv(output / "stage0_regime_stability.csv", index=False)
    pd.DataFrame(pooled).to_csv(output / "stage0_conditional_forward_outcomes.csv", index=False)
    pd.DataFrame(duration_rows).to_csv(output / "stage0_transition_durations.csv", index=False)
    return {"transition_calibration": "NOT_IDENTIFIABLE_FROM_UNOBSERVED_TRUE_STATES",
            "forward_outcomes": "DESCRIPTIVE_ONLY_OVERLAPPING_FIVE_SESSION_LABELS_NO_SIGNIFICANCE_CLAIM"}


def estimation_diagnostics(panel, output: Path) -> None:
    """Audit trailing estimates versus later outcomes; no optimizer selection."""
    returns = panel.close_returns
    rows = []
    last_cov = None
    for year in range(2020, 2026):
        history = returns[returns.index < pd.Timestamp(f"{year}-01-01")].tail(252).dropna()
        future = returns.loc[f"{year}-01-01":f"{year}-12-31"].dropna()
        if len(history) < 126 or len(future) < 30:
            continue
        mu = history.mean() * 252
        shrunk = 0.25 * mu + 0.75 * mu.mean()
        actual = future.mean() * 252
        cov = LedoitWolf().fit(history).covariance_ * 252
        realized_cov = future.cov().to_numpy() * 252
        rows.append({"year": year, "evidence_label": period_label(future.index[0]),
                     "mean_estimate_rmse_annual": float(np.sqrt(np.mean((shrunk - actual) ** 2))),
                     "mean_estimate_rank_ic": shrunk.corr(actual, method="spearman"),
                     "covariance_condition_number": float(np.linalg.cond(cov)),
                     "relative_covariance_forecast_error": float(np.linalg.norm(cov - realized_cov) / np.linalg.norm(realized_cov)),
                     "relative_covariance_change_at_refit": float(np.linalg.norm(cov - last_cov) / np.linalg.norm(last_cov)) if last_cov is not None else np.nan})
        last_cov = cov
    pd.DataFrame(rows).to_csv(output / "stage0_mean_covariance_estimation.csv", index=False)


def run_stage_zero(root: str | Path = ".") -> dict:
    root = Path(root).resolve()
    output = root / "outputs/nse_a3_4/stage0"
    output.mkdir(parents=True, exist_ok=True)
    registry_path = output / "experiment_registry.json"
    prior_registry = json.loads(registry_path.read_text()) if registry_path.exists() else {}
    audit_run_count = int(prior_registry.get("archive_diagnostic_runs", 0)) + 1
    before = snapshot(root)
    archive = root / "outputs/nse_a3_3"
    config = ResearchConfig.from_frozen(root / "research/nse_alpha/configs/frozen_v1.json")
    panel = load_research_panel(config)
    summaries = []
    for period in ["validation", "final"]:
        nav = pd.read_parquet(archive / f"{period}_portfolio_nav.parquet")
        returns = pd.read_parquet(archive / f"{period}_strategy_returns.parquet")
        holdings = pd.read_parquet(archive / f"{period}_holdings.parquet")
        ledger = pd.read_csv(archive / f"{period}_trade_cost_ledger.csv", parse_dates=["execution_date", "decision_date"])
        daily, aggregate = pnl_attribution(nav, returns, holdings, ledger, panel, config.initial_cash_inr)
        if aggregate.maximum_daily_reconciliation_error.max() > 1e-9:
            raise RuntimeError("archive P&L attribution does not reconcile")
        daily.to_parquet(output / f"stage0_{period}_daily_pnl_attribution.parquet")
        aggregate.to_csv(output / f"stage0_{period}_pnl_attribution.csv")
        summary = pd.read_csv(archive / f"{period}_summary.csv")
        summary["evidence_label"] = EXPOSED_LABEL if period == "final" else DEVELOPMENT_LABEL
        summaries.append(summary)
        matched = []
        for base in ["momentum", "multi_factor", "robust_mvo"]:
            pair = aggregate.loc[base + "_hmm"] - aggregate.loc[base]
            pair["maximum_daily_reconciliation_error"] = max(
                aggregate.loc[base + "_hmm", "maximum_daily_reconciliation_error"],
                aggregate.loc[base, "maximum_daily_reconciliation_error"],
            )
            pair["base"] = base
            pair["mean_exposure_difference"] = summary.set_index("strategy").loc[base + "_hmm", "average_market_exposure"] - summary.set_index("strategy").loc[base, "average_market_exposure"]
            matched.append(pair)
        pd.DataFrame(matched).to_csv(output / f"stage0_{period}_matched_attribution.csv", index=False)
    pd.concat(summaries, ignore_index=True).to_csv(output / "stage0_archived_performance.csv", index=False)
    regime_info = regime_diagnostics(archive, panel, output)
    estimation_diagnostics(panel, output)

    # Observed provenance issue: supplier OHLC already smooths documented splits.
    split_rows = []
    for symbol, date in [("TATASTEEL", "2022-07-28"), ("NESTLEIND", "2024-01-05"), ("WIPRO", "2024-12-03")]:
        entry = panel.provenance.set_index("symbol").loc[symbol]
        bars = pd.read_parquet(entry.normalized_path).set_index("date").sort_index()
        loc = bars.index.get_loc(pd.Timestamp(date))
        split_rows.append({"symbol": symbol, "date": date, "split_ratio_metadata": float(bars.iloc[loc].stock_splits),
                           "previous_source_close": float(bars.iloc[loc - 1].close), "source_open": float(bars.iloc[loc].open),
                           "open_to_previous_close_ratio": float(bars.iloc[loc].open / bars.iloc[loc - 1].close),
                           "status": "SOURCE_OHLC_ALREADY_SPLIT_ADJUSTED_ACTUAL_HISTORICAL_QUOTE_UNVERIFIED"})
    pd.DataFrame(split_rows).to_csv(output / "stage0_split_price_evidence.csv", index=False)
    registry = {
        "schema_version": "nse-a3.4-registry-v1", "date": "2026-10-21",
        "new_signal_trials": 0, "new_hmm_models_fitted": 0, "new_portfolio_backtests": 0,
        "archive_diagnostic_runs": audit_run_count, "historical_mode": "HISTORICAL_EXPLORATORY_RESEARCH",
        "prior_a3_3_trial_count": "Exact executed count unavailable: report refresh repeats fits/backtests without append-only trial logging",
        "prior_a3_3_unique_validation_candidate_lower_bound": 14,
        "exposed_period": {"start": "2024-01-01", "end": "2025-12-31", "label": EXPOSED_LABEL},
        "new_final_holdout": None,
        "candidates": [{"id": key, "origin": origin, "status": "PLANNED_NOT_RUN_STAGE0_BLOCKED"} for key, origin in [
            ("H1_residual_reversion_3", "User A3.4 H1: residual rebound hypothesis"),
            ("H1_residual_reversion_5", "User A3.4 H1: residual rebound hypothesis"),
            ("H2_liquidity_reversion", "User A3.4 H2: liquidity hypothesis"),
            ("H3_vol_adjusted_momentum_126", "User A3.4 H3: NSE methodology inspiration"),
            ("H3_vol_adjusted_momentum_252", "User A3.4 H3: NSE methodology inspiration"),
            ("H4_defensive_equal_factor", "User A3.4 H4: equal factor baseline")]],
        "archive_diagnostics": regime_info,
    }
    registry_path.write_text(json.dumps(registry, indent=2) + "\n")
    gate = {"schema_version": "nse-a3.4-gate-v1", "stage_0_status": "STOP_CORRECTNESS_FINDINGS",
            "critical_findings": 4, "stage_1_status": "BLOCKED", "stage_2_status": "NOT_STARTED",
            "stage_3_status": "NOT_STARTED", "stage_4_status": "NOT_STARTED",
            "reason": "Missing-step HMM propagation, misleading report-refresh guard, execution-price provenance, missing-held-price accounting"}
    (output / "stage_gate.json").write_text(json.dumps(gate, indent=2) + "\n")
    after = snapshot(root)
    if before != after:
        raise RuntimeError("A3.3 preservation hash mismatch")
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, stderr=subprocess.DEVNULL, text=True).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        commit = "not-a-git-worktree"
    receipt = {"schema_version": "nse-a3.4-stage0-receipt-v1", "seed": config.seed,
               "manifest_sha256": panel.manifest_sha256, "a3_3_config_sha256": config.sha256(),
               "git_commit": commit, "archive_files_checked": len(before), "preserved": before == after,
               "maximum_attribution_error": float(max(pd.read_csv(output / f"stage0_{p}_pnl_attribution.csv").maximum_daily_reconciliation_error.max() for p in ["validation", "final"])),
               "scope": "STAGE0_ARCHIVE_FORENSICS_ONLY", "new_holdout_evaluations": 0,
               "a3_3_archive_hashes": before}
    (output / "preservation_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    provenance = panel.provenance.copy()
    provenance["current_normalized_file_sha256"] = [sha256(Path(path)) for path in provenance.normalized_path]
    provenance.to_csv(output / "source_provenance.csv", index=False)
    manifest = json.loads(Path(config.manifest_path).read_text())
    input_files = {
        str(Path(entry["normalized_path"]).resolve()): sha256(Path(entry["normalized_path"]))
        for entry in manifest["datasets"]
        if entry["symbol"] in set(panel.symbols) | {"NIFTY_50", "INDIA_VIX"}
        and entry["frequency"] == "1d" and entry["source_id"] == config.source_id
    }
    metadata = {"schema_version": "nse-a3.4-environment-v1", "python": sys.version,
                "packages": {name: version(name) for name in ["numpy", "pandas", "scikit-learn", "scipy", "hmmlearn", "pyarrow", "pytest"]},
                "source_id": config.source_id, "git_commit": commit,
                "a3_4_code_hashes": {str(path.relative_to(root)): sha256(path) for path in (root / "research/nse_alpha_lab").rglob("*.py")},
                "input_normalized_file_hashes": input_files}
    (output / "environment_and_inputs.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return {**gate, "preservation": receipt["preserved"], "output": str(output)}
