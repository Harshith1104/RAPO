# Daily input and timestamp audit

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

| symbol | sessions | observations | missing_sessions | valid_daily_returns | adjustment_mismatches | intraday_timestamp_present |
| --- | --- | --- | --- | --- | --- | --- |
| NIFTY_50 | 1731 | 1725 | 6 | 1718 | 0 | 0 |
| INDIA_VIX | 1731 | 1715 | 16 | 1695 | 0 | 0 |

Session clock: existing NSE market-calendar implementation plus documented special sessions (2019-10-27, 2020-11-14 within this window). No weekday compression or inserted holiday returns. Missing NIFTY closes invalidate both adjacent returns; missing targets are never zero-filled. Missing VIX is not forward-filled. All admitted observations lie on this clock.

Vendor adjusted/raw index close ratios reconcile with factor 1; zero adjustment mismatches. Index membership/reconstitution and historical methodology are vendor/exchange limitations, not independently reconstructed constituent baskets. No stock-selection universe or corporate-action alpha is introduced. VIX levels are positive and used as annualized percent, not treated as equity adjusted returns.

Daily timestamp fields are absent. Forecasts are retrospectively constructed after the nominal close, before future-session labels; this is a causal daily information-set assumption, NOT certified feed/publication latency or proof of live receipt. VIX receives a full canonical session lag to reduce same-day publication ambiguity; unknown historical revisions remain unverified. Gate A admits conditional daily-index risk research only. Strict publication-time or executable-price certification remains BLOCKED.

Qualified ResearchDataStore reads use as_of=2023-12-31; raw later years are neither labels nor fitting data. Source is the pre-existing pinned academic/noncommercial supplier snapshot; no new download, rights grant or acquisition. `input_provenance.json` records normalized file hashes and catalogue permission metadata; these hashes cover the full source files, but admitted frames stop in 2023. Root manifest and code hashes are in validation receipt. Existing source licence/attribution obligations remain unchanged.
