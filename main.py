"""PRIMARY ENTRY POINT: leakage-free walk-forward historical evaluation.

Keep using future_6_month_forecast.py for the separate June-December 2026
out-of-sample simulation. Historical performance is written separately
under outputs/walk_forward/ to avoid confusing it with old in-sample files.
"""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from src.config import TICKERS, INITIAL_TRAIN_END, RETRAIN_EVERY
from src.walk_forward import run_walk_forward
from src.data_quality import audit_prices


def load_prices(kind):
    if kind == 'download':
        from src.data_loader import download_prices
        return download_prices()
    path = Path(__file__).resolve().parent / 'outputs' / 'price_cache.csv'
    if not path.exists():
        raise FileNotFoundError(f'No cached data at {path}; try --data-source download')
    prices = pd.read_csv(path, index_col=0, parse_dates=True)
    if any(t not in prices.columns for t in TICKERS):
        raise ValueError(f'Cache does not contain all tickers {TICKERS}')
    return prices[TICKERS]


def main():
    parser = argparse.ArgumentParser(description='Causal HMM portfolio walk-forward backtest')
    parser.add_argument('--data-source', choices=['cache', 'download'], default='cache')
    parser.add_argument('--initial-train-end', default=INITIAL_TRAIN_END,
                        help='First training window uses only prices through this date')
    parser.add_argument('--retrain-every', type=int, default=RETRAIN_EVERY,
                        help='Trading days between model refits')
    parser.add_argument('--initializations', type=int, default=3)
    parser.add_argument('--max-iterations', type=int, default=250)
    args = parser.parse_args()

    prices = load_prices(args.data_source)
    print('Cached/downloaded prices:', prices.index.min().date(), 'through', prices.index.max().date())
    result = run_walk_forward(
        prices, initial_train_end=args.initial_train_end,
        retrain_every=args.retrain_every,
        n_initializations=args.initializations, max_iterations=args.max_iterations,
    )
    out = Path(__file__).resolve().parent / 'outputs' / 'walk_forward'
    out.mkdir(parents=True, exist_ok=True)
    audit_prices(prices, Path(__file__).resolve().parent / 'outputs' /
                 'price_cache_backup.csv').to_csv(out / 'data_quality_audit.csv', index=False)
    result.metrics.to_csv(out / 'oos_performance_metrics.csv', index=False)
    result.metrics.to_csv(out / 'strategy_comparison.csv', index=False)
    result.curves.to_csv(out / 'oos_growth_curves.csv', index_label='Date')
    result.daily_returns.to_csv(out / 'oos_daily_log_returns.csv', index_label='Date')
    result.weights_2.to_csv(out / 'oos_weights_2_state.csv', index_label='Date')
    result.weights_3.to_csv(out / 'oos_weights_3_state.csv', index_label='Date')
    result.filtered_probabilities_2.to_csv(out / 'oos_filtered_probs_2_state.csv', index_label='Date')
    result.filtered_probabilities_3.to_csv(out / 'oos_filtered_probs_3_state.csv', index_label='Date')
    result.predictive_weights_2.to_csv(out / 'oos_predictive_weights_2_state.csv', index_label='Date')
    result.predictive_weights_3.to_csv(out / 'oos_predictive_weights_3_state.csv', index_label='Date')
    result.predicted_probabilities_2.to_csv(out / 'oos_next_state_probs_2_state.csv', index_label='Date')
    result.predicted_probabilities_3.to_csv(out / 'oos_next_state_probs_3_state.csv', index_label='Date')
    result.audit.to_csv(out / 'walk_forward_folds.csv', index=False)

    fig, ax = plt.subplots(figsize=(13, 6))
    for name in result.curves:
        ax.plot(result.curves.index, 100 * result.curves[name], label=name)
    ax.set_title('Genuine Walk-Forward Out-of-Sample Portfolio Growth')
    ax.set_ylabel('Portfolio value from initial 100')
    ax.set_xlabel('Test date')
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / 'oos_growth_comparison.png', dpi=180)
    plt.close(fig)

    drawdowns = result.curves.div(result.curves.cummax()).sub(1)
    fig, ax = plt.subplots(figsize=(13, 6))
    drawdowns.plot(ax=ax, linewidth=1)
    ax.set(title='Out-of-Sample Drawdown Comparison', ylabel='Drawdown', xlabel='Test date')
    ax.grid(alpha=0.25); fig.tight_layout()
    fig.savefig(out / 'oos_drawdown_comparison.png', dpi=180); plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex=True, sharey=True)
    weight_frames = [(result.weights_2, 'Original 2-State'),
                     (result.weights_3, 'Original 3-State'),
                     (result.predictive_weights_2, 'Predictive 2-State'),
                     (result.predictive_weights_3, 'Predictive 3-State')]
    for ax, (frame, title) in zip(axes.flat, weight_frames):
        frame.plot(ax=ax, linewidth=.8); ax.set_title(title); ax.set_ylim(0, 1)
        ax.grid(alpha=.2)
    fig.suptitle('Actual Invested Portfolio Weights'); fig.tight_layout()
    fig.savefig(out / 'oos_dynamic_weights.png', dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 6))
    result.metrics.set_index('Strategy')['Annual Turnover'].sort_values().plot.barh(ax=ax)
    ax.set(title='Annual Turnover Comparison', xlabel='One-way weight turnover per year')
    ax.grid(axis='x', alpha=.25); fig.tight_layout()
    fig.savefig(out / 'oos_turnover_comparison.png', dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 6))
    result.metrics.set_index('Strategy')[['Annual Return', 'Sharpe Ratio',
                                           'Max Drawdown']].plot.bar(ax=ax)
    ax.set_title('Out-of-Sample Performance Metrics'); ax.grid(axis='y', alpha=.25)
    fig.tight_layout(); fig.savefig(out / 'oos_metrics_comparison.png', dpi=180)
    plt.close(fig)

    print('\nGENUINE OUT-OF-SAMPLE METRICS')
    print(f'Test interval: {result.first_test_date.date()} to {result.last_test_date.date()}')
    print(result.metrics.to_string(index=False))
    print('\nFiles saved to:', out)
    print('Historical numbers in outputs/performance_metrics.csv are LEGACY IN-SAMPLE;')
    print('they are NOT the updated out-of-sample backtest results.')


if __name__ == '__main__':
    main()
