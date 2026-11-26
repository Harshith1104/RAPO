# A3.4.1 valuation and holdings accounting

The new `ShareAccount` maintains INR cash, shares in session units, verified
dividend receivables, action records, execution records, and valuation states.
It is an accounting primitive, not a new trading strategy or alpha optimizer.
Cash earns zero; no financing or invented risk-free yield is introduced.

## Valuation states

| State | Treatment |
|---|---|
| Fresh validated | Positive finite admitted current-session mark |
| Stale last known | Optional bounded carry, explicitly flagged; no unsupported execution |
| Corporate-action adjusted | Verified share/entitlement transformation; carry is a valuation mark, not an executable quote |
| Unavailable | No trusted mark within the permitted stale bound; NAV is invalid |
| Invalid | Future/nonfinite/nonpositive/unvalidated mark or unresolved action; NAV is invalid |

Default stale allowance is zero. A same-day open execution quote does not
silently replace a missing closing mark. Invalid valuation raises by default;
an explicitly requested diagnostic mode returns `nav=None`, `valid=False`,
and the affected states. Holdings are not liquidated. A later valid session may
recover a fresh NAV without rewriting earlier invalid observations.

## Actions and funding

Splits transform held shares and compatible carry-price units exactly once.
Actions must precede the session's trades/valuation and require verified terms.
Dividend entitlement uses explicitly specified pre-action shares. Until the
verified payment session it is a receivable included in NAV, not buying power;
cash becomes spendable only when due. Missing payment terms are rejected. No
source-vendor dividends or splits are applied again to adjusted prices.

Executions require fresh supported quotes, matching price provenance, a decision
session strictly before execution, fee-inclusive funding, and enough shares for
a sale. They cannot short or finance purchases. Configured participation caps
partially fill quantity against a supplied admissible prior-information volume.
Notional, fee, executed quantity, and post-trade cash are recorded. The primitive
does not invent spreads, daily volume availability, a historical allocation, or
corporate-action entitlements.

Synthetic tests reconcile cash plus shares plus receivables to NAV; cover
single/multiple missing sessions, stale limits, recovery, same-day missing
closes, sales after missing quotes, future marks, splits, dividends, unknown
actions, suspended/delisted-like absence, fees, participation, turnover
arithmetic, no shorts, and atomic funding rejection. These tests are mechanical
evidence, not historical NSE executions.
