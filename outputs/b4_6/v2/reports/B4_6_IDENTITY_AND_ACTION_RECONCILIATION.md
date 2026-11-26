# B4.6 — bounded identity and actual action review

All40 current keys resolve in the archived official provider master. Four historical/current ISIN discrepancies remain excluded: BAJFINANCE, DRREDDY, KOTAKBANK and NESTLEIND. The other36 have matching older/current identifiers, but no dated independent continuity documents for the actual2026 feature window were acquired. Their status is provisional, not a newly accepted identity interval. This is not an IPO-lifetime proof requirement.

Required intervals are explicit: the minimal127-close diagnostic window is **2026-04-21..2026-10-22**; the frozen service's190-slot historical diagnostic window is **2026-01-14..2026-10-22**. Current October26 inference requires the preceding cutoff October23, with a190-slot window beginning January16; that cutoff is missing. No stock is qualified by choosing unrelated dates.

## Actual returned events

All67 archived action records were parsed: type, announcement/ex/record dates, amounts, ratios, source hashes and observed retrieval times. Effective date remains null if not independently supplied; announcement date does not establish historical publication access. No prices were adjusted. The [Upstox action schema](https://upstox.com/developer/api-documentation/get-corporate-actions/) describes event lists, not completeness or candle-adjustment guarantees.

All40 stocks have at least one reported dividend in the127-close interval:46 records intersect it. Consequently **zero** have126 trailing consecutive action-screened returns under the existing ex-date/following-return screening. Exact trailing counts range2–108. This is an observed-event blocker, not automatic rejection for absence of a universal no-action certificate.

Examples:

| Security | Event within/near required history | Trailing screened returns |
|---|---|---:|
| HDFCBANK | June19 dividend13/share |84|
| RELIANCE | June5 dividend |94|
| TCS | May25, July15, October14 dividends |4|
| ICICIBANK | August3 dividend12/share |54|
| INFY | June10 dividend25/share |91|
| SBIN | May15 dividend; longest current clean tail |108|
| KOTAKBANK | January14 split1:5; July17 dividend |65|

KOTAKBANK's split precedes the minimal April21 window, so it does not globally invalidate later intervals; its unresolved identity chain and July dividend still block. Duplicate-date NESTLEIND events are retained as separate source facts; exclusion dates are set-valued, not double-adjusted. The new interval routine counts returns, including their anchor close, without an extra off-by-one loss.

All40 pass the coarse≤30% observed daily-jump check; that does **not** prove an unadjusted or constant-unit series. Measured2026 vendor/provider close ratios range0.9999059364–1.0000468676, median approximately1. HDFCBANK's2026 agreement does not repair its independently observed2023 half-scale discrepancy. RELIANCE's old rights/demerger entitlements and TCS's older dividend limitations remain archived findings.

## Proportional policy

Structural validation, screened price returns, adjusted returns, total returns and executions are separate claims. Reviewed event coverage and explicit provider adjustment semantics can support price features without market-by-order certification. Empty event lists alone cannot prove absence; a large-jump heuristic alone cannot prove adjustment correctness. Here, documented actions already fail the unchanged frozen action-free/consecutive-history requirements. More documents cannot erase those dividends.

Exact per-stock events, affected intervals, first/all blockers and sources are in `corporate_actions.json`, `qualification_matrix_final.json`, `identity_matrix.json` and `return_intervals.json`. No deterministic split, dividend, bonus, rights or demerger correction was applied without evidence.
