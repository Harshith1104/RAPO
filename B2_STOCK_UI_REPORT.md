# B2 — stock discovery, streaming UI and portfolio

The existing frontend now presents the original **NSE QuantLab — Research & Paper Trading** interface. The design uses simple discovery/detail patterns, not Groww logos, trademarks, source, illustrations or proprietary assets. Light/dark themes, responsive panels, source banners, restrained movement colors with signed text and reduced-motion CSS are implemented.

## Working surfaces

- Explore: 40 supported research equities, ticker/name search, persistent watchlist, server-generated demo prices and timestamps. Reference display names are provided for common equities; missing names remain tickers, not invented fundamentals. NIFTY 50 displays unavailable without qualified index access. No unsupported top-movers ranking appears.
- `/stocks/RELIANCE` and equivalent URLs: dedicated equity header, identity-reference date/series, source, available price/change, watchlist, chart and order ticket. Synthetic changes are versus the synthetic anchor, never genuine NSE day moves.
- Charts: maintained Lightweight Charts 5.2 integration, React lifecycle cleanup, crosshair/tooltip, responsive canvas, library zoom/pan, line and actual historical OHLC candles, and historical volume. Attribution is retained. [Library documentation](https://tradingview.github.io/lightweight-charts/docs).
- Data separation: an animated synthetic tick chart is never joined to historical prices. Historical 1D/intraday is disabled because the archive has only daily bars. 1W/1M/3M/1Y use 5/21/63/252 observation windows; ALL uses available stored history. No interpolated intraday candles or synthetic volume are created.
- Stock tabs: Overview, Price History, Quant Signals, Risk, HMM Regimes, Portfolio Allocation, Research Data Quality.
- Portfolio/Orders: virtual cash, holdings, valid synthetic marks, cost basis, synthetic P&L, exposure, fees, order results and balanced journal. Expired marks produce unavailable valuation. Recent activity is limited to the existing latest-500 API view; SQLite retains complete history.
- Strategy/Quant Labs: saved forecasts, covariance diagnostics, audited historical filtered HMM outputs and stored allocation comparisons. Forward strategy controls are explicitly blocked when prerequisites are absent.

## Order experience

The selected synthetic source obtains updates automatically through one WebSocket. No Generate button is needed per tick. Quantity/notional/fees/cash are recalculated, while the reviewed instruction freezes its own accepted quote. Every manual order still needs acknowledgment, review and a separate Place action. Changed/expired reviewed prices require a fresh review and approval; there is no silent repricing. Success/rejection messages and refreshed account/history follow the response. Missing/stale data expose Refresh Quote and explanatory guidance. The mobile ticket remains in normal document flow so its confirmation button cannot overlap its header.

## Screenshots

Final order/research evidence: `outputs/b2/v1/browser_verified/`.

1. [Explore/watchlist](outputs/b2/v1/browser_verified/01_explore_watchlist.png)
2. [RELIANCE stock detail](outputs/b2/v1/browser_verified/02_stock_detail.png)
3. [Synthetic streaming chart](outputs/b2/v1/browser_verified/03_synthetic_stream.png)
4. [BUY confirmation](outputs/b2/v1/browser_verified/04_buy_confirmation.png)
5. [Holdings after BUY/SELL](outputs/b2/v1/browser_verified/05_holdings_after_trades.png)
6. [Portfolio](outputs/b2/v1/browser_verified/06_portfolio.png)
7. [HMM Strategy Lab](outputs/b2/v1/browser_verified/07_hmm_strategy.png)
8. [MVO comparison](outputs/b2/v1/browser_verified/08_mvo_comparison.png)
9. [Loaded mobile stock page](outputs/b2/v1/theme_verified/mobile_stock_loaded.png)

Additional evidence: [historical candles](outputs/b2/v1/browser_verified/historical_candles.png), [dark theme after reload](outputs/b2/v1/theme_verified/dark_stock_loaded.png). The earlier mobile screenshot captured an initial waiting state; the final mobile image deliberately waits for multiple populated stream points.

Verified browser scope includes navigation, charts rendering, data-source labels, price updates, watchlist, historical controls, desktop/mobile orders, mode isolation and theme persistence. Native library zoom/pan and comprehensive accessibility/cross-browser conformance were not exhaustively gesture-audited. No authenticated public hosting or genuine market-feed UI claim is made.
