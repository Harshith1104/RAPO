# Execution Realism and Scientific Limits

Phase A1 is an exact simulation of its documented synthetic rules. It is not a
historical HFT backtest and makes no profitability claim.

- A hypothetical order was not in the historical queue.
- A price touch does not prove a fill.
- Queue position, cancels ahead, partial fills, hidden liquidity, latency, feed
  loss, exchange-specific priority, and adverse selection affect real fills.
- Local function-processing latency is not network or exchange round-trip latency.
- Mid marks are accounting references, not executable prices.
- Top-of-book liquidation values ignore depth and market impact.
- Synthetic market events do not reproduce any real exchange.

Phase A2 should parse a documented legal feed format, reconstruct historical
books, separate observed events from counterfactual strategy orders, model
latency/queue assumptions explicitly, and validate replay against known checksums
or snapshots. Matching rules for a specific venue must not be inferred from this
generic book.

Phase A3.1 implements a research simulator under these restrictions:

- Conservative passive fills require observed trade flow, an aggressor direction
  inferable from information available before the print, and depletion of an
  estimated visible queue ahead.
- Reference fills use a smaller queue estimate and a documented tick-rule
  fallback. Optimistic fills are upper-bound sensitivity cases and carry an
  explicit assumption label.
- Marketable hypothetical orders consume only displayed top-of-book quantity
  and are labeled as a displayed-liquidity assumption.
- Strategy activity is stopped on invalid reconstruction intervals. Reference
  damage persists for the instrument session; a later plausible quote does not
  silently repair an unknown book history.
- Decision-to-fill latency includes resting time. It is not a measurement of
  network or NSE gateway performance.
- All sample outputs are illustrative because one incomplete sample session is
  inadequate for alpha estimation, parameter selection, or statistical claims.

See the repository-root `NSE_A3_1_EXECUTION_ASSUMPTIONS.md` and
`NSE_A3_1_DATA_READINESS_REPORT.md` for the precise model definitions and the
data qualification decision.

