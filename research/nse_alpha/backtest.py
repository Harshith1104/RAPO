from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import CostScenario, ResearchConfig
from .data import ResearchPanel


@dataclass
class BacktestResult:
    strategy: str
    daily: pd.DataFrame
    holdings: pd.DataFrame
    trades: pd.DataFrame
    violations: pd.DataFrame


def cost_breakdown(notional: float, side: str, cost: CostScenario) -> dict[str, float]:
    brokerage = notional * cost.brokerage_bps / 10_000
    exchange = notional * cost.exchange_bps / 10_000
    sebi = notional * cost.sebi_bps / 10_000
    stt_bps = cost.stt_buy_bps if side == "buy" else cost.stt_sell_bps
    stt = notional * stt_bps / 10_000
    stamp = notional * cost.stamp_buy_bps / 10_000 if side == "buy" else 0.0
    gst = cost.gst_rate * (brokerage + exchange + sebi)
    slippage = notional * cost.slippage_bps / 10_000
    impact = notional * cost.impact_bps / 10_000
    return {
        "brokerage": brokerage, "stt": stt, "exchange_charge": exchange,
        "sebi_charge": sebi, "stamp_duty": stamp, "gst": gst,
        "slippage": slippage, "market_impact": impact,
        "total_cost": brokerage + stt + exchange + sebi + stamp + gst + slippage + impact,
    }


def run_backtest(
    strategy: str,
    targets_at_close: pd.DataFrame,
    panel: ResearchPanel,
    config: ResearchConfig,
    *,
    start: str,
    end: str,
    rebalance_dates: pd.DatetimeIndex,
    cost_scenario: CostScenario | None = None,
) -> BacktestResult:
    """Dollar-accounting simulator: close-t decisions execute at open t+1."""
    cost = cost_scenario or config.cost
    index = panel.adjusted_close.loc[start:end].index
    columns = list(panel.symbols)
    target_decisions = targets_at_close.reindex(index=panel.adjusted_close.index, columns=columns).fillna(0)
    executable_targets = target_decisions.shift(1).reindex(index).fillna(0)
    overnight = panel.overnight_returns.reindex(index=index, columns=columns)
    intraday = panel.intraday_returns.reindex(index=index, columns=columns)
    raw_open = panel.raw_open.reindex(index=index, columns=columns)
    raw_dollar_volume = panel.volume * panel.raw_close
    adv = raw_dollar_volume.rolling(
        config.liquidity_lookback, min_periods=config.liquidity_lookback
    ).mean().shift(1).reindex(index=index, columns=columns)

    holdings = pd.Series(0.0, index=columns)
    cash = float(config.initial_cash_inr)
    prior_nav = cash
    daily_rows, holding_rows, trade_rows, violation_rows = [], [], [], []
    rebalance_set = set(pd.DatetimeIndex(rebalance_dates))

    for date in index:
        overnight_row = overnight.loc[date].replace([np.inf, -np.inf], np.nan)
        held_missing = holdings.gt(1e-8) & overnight_row.isna()
        if held_missing.any():
            violation_rows.append({
                "date": date, "type": "missing_held_price",
                "detail": ",".join(held_missing[held_missing].index),
            })
        holdings *= 1 + overnight_row.fillna(0.0)
        nav_open = float(cash + holdings.sum())
        total_cost = 0.0
        gross_trade = 0.0
        rebalance = date in rebalance_set
        if rebalance and nav_open > 0:
            target = executable_targets.loc[date].clip(lower=0, upper=config.max_weight)
            if target.sum() > 1 + 1e-9:
                violation_rows.append({"date": date, "type": "target_sum", "detail": str(target.sum())})
                target = target / target.sum()
            desired = target * nav_open
            requested = desired - holdings
            open_row, adv_row = raw_open.loc[date], adv.loc[date]
            # Unknown current opens cannot be traded.  ADV is prior-data only.
            requested = requested.where(open_row.notna(), 0.0)
            illiquid_buy = (requested > 0) & (adv_row < config.minimum_adv_inr)
            requested.loc[illiquid_buy] = 0.0
            capacity = adv_row.fillna(0).clip(lower=0) * config.max_participation
            trades = requested.clip(lower=-capacity, upper=capacity)
            trades.loc[trades.abs() < config.min_trade_inr] = 0.0
            turnover = float(trades.abs().sum() / nav_open)
            if turnover > config.max_one_way_turnover:
                trades *= config.max_one_way_turnover / turnover

            # Sell first so proceeds may fund buys.
            for symbol, signed in trades[trades < 0].items():
                amount = min(-float(signed), float(holdings[symbol]))
                if amount <= 0:
                    continue
                breakdown = cost_breakdown(amount, "sell", cost)
                holdings[symbol] -= amount
                cash += amount - breakdown["total_cost"]
                total_cost += breakdown["total_cost"]
                gross_trade += amount
                trade_rows.append({
                    "strategy": strategy, "decision_date": target_decisions.index[
                        target_decisions.index.get_loc(date) - 1
                    ] if target_decisions.index.get_loc(date) > 0 else pd.NaT,
                    "execution_date": date, "symbol": symbol, "side": "sell",
                    "notional": amount, "raw_open": float(open_row[symbol]),
                    "adv_inr": float(adv_row[symbol]), "participation": amount / adv_row[symbol],
                    **breakdown,
                })

            buys = trades[trades > 0].copy()
            required = sum(
                float(amount) + cost_breakdown(float(amount), "buy", cost)["total_cost"]
                for amount in buys
            )
            scale = min(1.0, cash / required) if required > 0 else 1.0
            if scale < 1 - 1e-12:
                violation_rows.append({
                    "date": date, "type": "funding_scaled",
                    "detail": f"buy scale={scale:.8f}",
                })
            buys *= scale
            for symbol, amount_value in buys.items():
                amount = float(amount_value)
                if amount < config.min_trade_inr:
                    continue
                breakdown = cost_breakdown(amount, "buy", cost)
                funding = amount + breakdown["total_cost"]
                if funding > cash + 1e-7:
                    raise RuntimeError("buy funding invariant violated")
                holdings[symbol] += amount
                cash -= funding
                total_cost += breakdown["total_cost"]
                gross_trade += amount
                trade_rows.append({
                    "strategy": strategy, "decision_date": target_decisions.index[
                        target_decisions.index.get_loc(date) - 1
                    ] if target_decisions.index.get_loc(date) > 0 else pd.NaT,
                    "execution_date": date, "symbol": symbol, "side": "buy",
                    "notional": amount, "raw_open": float(open_row[symbol]),
                    "adv_inr": float(adv_row[symbol]), "participation": amount / adv_row[symbol],
                    **breakdown,
                })

        holdings *= 1 + intraday.loc[date].replace([np.inf, -np.inf], np.nan).fillna(0.0)
        nav_close = float(cash + holdings.sum())
        net_return = nav_close / prior_nav - 1 if prior_nav > 0 else np.nan
        gross_return = (nav_close + total_cost) / prior_nav - 1 if prior_nav > 0 else np.nan
        weights = holdings / nav_close if nav_close > 0 else holdings * 0
        daily_rows.append({
            "date": date, "strategy": strategy, "nav": nav_close,
            "net_return": net_return, "gross_return": gross_return,
            "cash": cash, "cash_weight": cash / nav_close if nav_close else np.nan,
            "equity_exposure": float(weights.sum()), "gross_trade": gross_trade,
            "turnover": gross_trade / nav_open if nav_open else 0.0,
            "transaction_cost": total_cost, "rebalance": rebalance,
            "holdings_count": int((holdings > 1e-8).sum()),
            "concentration_hhi": float((weights ** 2).sum()),
        })
        holding_rows.append({"date": date, "strategy": strategy, **weights.to_dict()})
        if cash < -1e-6 or (weights < -1e-12).any() or weights.max() > config.max_weight + 0.025:
            violation_rows.append({
                "date": date, "type": "post_trade_invariant",
                "detail": f"cash={cash}, max_drifted_weight={weights.max()}",
            })
        prior_nav = nav_close

    daily = pd.DataFrame(daily_rows).set_index("date")
    holdings_frame = pd.DataFrame(holding_rows).set_index("date")
    trades_frame = pd.DataFrame(trade_rows)
    violations_frame = pd.DataFrame(violation_rows)
    return BacktestResult(strategy, daily, holdings_frame, trades_frame, violations_frame)
