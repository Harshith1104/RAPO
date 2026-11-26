from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .analytics import (
    benjamini_hochberg, paired_block_test, performance_summary,
    regime_return_table,
)
from .backtest import BacktestResult, run_backtest
from .config import CostScenario, ResearchConfig
from .data import ResearchPanel, export_data_contract, load_research_panel
from .portfolios import apply_equity_exposure, carry_targets, robust_mvo_targets
from .regimes import (
    RegimeResult, equity_exposure, expanding_hmm_probabilities,
    expanding_volatility_regime, market_features,
)
from .signals import (
    combine_factors, equal_weight_targets, low_volatility, mean_reversion,
    momentum, monthly_rebalance_dates, rank_to_weights,
)


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return "not-a-git-worktree"


def build_targets(
    panel: ResearchPanel,
    config: ResearchConfig,
    hmm: RegimeResult,
    volatility_regime: RegimeResult,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    prices = panel.adjusted_close
    availability = panel.available
    mom = momentum(prices, config.momentum_horizon)
    reversal = mean_reversion(prices, config.reversal_horizon)
    low_vol = low_volatility(prices, config.volatility_horizon)
    multi = combine_factors(mom, reversal, low_vol, config.factor_weights)

    bases = {
        "equal_weight": equal_weight_targets(availability, max_weight=config.max_weight),
        "momentum": rank_to_weights(mom, top_n=config.top_n, max_weight=config.max_weight, availability=availability),
        "mean_reversion": rank_to_weights(reversal, top_n=config.top_n, max_weight=config.max_weight, availability=availability),
        "low_volatility": rank_to_weights(low_vol, top_n=config.top_n, max_weight=config.max_weight, availability=availability),
        "multi_factor": rank_to_weights(multi, top_n=config.top_n, max_weight=config.max_weight, availability=availability),
    }
    rebalances = monthly_rebalance_dates(prices.index)
    decision_dates = []
    for date in rebalances:
        location = prices.index.get_loc(date)
        if location > 0:
            decision_dates.append(prices.index[location - 1])
    mvo_sparse, mvo_diagnostics = robust_mvo_targets(
        panel.close_returns, lookback=config.mvo_lookback,
        max_weight=config.max_weight, risk_aversion=config.mvo_risk_aversion,
        mean_shrinkage=config.mvo_mean_shrinkage,
        rebalance_dates=pd.DatetimeIndex(decision_dates),
    )
    bases["robust_mvo"] = carry_targets(mvo_sparse)

    exposures = config.defensive_exposures_2 if config.hmm_states == 2 else config.defensive_exposures_3
    hmm_exposure = equity_exposure(hmm.probabilities, exposures).reindex(prices.index).ffill().fillna(0)
    vol_exposure = equity_exposure(
        volatility_regime.probabilities,
        config.defensive_exposures_3,
    ).reindex(prices.index).ffill().fillna(0)
    targets = dict(bases)
    for name in ["momentum", "multi_factor", "robust_mvo"]:
        targets[f"{name}_hmm"] = apply_equity_exposure(bases[name], hmm_exposure)
        targets[f"{name}_risk_matched"] = bases[name] * config.risk_matched_exposure
    targets["momentum_volatility_rule"] = apply_equity_exposure(bases["momentum"], vol_exposure)
    signals = {
        "momentum": mom, "mean_reversion": reversal,
        "low_volatility": low_vol, "multi_factor": multi,
        "mvo_diagnostics": mvo_diagnostics,
    }
    return targets, signals


def _backtest_set(
    targets: dict[str, pd.DataFrame], panel: ResearchPanel, config: ResearchConfig,
    *, start: str, end: str, names: list[str] | None = None,
    cost: CostScenario | None = None,
) -> dict[str, BacktestResult]:
    index = panel.adjusted_close.loc[start:end].index
    rebalances = monthly_rebalance_dates(index)
    selected = names or list(targets)
    return {
        name: run_backtest(
            name, targets[name], panel, config, start=start, end=end,
            rebalance_dates=rebalances, cost_scenario=cost,
        )
        for name in selected
    }


def _benchmark(panel: ResearchPanel, start: str, end: str) -> pd.Series:
    return panel.nifty_adjusted_close.pct_change(fill_method=None).loc[start:end].rename("NIFTY_50_PRICE_INDEX")


def _summary(
    results: dict[str, BacktestResult], panel: ResearchPanel, config: ResearchConfig,
    *, start: str, end: str, period: str,
) -> pd.DataFrame:
    benchmark = _benchmark(panel, start, end)
    rows = [
        performance_summary(
            name, result.daily, benchmark, rf_annual=config.risk_free_rate,
            period_label=period,
        )
        for name, result in results.items()
    ]
    benchmark = benchmark.dropna()
    benchmark_daily = pd.DataFrame(index=benchmark.index)
    benchmark_daily["net_return"] = benchmark
    benchmark_daily["gross_return"] = benchmark
    benchmark_daily["nav"] = (1 + benchmark).cumprod()
    benchmark_daily["turnover"] = 0.0
    benchmark_daily["transaction_cost"] = 0.0
    benchmark_daily["holdings_count"] = 1
    benchmark_daily["concentration_hhi"] = 1.0
    benchmark_daily["equity_exposure"] = 1.0
    rows.append(performance_summary(
        "NIFTY_50_PRICE_INDEX", benchmark_daily, benchmark,
        rf_annual=config.risk_free_rate, period_label=period,
    ))
    return pd.DataFrame(rows)


def _write_frame(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".parquet":
        frame.to_parquet(path, index=True)
    else:
        frame.to_csv(path, index=True)


def _plot_nav(results: dict[str, BacktestResult], output: Path, config: ResearchConfig) -> None:
    figure, axis = plt.subplots(figsize=(12, 7))
    for name, result in results.items():
        normalized = result.daily["nav"] / result.daily["nav"].iloc[0]
        axis.plot(normalized.index, normalized, label=name, linewidth=1.1)
    for boundary, label in [(config.validation_start, "validation"), (config.holdout_start, "final holdout")]:
        axis.axvline(pd.Timestamp(boundary), color="black", linestyle="--", alpha=0.55)
        axis.text(pd.Timestamp(boundary), axis.get_ylim()[1], label, rotation=90, va="top")
    axis.set_yscale("log")
    axis.set_title("Phase A3.3 net NAV (boundaries are protocol dates)")
    axis.set_ylabel("Growth of one")
    axis.legend(fontsize=7, ncol=2)
    figure.tight_layout()
    figure.savefig(output, dpi=160)
    plt.close(figure)


def run_five_stock_pilot(panel: ResearchPanel, config: ResearchConfig, output: Path) -> pd.DataFrame:
    pilot_symbols = list(panel.symbols[:5])
    pilot = load_research_panel(replace(config, top_n=5, max_weight=0.20), symbols=pilot_symbols)
    prices = pilot.adjusted_close
    signal = momentum(prices, 63)
    targets = rank_to_weights(signal, top_n=5, max_weight=0.20, availability=pilot.available)
    result = run_backtest(
        "five_stock_pilot", targets, pilot, replace(config, top_n=5, max_weight=0.20),
        start="2021-01-01", end="2022-12-31",
        rebalance_dates=monthly_rebalance_dates(prices.loc["2021":"2022"].index),
    )
    result.daily.to_csv(output / "stage_a_five_stock_pilot.csv")
    checks = pd.DataFrame([{
        "symbols": len(pilot_symbols), "days": len(result.daily), "trades": len(result.trades),
        "minimum_cash": result.daily["cash"].min(),
        "maximum_equity_exposure": result.daily["equity_exposure"].max(),
        "status": "PASS" if result.daily["cash"].min() >= -1e-6 else "FAIL",
    }])
    checks.to_csv(output / "stage_a_pilot_checks.csv", index=False)
    return checks


def select_validation_configuration(
    panel: ResearchPanel, base: ResearchConfig, output: Path,
) -> ResearchConfig:
    """Limited, predeclared 2023 validation grid; never reads holdout results."""
    rows = []
    prices = panel.adjusted_close
    benchmark = _benchmark(panel, base.validation_start, base.validation_end)
    candidates = [
        ("momentum", value) for value in [21, 63, 126, "12-1"]
    ] + [
        ("reversal", value) for value in [3, 5, 10]
    ] + [
        ("volatility", value) for value in [21, 63]
    ]
    for family, value in candidates:
        if family == "momentum":
            score = momentum(prices, value)
        elif family == "reversal":
            score = mean_reversion(prices, int(value))
        else:
            score = low_volatility(prices, int(value))
        targets = rank_to_weights(score, top_n=base.top_n, max_weight=base.max_weight, availability=panel.available)
        result = run_backtest(
            f"candidate_{family}_{value}", targets, panel, base,
            start=base.validation_start, end=base.validation_end,
            rebalance_dates=monthly_rebalance_dates(prices.loc[base.validation_start:base.validation_end].index),
        )
        summary = performance_summary(
            result.strategy, result.daily, benchmark,
            rf_annual=base.risk_free_rate, period_label="validation",
            bootstrap_repetitions=100,
        )
        rows.append({"family": family, "candidate": str(value), **summary})
    table = pd.DataFrame(rows)
    table.to_csv(output / "validation_signal_candidates.csv", index=False)
    chosen = {}
    for family in ["momentum", "reversal", "volatility"]:
        family_rows = table[table["family"] == family].sort_values(
            ["sharpe", "annualized_return"], ascending=False
        )
        chosen[family] = family_rows.iloc[0]["candidate"]

    # Factor weights are a deliberately tiny candidate set.
    factor_rows = []
    mom = momentum(prices, chosen["momentum"] if chosen["momentum"] == "12-1" else int(chosen["momentum"]))
    rev = mean_reversion(prices, int(chosen["reversal"]))
    vol = low_volatility(prices, int(chosen["volatility"]))
    for weights in [(1 / 3, 1 / 3, 1 / 3), (0.5, 0.25, 0.25)]:
        combined = combine_factors(mom, rev, vol, weights)
        targets = rank_to_weights(combined, top_n=base.top_n, max_weight=base.max_weight, availability=panel.available)
        result = run_backtest(
            f"factor_{weights}", targets, panel, base,
            start=base.validation_start, end=base.validation_end,
            rebalance_dates=monthly_rebalance_dates(prices.loc[base.validation_start:base.validation_end].index),
        )
        summary = performance_summary(
            result.strategy, result.daily, benchmark, rf_annual=base.risk_free_rate,
            period_label="validation", bootstrap_repetitions=100,
        )
        factor_rows.append({"weights": json.dumps(weights), **summary})
    factor_table = pd.DataFrame(factor_rows)
    factor_table.to_csv(output / "validation_factor_candidates.csv", index=False)
    best_weights = tuple(json.loads(factor_table.sort_values("sharpe", ascending=False).iloc[0]["weights"]))

    return replace(
        base,
        momentum_horizon=chosen["momentum"] if chosen["momentum"] == "12-1" else int(chosen["momentum"]),
        reversal_horizon=int(chosen["reversal"]),
        volatility_horizon=int(chosen["volatility"]),
        factor_weights=best_weights,
    )


def evaluate_regime_candidates(
    panel: ResearchPanel, config: ResearchConfig, output: Path,
) -> tuple[ResearchConfig, dict[int, RegimeResult], RegimeResult]:
    features = market_features(panel.nifty_adjusted_close, panel.vix_close)
    models = {
        states: expanding_hmm_probabilities(
            features, n_states=states, min_train=config.hmm_min_train,
            seed=config.seed, initializations=config.hmm_initializations,
        ) for states in [2, 3]
    }
    volatility = expanding_volatility_regime(features, min_train=config.hmm_min_train)
    mom = momentum(panel.adjusted_close, config.momentum_horizon)
    base_target = rank_to_weights(
        mom, top_n=config.top_n, max_weight=config.max_weight, availability=panel.available
    )
    rows = []
    for states, model in models.items():
        exposure_values = config.defensive_exposures_2 if states == 2 else config.defensive_exposures_3
        exposure = equity_exposure(model.probabilities, exposure_values)
        target = apply_equity_exposure(base_target, exposure)
        result = run_backtest(
            f"momentum_hmm_{states}", target, panel, config,
            start=config.validation_start, end=config.validation_end,
            rebalance_dates=monthly_rebalance_dates(panel.adjusted_close.loc[config.validation_start:config.validation_end].index),
        )
        summary = performance_summary(
            result.strategy, result.daily, _benchmark(panel, config.validation_start, config.validation_end),
            rf_annual=config.risk_free_rate, period_label="validation", bootstrap_repetitions=100,
        )
        rows.append({"model": f"hmm_{states}", "states": states, **summary})
    vol_exposure = equity_exposure(volatility.probabilities, config.defensive_exposures_3)
    vol_result = run_backtest(
        "momentum_volatility_rule", apply_equity_exposure(base_target, vol_exposure), panel, config,
        start=config.validation_start, end=config.validation_end,
        rebalance_dates=monthly_rebalance_dates(panel.adjusted_close.loc[config.validation_start:config.validation_end].index),
    )
    rows.append({
        "model": "volatility_rule", "states": 3,
        **performance_summary(
            vol_result.strategy, vol_result.daily,
            _benchmark(panel, config.validation_start, config.validation_end),
            rf_annual=config.risk_free_rate, period_label="validation", bootstrap_repetitions=100,
        ),
    })
    table = pd.DataFrame(rows)
    table.to_csv(output / "validation_regime_candidates.csv", index=False)
    hmm_only = table[table["model"].str.startswith("hmm_")].sort_values("sharpe", ascending=False)
    selected_states = int(hmm_only.iloc[0]["states"])
    selected_exposure = equity_exposure(
        models[selected_states].probabilities,
        config.defensive_exposures_2 if selected_states == 2 else config.defensive_exposures_3,
    ).loc[config.validation_start:config.validation_end].mean()
    selected = replace(
        config, hmm_states=selected_states,
        risk_matched_exposure=float(np.clip(selected_exposure, 0, 1)),
    )
    return selected, models, volatility


def _export_results(
    results: dict[str, BacktestResult], targets: dict[str, pd.DataFrame],
    signals: dict[str, pd.DataFrame], models: dict[int, RegimeResult],
    volatility: RegimeResult, panel: ResearchPanel, config: ResearchConfig,
    output: Path, period: str,
) -> pd.DataFrame:
    nav = pd.concat({name: value.daily["nav"] for name, value in results.items()}, axis=1)
    returns = pd.concat({name: value.daily["net_return"] for name, value in results.items()}, axis=1)
    gross_returns = pd.concat({name: value.daily["gross_return"] for name, value in results.items()}, axis=1)
    _write_frame(nav, output / f"{period}_portfolio_nav.parquet")
    _write_frame(returns, output / f"{period}_strategy_returns.parquet")
    _write_frame(gross_returns, output / f"{period}_gross_returns.parquet")
    pd.concat([value.holdings for value in results.values()]).to_parquet(output / f"{period}_holdings.parquet")
    allocations = pd.concat(
        [frame.loc[returns.index].assign(strategy=name) for name, frame in targets.items()],
        axis=0,
    )
    allocations.to_parquet(output / f"{period}_target_allocations.parquet")
    trades = pd.concat([value.trades for value in results.values()], ignore_index=True)
    trades.to_csv(output / f"{period}_trade_cost_ledger.csv", index=False)
    violations = pd.concat([value.violations.assign(strategy=name) for name, value in results.items()], ignore_index=True)
    violations.to_csv(output / f"{period}_constraint_events.csv", index=False)
    for name, frame in signals.items():
        _write_frame(frame, output / f"signal_{name}.parquet")
    for states, model in models.items():
        model.probabilities.to_csv(output / f"regime_probabilities_hmm_{states}.csv")
        model.diagnostics.to_csv(output / f"hmm_{states}_refit_log.csv", index=False)
        model.state_statistics.to_csv(output / f"hmm_{states}_state_statistics.csv", index=False)
        model.transition_matrices.to_csv(output / f"hmm_{states}_transitions.csv", index=False)
    volatility.probabilities.to_csv(output / "regime_probabilities_volatility_rule.csv")
    summary = _summary(
        results, panel, config, start=config.holdout_start if period == "final" else config.validation_start,
        end=config.holdout_end if period == "final" else config.validation_end, period=period,
    )
    summary.to_csv(output / f"{period}_summary.csv", index=False)
    regime_return_table(returns, models[config.hmm_states].probabilities).to_csv(
        output / f"{period}_regime_returns.csv", index=False
    )
    _plot_nav(results, output / f"{period}_nav_chart.png", config)
    return summary


def _ablation(results: dict[str, BacktestResult], output: Path) -> pd.DataFrame:
    pairs = [
        ("momentum_hmm", "momentum"),
        ("multi_factor_hmm", "multi_factor"),
        ("robust_mvo_hmm", "robust_mvo"),
        ("momentum_hmm", "momentum_risk_matched"),
        ("multi_factor_hmm", "multi_factor_risk_matched"),
        ("robust_mvo_hmm", "robust_mvo_risk_matched"),
    ]
    rows = []
    for strategy, control in pairs:
        test = paired_block_test(
            results[strategy].daily["net_return"], results[control].daily["net_return"]
        )
        rows.append({"strategy": strategy, "control": control, **test})
    frame = pd.DataFrame(rows)
    frame["p_value_bh"] = benjamini_hochberg(frame["p_value"])
    frame["significant_5pct_after_bh"] = frame["p_value_bh"] < 0.05
    frame.to_csv(output / "final_ablation_tests.csv", index=False)
    return frame


def _cost_sensitivity(
    targets: dict[str, pd.DataFrame], panel: ResearchPanel, config: ResearchConfig, output: Path,
) -> pd.DataFrame:
    scenarios = [
        CostScenario(name="zero", stt_buy_bps=0, stt_sell_bps=0, exchange_bps=0,
                     sebi_bps=0, stamp_buy_bps=0, gst_rate=0, slippage_bps=0),
        config.cost,
        replace(config.cost, name="high_impact_sensitivity", slippage_bps=15, impact_bps=10),
    ]
    rows = []
    names = ["equal_weight", "momentum", "multi_factor", "momentum_hmm", "multi_factor_hmm"]
    for scenario in scenarios:
        results = _backtest_set(
            targets, panel, config, start=config.holdout_start, end=config.holdout_end,
            names=names, cost=scenario,
        )
        summary = _summary(
            results, panel, config, start=config.holdout_start, end=config.holdout_end,
            period=f"final_cost_{scenario.name}",
        )
        summary.insert(0, "cost_scenario", scenario.name)
        rows.append(summary)
    table = pd.concat(rows, ignore_index=True)
    table.to_csv(output / "final_cost_sensitivity.csv", index=False)
    return table


def run_complete_experiment(root: str | Path = ".") -> dict[str, object]:
    root = Path(root).resolve()
    base = ResearchConfig(manifest_path=str(root / "FREE_NSE_DATA_MANIFEST.json"), output_dir=str(root / "outputs/nse_a3_3"))
    output = Path(base.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    panel = load_research_panel(base)
    export_data_contract(panel, output / "data_contract.json")
    panel.provenance.to_csv(output / "data_provenance.csv", index=False)
    run_five_stock_pilot(panel, base, output)

    selected = select_validation_configuration(panel, base, output)
    selected, models, volatility = evaluate_regime_candidates(panel, selected, output)
    frozen_path = root / "research/nse_alpha/configs/frozen_v1.json"
    config_hash = selected.freeze(frozen_path)
    frozen = ResearchConfig.from_frozen(frozen_path)
    targets, signals = build_targets(panel, frozen, models[frozen.hmm_states], volatility)

    validation_results = _backtest_set(
        targets, panel, frozen, start=frozen.validation_start, end=frozen.validation_end,
    )
    validation_summary = _export_results(
        validation_results, targets, signals, models, volatility, panel, frozen,
        output, "validation",
    )

    receipt_path = output / "FINAL_HOLDOUT_RUN_RECEIPT.json"
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if receipt.get("config_sha256") != config_hash:
            raise RuntimeError("final holdout was already run under a different configuration")
        final_summary = pd.read_csv(output / "final_summary.csv")
        return {"config": frozen, "validation": validation_summary, "final": final_summary, "reused": True}

    # This is the sole point where the locked 2024-2025 interval is evaluated.
    final_results = _backtest_set(
        targets, panel, frozen, start=frozen.holdout_start, end=frozen.holdout_end,
    )
    final_summary = _export_results(
        final_results, targets, signals, models, volatility, panel, frozen,
        output, "final",
    )
    _ablation(final_results, output)
    _cost_sensitivity(targets, panel, frozen, output)
    fold_rows = []
    for year in range(2018, 2024):
        yearly = _backtest_set(
            targets, panel, frozen, start=f"{year}-01-01", end=f"{year}-12-31",
            names=["equal_weight", "momentum", "low_volatility", "multi_factor"],
        )
        table = _summary(yearly, panel, frozen, start=f"{year}-01-01", end=f"{year}-12-31", period=f"walk_forward_{year}")
        fold_rows.append(table)
    pd.concat(fold_rows, ignore_index=True).to_csv(output / "walk_forward_folds.csv", index=False)
    receipt = {
        "schema_version": "nse-a3.3-final-receipt-v1",
        "config_sha256": config_hash,
        "manifest_sha256": panel.manifest_sha256,
        "git_commit": _git_commit(),
        "holdout_start": frozen.holdout_start,
        "holdout_end": frozen.holdout_end,
        "strategies": list(final_results),
        "status": "COMPLETED_ONCE",
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (output / "run_metadata.json").write_text(json.dumps({
        **receipt, "seed": frozen.seed, "python_module": "research.nse_alpha.experiment",
        "survivorship_warning": panel.warning,
    }, indent=2) + "\n", encoding="utf-8")
    return {"config": frozen, "validation": validation_summary, "final": final_summary, "reused": False}


def refresh_reporting_artifacts(root: str | Path = ".") -> None:
    """Regenerate non-performance exports without re-running the guarded holdout."""
    root = Path(root).resolve()
    frozen = ResearchConfig.from_frozen(root / "research/nse_alpha/configs/frozen_v1.json")
    output = Path(frozen.output_dir)
    panel = load_research_panel(frozen)
    features = market_features(panel.nifty_adjusted_close, panel.vix_close)
    models = {
        states: expanding_hmm_probabilities(
            features, n_states=states, min_train=frozen.hmm_min_train,
            seed=frozen.seed, initializations=frozen.hmm_initializations,
        ) for states in [2, 3]
    }
    volatility = expanding_volatility_regime(features, min_train=frozen.hmm_min_train)
    targets, _ = build_targets(panel, frozen, models[frozen.hmm_states], volatility)
    for period, start, end in [
        ("validation", frozen.validation_start, frozen.validation_end),
        ("final", frozen.holdout_start, frozen.holdout_end),
    ]:
        dates = panel.adjusted_close.loc[start:end].index
        allocations = pd.concat(
            [frame.loc[dates].assign(strategy=name) for name, frame in targets.items()], axis=0
        )
        allocations.to_parquet(output / f"{period}_target_allocations.parquet")
        results = _backtest_set(targets, panel, frozen, start=start, end=end)
        _summary(results, panel, frozen, start=start, end=end, period=period).to_csv(
            output / f"{period}_summary.csv", index=False
        )

    # Development-only walk-forward table for every predeclared signal candidate.
    rows = []
    prices = panel.adjusted_close
    candidate_specs = (
        [("momentum", value) for value in [21, 63, 126, "12-1"]]
        + [("reversal", value) for value in [3, 5, 10]]
        + [("volatility", value) for value in [21, 63]]
    )
    for year in range(2020, 2023):
        dates = prices.loc[f"{year}-01-01":f"{year}-12-31"].index
        for family, value in candidate_specs:
            signal = (
                momentum(prices, value) if family == "momentum"
                else mean_reversion(prices, int(value)) if family == "reversal"
                else low_volatility(prices, int(value))
            )
            target = rank_to_weights(
                signal, top_n=frozen.top_n, max_weight=frozen.max_weight,
                availability=panel.available,
            )
            name = f"{family}_{value}"
            result = run_backtest(
                name, target, panel, frozen, start=str(year), end=str(year),
                rebalance_dates=monthly_rebalance_dates(dates),
            )
            summary = performance_summary(
                name, result.daily, _benchmark(panel, str(year), str(year)),
                rf_annual=frozen.risk_free_rate,
                period_label=f"development_walk_forward_{year}",
                bootstrap_repetitions=100,
            )
            rows.append({"family": family, "candidate": str(value), **summary})
    pd.DataFrame(rows).to_csv(output / "development_walk_forward_candidates.csv", index=False)
