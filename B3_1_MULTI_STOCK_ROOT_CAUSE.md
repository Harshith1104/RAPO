# B3.1 — Multi-stock root cause

Version 1 · 23 October 2026 · private localhost paper terminal only.

## Confirmed failure boundary

The original official mapping and `select_pilot()` covered five symbols. `read_mapping()` rejected other mapping sizes; `PilotProvider.run()` also enforced a five-key upstream limit. RELIANCE was in this set; ADANIPORTS was not. Thus ADANIPORTS first failed **before subscription**, not because a valid ADANIPORTS Protobuf price was lost in React. A connected socket could truthfully serve RELIANCE while supplying no ADANIPORTS observation.

New adversarial tests demonstrated the original 40-key subscription failure; retained output: [regressions_before.log](outputs/b3_1/v1/regressions_before.log). No unverified current price was substituted.

## Focused repairs

- `b3_universe.py`: independently versioned, hashed official-master projection for the existing 40-stock universe; exact exchange/segment/type/key/identity validation, duplicates and unsupported identities rejected. Twenty-four-hour expiry enforced at load and during paper eligibility. The old pilot mapping remains intact.
- `b3_provider.py`: one shared, bounded 40-key binary LTPC subscription; fresh authorization and complete restoration on reconnect; per-symbol subscription intent, actual delivery, timestamps, changes, and eligibility. A quiet data heartbeat is not falsely reported as a socket disconnection.
- `b2_provider.py`: an invalid numeric price is dropped for that instrument without aborting valid peers in the same frame.
- `b2_api.py`: read-only instrument-status endpoint; quote, status and generation captured consistently under the provider lock. Authorized browser fan-out is 250 ms; synthetic cadence remains three seconds.
- `marketState.ts` / `useMarketStream.ts`: complete authorized snapshots cannot retain quotes from an old upstream generation. A genuine reconnect encountered in browser run 3 exposed this additional cache hazard; the old-session reducer now has adversarial coverage.
- Stock, market/watchlist, chart, provenance and order-ticket views: individual state, current official identity, explicit source and research-history separation; native dialog keyboard containment.

The original transaction engine, provider account settlement, fees, idempotency, quote lifetime and exact-price re-acceptance rules were not relaxed. Run 1's repeated honest 409 re-quotes revealed the three-second browser delay; reducing authorized delivery latency fixed usability without accepting changed prices silently.

## Verified contracts

Official V3 requires binary JSON subscriptions using `sub`, `ltpc`, and `instrumentKeys`; incoming data is Protobuf. Our single 40-key subscription is below the documented normal LTPC limit (5,000 keys in that mode; combined-mode rules differ). See [Upstox V3 feed](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/). Reconnect obtains a new authorized socket URL; it is never exported. See [V3 authorization](https://upstox.com/developer/api-documentation/get-market-data-feed-authorize-v3/).

A sent subscription is not an inferred acknowledgment. Actual accepted provider observations independently establish delivery. See the instrument-level evidence and caveats in [coverage](B3_1_INSTRUMENT_COVERAGE.md).

