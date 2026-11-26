"""Run Phase 6 nested walk-forward experiments from the cached price data."""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from main import load_prices
from src.config import INITIAL_TRAIN_END, RETRAIN_EVERY
from src.phase6 import run_phase6


def _save_plots(result, out):
    selected = [c for c in result.curves if c in {
        "NIFTY Buy & Hold", "GOLD Buy & Hold", "Static 50-50", "Rebalanced 50-50",
        "Original 2-State HMM", "Original 3-State HMM",
        "Predictive 2-State HMM", "Predictive 3-State HMM",
        "Turnover-Controlled Predictive 2-State HMM",
        "Turnover-Controlled Predictive 3-State HMM",
        "Robust-MVO Predictive 2-State HMM", "Robust-MVO Predictive 3-State HMM",
        "Hybrid Predictive 2-State HMM", "Hybrid Predictive 3-State HMM"}]
    def line_plot(columns, title, filename, ylabel="Portfolio value from ₹1"):
        ax = result.curves[columns].plot(figsize=(14, 7), linewidth=1.2)
        ax.set(title=title, xlabel="Outer test date", ylabel=ylabel); ax.grid(alpha=.25)
        ax.figure.tight_layout(); ax.figure.savefig(out / filename, dpi=180); plt.close(ax.figure)
    line_plot(selected, "Phase 6: Nested Walk-Forward Portfolio Performance",
              "01_cumulative_performance.png")
    hmm = [c for c in selected if "HMM" in c and ("Original" in c or "Predictive" in c or "Hybrid" in c)]
    line_plot(hmm, "Original vs Predictive vs Hybrid HMM", "02_original_predictive_hybrid.png")
    tactical = [c for c in selected if "HMM" in c] + ["Static 50-50"]
    line_plot(tactical, "HMM Strategies vs Static Initial 50-50", "03_hmm_vs_static.png")

    hybrid_weights = {k:v for k,v in result.weights.items() if k.startswith("Hybrid")}
    fig, axes = plt.subplots(len(hybrid_weights), 1, figsize=(14, 7), sharex=True, sharey=True)
    if len(hybrid_weights) == 1: axes = [axes]
    for ax, (name, frame) in zip(axes, hybrid_weights.items()):
        frame.plot(ax=ax, linewidth=.8); ax.set_title(name); ax.set_ylim(0, 1); ax.grid(alpha=.2)
    fig.tight_layout(); fig.savefig(out / "04_hybrid_allocation_evolution.png", dpi=180); plt.close(fig)

    drawdown = result.curves[selected].div(result.curves[selected].cummax()).sub(1)
    ax = drawdown.plot(figsize=(14, 7), linewidth=1)
    ax.set(title="Phase 6 Drawdown Comparison", xlabel="Outer test date", ylabel="Drawdown")
    ax.grid(alpha=.25); ax.figure.tight_layout(); ax.figure.savefig(out / "05_drawdowns.png", dpi=180); plt.close(ax.figure)

    metrics = result.metrics.set_index("Strategy")
    fig, axes = plt.subplots(1, 2, figsize=(15, 7))
    metrics.loc[selected, "Annual Turnover"].sort_values().plot.barh(ax=axes[0], title="Annual turnover")
    metrics.loc[selected, "Estimated Transaction Costs"].sort_values().plot.barh(ax=axes[1], title="Total proportional cost drag")
    fig.tight_layout(); fig.savefig(out / "06_turnover_and_costs.png", dpi=180); plt.close(fig)

    ax = metrics.loc[selected, "Sharpe Ratio"].sort_values().plot.barh(figsize=(11, 7))
    ax.set(title="Standard Sharpe Ratio (6% annual risk-free rate)", xlabel="Sharpe")
    ax.grid(axis="x", alpha=.25); ax.figure.tight_layout(); ax.figure.savefig(out / "07_sharpe_comparison.png", dpi=180); plt.close(ax.figure)

    deltas = []
    for states in (2, 3):
        base = metrics.loc[f"Predictive {states}-State HMM"]
        for family in ("Turnover-Controlled Predictive", "Robust-MVO Predictive", "Hybrid Predictive"):
            name = f"{family} {states}-State HMM"
            deltas.append({"Strategy": name,
                           "Annual Return Δ": metrics.loc[name, "Annual Return"]-base["Annual Return"],
                           "Sharpe Δ": metrics.loc[name, "Sharpe Ratio"]-base["Sharpe Ratio"],
                           "Max Drawdown Δ": metrics.loc[name, "Max Drawdown"]-base["Max Drawdown"]})
    delta = pd.DataFrame(deltas).set_index("Strategy")
    ax = delta.plot.bar(figsize=(13, 7)); ax.axhline(0, color="black", linewidth=.8)
    ax.set_title("Improvement (+) or Deterioration (-) vs Predictive HMM")
    ax.grid(axis="y", alpha=.25); ax.figure.tight_layout()
    ax.figure.savefig(out / "08_experiment_deltas.png", dpi=180); plt.close(ax.figure)

    # Training-only diagnostic; explicitly not outer-test performance.
    diag = result.inner_candidate_scores.groupby(["family", "candidate"])["inner_sharpe"].mean()
    for family in diag.index.get_level_values(0).unique():
        values = diag.loc[family].sort_values().tail(15)
        ax = values.plot.barh(figsize=(12, 7))
        ax.set_title(f"{family.title()} candidates: mean INNER-validation Sharpe (diagnostic)")
        ax.grid(axis="x", alpha=.25); ax.figure.tight_layout()
        ax.figure.savefig(out / f"diagnostic_inner_{family}.png", dpi=180); plt.close(ax.figure)


def main():
    parser = argparse.ArgumentParser(description="Phase 6 nested HMM experiments")
    parser.add_argument("--data-source", choices=["cache", "download"], default="cache")
    parser.add_argument("--initial-train-end", default=INITIAL_TRAIN_END)
    parser.add_argument("--retrain-every", type=int, default=RETRAIN_EVERY)
    parser.add_argument("--initializations", type=int, default=3)
    parser.add_argument("--max-iterations", type=int, default=250)
    args = parser.parse_args()
    result = run_phase6(load_prices(args.data_source), args.initial_train_end,
                        args.retrain_every, args.initializations,
                        args.max_iterations)
    out = Path(__file__).resolve().parent / "outputs" / "phase6"
    out.mkdir(parents=True, exist_ok=True)
    result.metrics.to_csv(out / "PHASE6_RESULTS.csv", index=False)
    result.curves.to_csv(out / "phase6_growth_curves.csv", index_label="Date")
    result.selected_parameters.to_csv(out / "selected_parameters_by_fold.csv", index=False)
    result.inner_candidate_scores.to_csv(out / "inner_candidate_scores.csv", index=False)
    result.folds.to_csv(out / "phase6_folds.csv", index=False)
    for name, frame in result.weights.items():
        safe = name.lower().replace(" ", "_").replace("-", "_")
        frame.to_csv(out / f"weights_{safe}.csv", index_label="Date")
    _save_plots(result, out)
    print("\nPHASE 6 OUTER-TEST RESULTS")
    print(result.metrics.to_string(index=False))
    print("\nSaved to", out)


if __name__ == "__main__":
    main()
