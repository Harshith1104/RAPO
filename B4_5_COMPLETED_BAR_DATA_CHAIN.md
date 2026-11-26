# B4.5 — completed daily-bar chain

Version: B45-V1, 23 October 2026. **Authorized source collection verified; current model inputs blocked.** No trading activation.

## Actual collection

Seven GETs succeeded with HTTP 200, one attempt each: one official Upstox NSE instrument master, two corporate-action responses, and two daily snapshots for each of ICICIBANK and INFY. No endpoint bypass, mirror, synthetic substitution, or repeated inaccessible request was used.

| Instrument | First daily retrieval, UTC | Second retrieval, UTC | Distinct stable bars |
|---|---|---|---:|
| ICICIBANK | 2026-10-23 16:13:27.441106 | 16:13:29.723818 | 7 |
| INFY | 2026-10-23 16:13:30.948059 | 16:13:33.274007 | 7 |

Sessions for both: October 13, 14, 15, 16, 19, 21 and 22. **28 observations, 14 distinct completion-qualified bars, zero revisions.** October 23 was requested but absent for both stocks; it was not manufactured or replaced with an LTPC quote. Master retrieval: 16:13:26.030926 UTC. Five distinct original response files are retained privately with SHA-256 hashes and mode0600; identical second snapshots reuse their original file.

[Source receipts](outputs/b4_5/v1/snapshots/final-v1/source_availability.json), [normalized observations](outputs/b4_5/v1/snapshots/final-v1/completed_candles.json), [validation](outputs/b4_5/v1/snapshots/final-v1/validation_results.json).

## Completion and availability

`HistoricalCandleSource` only permits constructed historical-daily, corporate-action and instrument-master GETs. It bounds bytes/date ranges, paces requests by at least0.5seconds, retries transient failures at most once, and stops on401/403/429. Existing secure settings handle credentials; no token is archived.

`DataChain` checks seven-field daily records, midnight IST timestamps, OHLC consistency, positive finite prices, integer nonnegative volume, conflicting duplicates and observation ordering. A versioned configurable policy requires **two identical observations**, both after the documented session close plus at least30minutes, separated by at least2seconds. Unsafe policy settings are rejected. This is an operational stability rule, not a guarantee against later provider correction. Identity/action eligibility is separate: all14 bars still have `eligible_for_prediction_at=null`.

Internal instants are UTC; exchange dates are Asia/Kolkata. First observation, retrieval, validation, completion qualification, source/content hashes and revisions are recorded separately. **Source publication times remain unknown.** Old candle dates are not retroactive availability evidence. Current features may only consume material observed before the new prediction.

The bounded October2026 calendar uses [NSE CM circular71775](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf), excluding October2/20. It does not claim coverage outside October or invent exceptional-session hours. Special-session and closure revisions require explicit evidence registration. The current calendar lacks sufficient lookback and20 future sessions for inference.

Upstox documents the [daily historical response](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) separately from [intraday candles](https://upstox.com/developer/api-documentation/v3/get-intra-day-candle-data/). Read-only access follows the [Analytics Token documentation](https://upstox.com/developer/api-documentation/analytics-token/); request pacing is below the documented [standard rate limits](https://upstox.com/developer/api-documentation/rate-limiting/). Successful access does not establish redistribution rights. Originals remain local/private; operator must follow applicable provider retention and usage terms.

Implementation: `research/prospective_b45/{provider,data,ledger}.py`. Current evidence is a real-source engineering improvement, **not** certified execution prices or historical publication vintages.
