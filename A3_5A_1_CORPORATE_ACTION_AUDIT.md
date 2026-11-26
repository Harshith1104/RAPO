# A3.5A.1 — action-aware return definitions

For previous raw close P0, current raw close P1 and verified shares-per-old-share multiplier m:

- Split/bonus-adjusted analytical PRICE return = m×P1/P0−1. Cash dividends are excluded: ex-dividend price drops remain price-return losses. This is not dividend-adjusted total return.
- Gross dividend-ENTITLEMENT total return = (m×P1+d)/P0−1, where d is the supported entitlement in INR per PRE-INTERVAL share. Mixed simultaneous actions require documented normalization to this common basis; no guessed scaling. No tax, reinvestment or cash-settlement assumption.

Payment-date proof is not mathematically required to define an ex-entitlement accrual return; it IS required to claim spendable cash, actual paid-cash accounting or reinvestment on a payment date. The older share-account's payment safeguards serve cash simulation and should not be conflated with analytical entitlement returns. Neither old rule is edited. Endpoint close evidence and dividend entitlement terms still must be sufficient. For a PRICE return, lacking dividend-payment history is not itself a reason to reject an otherwise fully evidenced price/share-unit pair.

Known TCS June lead: issuer [dividend table](https://www.tcs.com/investor-relations/stock-information) lists final 24 INR, record 15-Jun-2023 and payment 3-Jul-2023. This does not independently supply the missing 14-Jun close, prove cash ex-date from record date alone, or certify complete action absence for the five-stock interval. TCS January lead: 8+67=75 declaration and separate record/payment dates are preserved in prior evidence; isolated 16-Jan cannot produce a one-session certified return.

HDFCBANK/RELIANCE backward vendor scaling remains established by the sampled OHLC comparisons. Their later verified bonus facts do not require applying those later ratios to an authentic June-2023 raw-to-raw return with unchanged units; only events effective INSIDE the pair matter. This bridge avoids reverse-adjusting raw exchange prices based on vendor ratios. RELIANCE July-2023 demerger is outside the June pilot, but completeness/identity records are still required. No symbol/ISIN mapping, suspension, rights or absence of actions is invented.

Required review contract: `return-action-review-v1` JSON, symbol, interval_start/end, covered_event_types, events with effective_session and documented terms; coverage_assertion=`complete_official_event_review_for_interval`, reviewed_by, reviewed_on; sources listing actual official action history/issuer notices/identity masters with source_url, original local path, SHA256 and role. A fake verified boolean or vendor adjustment table cannot replace independent source documents. Completeness is a substantive reviewer responsibility and must cover no-action intervals too.

No genuine review packets were supplied for these five stocks across 8–30 June. Accordingly all real event/return certification stays blocked. Pure arithmetic and positive/negative synthetic evidence cases are unit tests only, not official market evidence.
