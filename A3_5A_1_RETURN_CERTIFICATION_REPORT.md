# A3.5A.1 — bounded analytical-return certification bridge v1

Audit date: 22 October 2026 (Asia/Calcutta). No independently verified analytical returns are produced in this run. Existing two official-reference archives pass their unchanged SHA256/CRC checks; they are isolated 16-Jan and 15-Jun-2023 observations, not adjacent endpoints. Only 15-Jun falls in the selected pilot. No PREVCLOSE column, interpolated price, vendor raw_* alias or implied corporate-action factor substitutes for missing official source bytes.

## Existing gate review

A3.5A's historical gate delegates to unchanged Stage 2.5 CertifiedStore. That implementation unconditionally rejects analytical_return and total_return, and A3.5A audit hardcodes the expected zero/empty state. This was a sound fail-closed decision with available evidence, but it is NOT a general validator capable of recognizing a future supported return. A permanent blanket ban would not be scientifically justified once appropriate evidence exists. No old code or archived decision is changed here; the new, versioned bridge defines future per-pair evidence without silently reopening old experiments.

A second distinction: prior panels called exact reference OHLC 'verified' within user-attributed, hash-bound source scope; this is not independent download authentication, action completeness, return verification or execution eligibility. PARTIALLY_VERIFIED origins cannot be upgraded simply by naming a column or toggling a status. Independence from vendor adjustments is different from cryptographic proof of exchange origin. The bridge records both source/provenance scope and derived-return capability, rather than conflating them.

## Evidence required for VERIFIED_ANALYTICAL_RETURN

- Original source-bound official daily CM closes at TWO adjacent admitted NSE trading sessions, exact symbol/EQ/ISIN and valid finite positive session-share units. Both ZIP/CSV byte hashes and prior provenance evidence must validate under existing offline import rules.
- Independent action/identity review covering the interval (previous close, current close], including completeness/absence evidence for split, bonus, rights, demerger, merger, capital reduction and identity changes. A missing vendor event or stable ISIN is NOT proof no action occurred.
- Supported share multiplier and identity continuity; rights/demergers/mergers and other unresolved complex events fail closed until a separate reviewed methodology exists. No full-history constant factor assumed.
- For dividend-inclusive entitlement returns: supported ex/effective session, amount/currency/per-old-share basis and entitlement document, including all mixed regular/special legs. A record date alone cannot establish ex-date.
- Precise return definition, both endpoint source hashes, action-review/document hashes and source references, units, trading/end sessions, conservative availability convention, audit status and scope. Independent numerical return reference comparisons should be retained if available; none are asserted from a vendor series or from these isolated files.

New bridge functions reuse Stage 2.5D read_source/provenance and original legacy parsing, require hash-bound reviewed source documents and recompute from raw endpoint closes. `return_math` alone is explicitly uncertifying. `certify_files` has no verified flag; it reparses endpoints, checks adjacent sessions, validates the complete action review and derives a single explicitly named capability. Human review requires dated named reviewer, source-document paths/hashes/official or issuer URLs and content interpretation. These controls detect missing/changed evidence, not malicious replacement of every local receipt or false human statements; no cryptographic authenticity claimed.

## Separate products

1. exchange_unadjusted_reference_prices.parquet: ten preserved original price rows across two dates, source scope explicit; not execution permissions.
2. split_bonus_adjusted_price_returns_EMPTY.parquet: zero independently supported price-return observations.
3. dividend_entitlement_total_returns_EMPTY.parquet: zero independently supported total-return observations.
4. vendor_reference_pointer.json: hash/reference to old vendor base/raw/adjusted diagnostics, never mixed into independently certified returns.

Manifest enumerates 75 potential five-stock pair-observations over 16 pilot sessions, all UNVERIFIED, with missing endpoint dates, action-review deficits, available source hashes and publication conventions. No hypothetical return value is stored as market data. Existing A3.5A synthetic forecasting regression tests execute; no historical forecasts or allocations.

Reproduce: `.venv/bin/python run_nse_return_bridge.py` reads completed status after this version is frozen. Future evidence needs a new output/protocol review, not editing prior manifests. Numerical tests: `.venv/bin/python -m pytest research/nse_return_bridge/tests -q`.
