import numpy as np
import pandas as pd

from src.config import TRADING_DAYS, MODEL_SCORE_WEIGHTS, RISK_FREE_RATE


def max_drawdown(cumulative):
    cumulative = pd.Series(cumulative).dropna()
    return (cumulative / cumulative.cummax() - 1).min()


def calculate_metrics(returns, cumulative, turnover=None, transaction_costs=None,
                      risk_free_rate=RISK_FREE_RATE):
    """Standard metrics from net log returns plus labeled legacy definitions."""
    log_returns = pd.Series(returns).dropna()
    curve = pd.Series(cumulative).reindex(log_returns.index).dropna()
    log_returns = log_returns.reindex(curve.index)
    simple = np.expm1(log_returns)
    years = len(simple) / TRADING_DAYS
    cumulative_return = float(curve.iloc[-1] - 1) if len(curve) else np.nan
    annual_return = ((1 + cumulative_return) ** (1 / years) - 1
                     if years > 0 and cumulative_return > -1 else np.nan)
    annual_volatility = float(simple.std(ddof=1) * np.sqrt(TRADING_DAYS))
    daily_rf = (1 + risk_free_rate) ** (1 / TRADING_DAYS) - 1
    sharpe = (float((simple.mean() - daily_rf) / simple.std(ddof=1)
                    * np.sqrt(TRADING_DAYS))
              if simple.std(ddof=1) > 0 else np.nan)
    drawdown = max_drawdown(curve)
    annual_turnover = (float(pd.Series(turnover).reindex(simple.index).fillna(0).mean()
                             * TRADING_DAYS) if turnover is not None else 0.0)
    total_cost = (float(pd.Series(transaction_costs).reindex(simple.index).fillna(0).sum())
                  if transaction_costs is not None else 0.0)
    legacy_annual_return = float(np.exp(log_returns.mean() * TRADING_DAYS) - 1)
    legacy_log_vol = float(log_returns.std(ddof=1) * np.sqrt(TRADING_DAYS))
    return {
        "Annual Return": annual_return, "Cumulative Return": cumulative_return,
        "Annual Volatility": annual_volatility, "Sharpe Ratio": sharpe,
        "Max Drawdown": drawdown,
        "Calmar Ratio": annual_return / abs(drawdown) if drawdown < 0 else np.nan,
        "Annual Turnover": annual_turnover,
        "Estimated Transaction Costs": total_cost,
        "Final Value (Initial ₹100)": 100 * (1 + cumulative_return),
        "Risk-Free Rate": risk_free_rate,
        "Legacy Annual Return": legacy_annual_return,
        "Legacy Sharpe Ratio": (legacy_annual_return / legacy_log_vol
                                if legacy_log_vol > 0 else np.nan),
    }


def build_metrics_table(results):
    rows = []
    for strategy_name, data in results.items():
        metrics = calculate_metrics(data["returns"], data["cumulative"],
                                    data.get("turnover"), data.get("costs"))
        metrics["Strategy"] = strategy_name
        rows.append(metrics)
    table = pd.DataFrame(rows)
    columns = ["Strategy", "Annual Return", "Cumulative Return",
               "Annual Volatility", "Sharpe Ratio", "Max Drawdown",
               "Calmar Ratio", "Annual Turnover", "Estimated Transaction Costs",
               "Final Value (Initial ₹100)", "Risk-Free Rate",
               "Legacy Annual Return", "Legacy Sharpe Ratio"]
    return table[columns]


def add_model_selection_score(metrics_table):
    """Descriptive ranking only; never used to tune against the outer test."""
    scored = metrics_table.copy()
    scored["Score"] = 0.0
    specs = [("Sharpe Ratio", "sharpe", True),
             ("Annual Return", "return", True),
             ("Max Drawdown", "drawdown", False)]
    for metric, alias, higher in specs:
        values = scored[metric].abs() if metric == "Max Drawdown" else scored[metric]
        ranks = values.rank(method="average", ascending=not higher)
        normalized = (len(scored) - ranks) / max(len(scored) - 1, 1)
        scored["Score"] += MODEL_SCORE_WEIGHTS.get(alias, 0.0) * normalized
    return scored.sort_values("Score", ascending=False).reset_index(drop=True)


def print_best_model(scored_table):
    best = scored_table.iloc[0]
    print(f"Best descriptive outer-test result: {best['Strategy']} "
          f"(score={best['Score']:.4f}). This is not a tuning decision.")
