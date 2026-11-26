# Current covariance admission: BLOCKED

The exact wrapper in `research/rama_rank/risk.py` takes the trailing **756 session slots strictly before the decision**, retains stocks with **at least600 valid returns**, requires **at least15 stocks**, and then requires **126 synchronous finite return rows**. The estimator library's126-row minimum does not replace the wrapper's600-return gate.

The plain S2 estimator is the existing daily Ledoit-Wolf covariance, symmetrized and validated. Its numerical floor is `max(trace(C)/n*1e-8,1e-12)`; add `max(0,floor-lambda_min)` to the diagonal. The allocator validates and applies numerical safeguards again. Units are daily decimal return squared, in identical stock ordering to the mean vector. Covariance also determines the regularization reference; this detail matters for S2/S3 comparisons.

Admitted source scope: **16January–30October2026**,195 observed daily closes per stock, drawn from two stable saved observations per name. The same source admission machinery was reused read-only, with current official identity/action/price-unit extension and unchanged event/following-return exclusions. Returns cross no assumed corporate-action or identity boundary, no mask is removed, no missing return is filled and no old2017–2023 panel is concatenated across unqualified2024–2026 gaps. The earlier190-close Ridge window has a different purpose and does not satisfy this risk requirement.

| Stock | Valid admitted returns | Required | Shortfall |
|---|---:|---:|---:|
| ASIANPAINT | 191 | 600 | 409 |
| BAJAJ-AUTO | 189 | 600 | 411 |
| BRITANNIA | 191 | 600 | 409 |
| CIPLA | 191 | 600 | 409 |
| DIVISLAB | 191 | 600 | 409 |
| EICHERMOT | 191 | 600 | 409 |
| GRASIM | 191 | 600 | 409 |
| HDFCBANK | 191 | 600 | 409 |
| HINDALCO | 191 | 600 | 409 |
| ICICIBANK | 191 | 600 | 409 |
| INDUSINDBK | 191 | 600 | 409 |
| INFY | 191 | 600 | 409 |
| JSWSTEEL | 191 | 600 | 409 |
| LT | 191 | 600 | 409 |
| MARUTI | 191 | 600 | 409 |

**0/15 stocks** pass600. There are **168 synchronous rows** across all15, so the126-row alignment condition passes, but the per-stock condition fails independently. Fourteen names need at least409 additional valid admitted returns; BAJAJ-AUTO needs411. Missing/action exclusions may require more than that number of additional raw sessions. This is the smallest exact numerical S2 history blocker.

No current covariance estimator, optimizer, eigenvalue or condition-number calculation was invoked. Current matrix, PSD result, condition number and risk remain **NOT_ESTIMABLE**, not zero or a reused archived matrix. Synthetic tests check matrix dimension/order, finiteness, PSD and conditioning safeguards; they do not qualify a current matrix.

`QUALIFIED_RETURN_AVAILABILITY.csv` records the scoped returns and masks; its canonical frame hash is `162b208a7bb659f2fdefeb6a5430ae179736d7ee1a3c7e645548a0779292c92f`. `COVARIANCE_COUNTS.csv` records counts only. Source-level bytes, official content and actual observation/availability receipts are bound through `input_manifest.json` and the verified predecessor completion seal `9bbe77fc0a5f9c59ac4c78e1573b8e3429e4b632ecc8a202b265b051c209ccc7`. All observations precede the intended2November decision; their original historical publication/correction times are not invented. Current prospective source admission is distinct from strict historical publication availability.
