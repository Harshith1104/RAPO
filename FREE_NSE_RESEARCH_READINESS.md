# Free NSE Research Readiness

## Qualified daily universe

Forty equities are admitted for 2017-01-02 through 2025-12-31:

`ADANIPORTS, APOLLOHOSP, ASIANPAINT, AXISBANK, BAJAJ-AUTO, BAJAJFINSV,
BAJFINANCE, BHARTIARTL, BRITANNIA, CIPLA, COALINDIA, DIVISLAB, DRREDDY,
EICHERMOT, GRASIM, HCLTECH, HDFCBANK, HINDALCO, HINDUNILVR, ICICIBANK,
INDUSINDBK, INFY, ITC, JSWSTEEL, KOTAKBANK, LT, MARUTI, NESTLEIND, NTPC,
ONGC, POWERGRID, RELIANCE, SBIN, SUNPHARMA, TATASTEEL, TCS, TECHM, TITAN,
ULTRACEMCO, WIPRO`.

NIFTY 50 and India VIX are also qualified over the same bounded interval.

| Research use | Readiness | Boundary |
|---|---|---|
| Daily HMM | Ready for future research | Use qualified dates only; choose adjusted or unadjusted returns explicitly. No model was trained in A3.2B. |
| Daily cross-sectional momentum | Ready for future research | Forty synchronized equities; corporate actions and point-in-time universe membership remain research controls. |
| Daily mean reversion | Ready for future research | Daily frequency only; not an intraday execution claim. |
| Multi-stock portfolio optimization | Ready for future research | Chronological synchronized API is operational; existing Phase 6 metrics and algorithms remain unchanged. |
| Market-regime classification | Ready for future research | NIFTY 50 and India VIX are available with source metadata. |
| Walk-forward strategy research | Infrastructure ready | `as_of` boundary prevents future-date loading; strategy training was intentionally not run. |
| Intraday HMM / intraday alpha | **Not ready** | No legitimately approved one-minute source was downloaded. |
| Order-book reconstruction | Separate existing capability | OHLCV is never passed to the C++ order-event parser and cannot reproduce queues. |

## Scientific limitations

- The 40 names were chosen as a present-day liquid research pilot, not from
  historical constituent membership. Survivorship and look-ahead selection bias
  must be disclosed in any historical result.
- Repository prices originate from a `yfinance`/Yahoo-based pipeline rather than
  an official exchange history product. The bounded quality gate reduces observed
  defects but does not certify exchange-grade accuracy.
- Corporate-action fields exist, but adjustment correctness was not independently
  cross-validated against a second licensed source.
- The source license is noncommercial. It cannot be placed behind a public or
  commercial paper-trading website without a separate rights review/permission.
- No alpha, HMM, portfolio or profitability result was produced in this phase.
