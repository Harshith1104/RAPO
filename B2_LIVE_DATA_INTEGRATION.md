# B2 — market-data integration and remaining access gates

**No genuine Upstox/NSE live connection was established.** Credential, authentic instrument-master and private-use permission configuration were absent. The application ran in **SYNTHETIC STREAM — NOT NSE MARKET DATA** mode. Mocked provider tests are software-contract tests, not evidence of market access.

## Verified documentation and implemented adapter

The read-only adapter follows Upstox's V3 authorization, binary subscription and LTPC Protobuf contract, rather than the discontinued older feed. Its local wire projection includes LTPC price/time/previous-close and segment-status fields; derivative/full-depth fields are deliberately unused. Only 40 allowlisted NSE_EQ keys are permitted. It uses a single upstream task, bounded queues, ping/pong support, reconnect/backoff, stale detection, duplicate/out-of-order filtering, gap counts, auth-expiry status and unsubscribe cleanup. No order-placement SDK or endpoint is invoked. [Feed V3](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/), [authorization](https://upstox.com/developer/api-documentation/get-market-data-feed-authorize-v3/), [official wire schema](https://assets.upstox.com/feed/market-data-feed/v3/MarketDataFeed.proto).

Instrument mapping requires a locally supplied official master, its SHA-256, NSE_EQ/EQ classification, exact instrument-key/ISIN agreement and agreement with the supported research identifier. Duplicate or conflicting identities are rejected. An older research symbol is not assumed to be a verified current listing. [Official instrument files](https://upstox.com/developer/api-documentation/instruments/).

No new provider history was downloaded: the archived 2017–2023 daily files remain the chart source. A future historical import must have separate provenance and permissions; documentation availability is not acquisition evidence. [Historical Candle V3](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/).

## Safe configuration boundary

Configuration names are `UPSTOX_ACCESS_TOKEN`, `UPSTOX_INSTRUMENT_FILE`, `UPSTOX_INSTRUMENT_SHA256`, `UPSTOX_PRIVATE_USE_CONFIRMED` and `UPSTOX_ENABLE_PRIVATE`. Tokens stay in the local launch environment/server memory, never in browser state, source, reports or authorized-URL logs. Both private-use confirmation and explicit enablement are required before startup may attempt a read-only connection. No credentials were requested, printed or synthesized during B2.

The user must independently obtain permitted account access and confirm the applicable private-display rights. A local confirmation flag is not a legal grant. Retention, caching, public display and redistribution rights are **not established** by the API documentation or downloadable instrument URL. No provider-derived data are publicly published by this project. NSE's policy ties permitted handling/dissemination to the applicable agreement and restricts redistribution outside it. [NSE Data Sharing & Usage Policy](https://www.nseindia.com/static/market-data/nse-data-policy).

## Calendar and authorized paper execution

Provider segment statuses are decoded as pre-open, normal open/close and closing-session states. They are not a complete instrument-level holiday/special-session/CAS calendar. NSE's published schedule distinguishes CAS-eligible and other securities; a blanket weekday/09:15–15:30 rule is therefore not sufficient for all instruments. The official holiday page also flags special Muhurat trading. B2 reports unknown/unverified exchange status when current authoritative metadata are absent. [NSE CAS schedule](https://www.nseindia.com/static/products-services/closing-auction-session), [official holidays](https://www.nseindia.com/resources/exchange-communication-holidays).

Consequently **authorized-quote paper settlement is still hard-gated**, even if a future read-only connection succeeds. It requires a reviewed effective-date session calendar, instrument-level auction treatment and quote retention/fill permission before a subsequent implementation can activate that path. Merely supplying a token does not unlock it. Delayed-feed entitlement classification is likewise not certified. Live and delayed are never inferred from synthetic prices.

## Actual tests and limitations

Mock tests exercised Protobuf decoding, paise rounding, symbol/ISIN mapping, current/provider timestamps, market states, duplicate/out-of-order updates, gaps, staleness, reconnect, auth expiry, binary subscriptions/unsubscriptions, missing credentials and secret-free public status. Browser tests selected the unconfigured authorized mode and confirmed no synthetic price or account-balance fallback.

Limits remain explicit: LTPC-only adapter, no verified full-depth/bid-ask execution model, no complete current exchange calendar, no activated authorized ledger settlement, no public redistribution, and no genuine-provider connectivity result. Synthetic demonstrations work outside exchange hours without claiming that closed-market prices are moving.
