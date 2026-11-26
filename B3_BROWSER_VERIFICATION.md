# B3 actual Firefox verification — v1

**Nine grouped acceptance checks passed in headless Firefox**, with trusted pointer/keyboard interactions through the actual React UI, not direct HTTP order submission. Independent HTTP GETs checked resulting account/ledger state. Tested local URLs: frontend `http://127.0.0.1:5174`, backend `http://127.0.0.1:8010`. Test services were owned by the runners.

Final evidence: [acceptance.json](outputs/b3/v1/browser-v5/acceptance.json), [browser events](outputs/b3/v1/browser-v5/events.json).

Verified genuine Upstox intraday changes, official RELIANCE identity, source/status/time display, automatic updates, explicit virtual account initialization, BUY five, SELL two, cash/fees/holdings, balanced ledger, backend restart with real reauthorization, synthetic isolation, stored HMM/MVO panels and forward abstention. Mobile viewport 390×844 had no horizontal document overflow. Broker execution remained disabled.

During an actual 31-second backend outage the browser displayed stale/disconnected conditions and disabled review. The backend was then restarted and the original authorized virtual account reconciled without copying synthetic balances or changing recorded fills. Expected browser-native local WebSocket errors during deliberate restart/navigation are bounded and classified separately; unexpected Console errors were zero. The browser had no direct Upstox API/signed-endpoint access.

## Screenshots

- [Authorized stock/source](outputs/b3/v1/browser-v5/01_authorized_stock.png)
- [BUY confirmation](outputs/b3/v1/browser-v5/confirmation_BUY.png)
- [SELL confirmation](outputs/b3/v1/browser-v5/confirmation_SELL.png)
- [Holdings after SELL](outputs/b3/v1/browser-v5/02_authorized_after_sell.png)
- [Authorized portfolio](outputs/b3/v1/browser-v5/03_authorized_portfolio.png)
- [Persistent orders](outputs/b3/v1/browser-v5/04_authorized_orders.png)
- [Expired/disconnected reference](outputs/b3/v1/browser-v5/expired_disconnected_reference.png)
- [Mobile provider quote](outputs/b3/v1/browser-v5/05_mobile_authorized_quote.png)
- [Historical HMM remains inactive](outputs/b3/v1/browser-v5/06_historical_hmm_not_active.png)
- [Synthetic separation](outputs/b3/v1/browser-v5/07_synthetic_isolation.png)

Initial unsuccessful attempts remain under separate browser run directories. They exposed the genuine retention defect and transient test-harness navigation/dialog races. No successful settlement is claimed for a failed assertion. v4 passed the main workflow; v5 additionally verified real elapsed quote expiry. Screenshots were inspected, including mobile source labeling and order layout; no credentials or signed upstream URL appear.

Actual after-hours/holiday/auction sessions were not available during this open-session test; their rejection behavior is covered by synthetic official-schema protocol fixtures, not claimed as real-session browser evidence. No full-depth or index entitlement was tested. Current-session charts show received observations only and may initially be empty; historical daily bars remain a separate labeled series.
