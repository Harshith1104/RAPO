# RAMA-X — bounded data repair and observations

Existing hash-qualified **1,733 sessions × 40 stocks; 67,336 screened exploratory returns**, 2017–2023. No 2024–2025 holdout reuse. [Input binding](outputs/b4_2/v2/input_binding.json) and copied panel are versioned; old data/manifests remain immutable.

## Actual new source checks

[Official V3 history](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) was used for a manageable unchanged-ISIN subset: ICICIBANK, INFY, TCS. Six ordinary authorized GETs (three daily, three weekly), 0.5-second pacing, capped response bytes, no retries. All six succeeded. Original payloads, retrieval times, URLs and hashes are retained privately under v1; [receipts](outputs/b4_2/v2/acquisition.json). No token or signed URL is logged.

| Symbol | Daily candles | Admitted-return cross-source agreement | Weekly close comparisons / matches |
|---|---:|---:|---:|
| ICICIBANK | 1,731 | 1,695 | 365 / 365 |
| INFY | 1,731 | 1,676 | 365 / 365 |
| TCS | 1,731 | 1,639 | 365 / 365 |

Daily/weekly consistency is within the provider, not independent exchange certification. **5,010 analytical intervals** corroborate the existing screened percentage returns to 1e−4 absolute return tolerance. Disagreement or existing exclusion never gets repaired by filling. [Row statuses and hashes](outputs/b4_2/v1/return_reconciliation.parquet). All three files miss official-calendar special sessions **2017-10-19 and 2018-11-07**; source gaps are explicit, not skipped-over “daily” continuity claims.

Twelve sampled NSE OHLC comparisons match across the three symbols; only six have independently accepted archive origin. The others are lower-grade references. None proves full 2017–2023 units or actions. Categories: exact independently supported sampled prices; exploratory corroborated analytical returns; excluded invalid/missing/action/identity intervals. No observation is upgraded to independently verified adjusted/total return.

Two further bounded identity probes use **known, not guessed**, DRREDDY archived INE089A01023 and current INE089A01031. Archived key returned HTTP400; current key returned HTTP200/two candles for 16–17 January 2023. [Probe record](outputs/b4_2/v2/older_identity_probe.json). Current-key historical output is **not** proof of raw historical units or an automatically authorized ISIN splice. Thus eight new requests total: seven successful originals, one unavailable identity; no workaround. Four B3.1 changed-ISIN chains remain unresolved.

B4's original HDFCBANK half-scale mismatch and action endpoint's missing development history remain evidence. [Official corporate-actions contract](https://upstox.com/developer/api-documentation/get-corporate-actions/) does not guarantee that returned latest events exhaust the past. No inverse split, bonus, demerger, dividend reinvestment or price adjustment is invented; no double adjustment applied.

## Execution boundary

No defensible **continuous share-unit/action/publication chain** was formed, even in this smaller subset; no limited historical fills or P&L are reported. Three matching tickers alone also cannot meet the .9 equity/.1 cap allocation constraint. Forecast/risk hypotheses nonetheless ran on existing screened returns. The remaining minimum evidence is authentic contiguous execution units, historical identity continuity, complete relevant action entitlements and a documented decision/execution availability convention; see B4's exact data request. Underlying survivor bias and shared upstream exchange dependence remain. Private read-only access is not public redistribution permission.

