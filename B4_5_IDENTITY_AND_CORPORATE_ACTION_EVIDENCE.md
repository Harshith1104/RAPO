# B4.5 — identity and corporate-action evidence

**Two current identities observed; zero complete historical-feature identity/action chains qualified.** No numerical adjustment was applied and no old certification was upgraded.

The freshly retrieved [official master](https://upstox.com/developer/api-documentation/instruments/) resolved40 candidate symbols. [Current resolution](outputs/b4_5/v1/snapshots/final-v1/current_master_resolution.json) is separate from all historical mappings. Only the two pilot identities were registered in the inference evidence store:

| Pilot | Current ISIN | Observed scope | Missing feature evidence |
|---|---|---|---|
| ICICIBANK | INE090A01021 | Current master, 2026-10-23 | Effective identity continuity and consistent price/action basis across required lookback |
| INFY | INE009A01021 | Current master, 2026-10-23 | Same; seven new daily closes are not126 historical returns |

The master observation date is not an independently established historical effective date. `compatible_history=false`; no same-symbol historical splice is permitted. The other32 frozen-universe stocks were not prepared in this bounded pilot. Four additional original-universe stocks remain excluded:

| Stock | Observed historical ISIN | Current master ISIN |
|---|---|---|
| BAJFINANCE | INE296A01024 | INE296A01032 |
| DRREDDY | INE089A01023 | INE089A01031 |
| KOTAKBANK | INE237A01028 | INE237A01036 |
| NESTLEIND | INE239A01016 | INE239A01024 |

All four require dated exchange/company evidence for the intervening security changes and price units. Neither the fresh current master nor identical ticker spelling supplies that chain. Original B4.3 mappings and exclusions remain unchanged.

## Returned actions, not proof of complete coverage

The authorized [corporate-action endpoint](https://upstox.com/developer/api-documentation/get-corporate-actions/) returned:

| Stock | Returned action | Announcement date in response | Ex/record date | Amount/share |
|---|---|---|---|---:|
| ICICIBANK | Final dividend | 2026-04-20 | 2026-08-03 | INR12 |
| INFY | Final dividend | 2026-04-24 | 2026-06-10 | INR25 |
| INFY | Interim dividend | 2025-10-16 | 2025-10-27 | INR23 |

Action retrievals occurred at 2026-10-23T16:13:26.855190Z and16:13:30.570583Z respectively. Original response hashes, attribution, event fields and observed availability are in the [structured register](outputs/b4_5/v1/snapshots/final-v1/corporate_action_register.json). Original publication/effective timestamps not explicitly supported remain null. A returned announcement date is not proof of our historical access to that announcement.

The endpoint's response does not establish complete action absence, adjustment conventions, or coverage boundaries. `coverage_complete=false`, `establishes_absence=false`, basis UNKNOWN. For October13–22, none of the returned events crosses the window; **that narrower window still lacks affirmative absence/unit evidence**, and six adjacent returns cannot satisfy126 observations. For a longer window crossing the listed dividends, the frozen initial policy excludes action-crossing intervals rather than inventing total returns. This phase repairs the evidence register and fail-closed handling, not the underlying missing entitlements.

HDFCBANK's approximate half-scale2023 prices and2019/2025 action interpretation remain unresolved as documented in B4.3/B4.4. RELIANCE's2017 bonus,2020 rights and2023 demerger chains remain unresolved. TCS's dividend interruption and missing historical special sessions are not silently repaired. No broad historical acquisition was repeated.

## Exact next evidence

First support one pilot's full feature interval with dated identity documents, explicit source price-unit/adjustment semantics and scope-specific reviewed action coverage. Preserve original documents, hashes, dates and observed availability. An empty API response is insufficient. Register reviewed evidence only when its claims are actually supported; syntactic acceptance by the CLI is **not** independent documentary certification.

Then obtain stable completed closes for at least127 consecutive supported sessions, a qualified calendar containing at least128 prior session slots and20 future evaluation sessions, and resolve the missing current cutoff close. Expand the same process to at least15 eligible stocks without selecting by performance. [Forty-stock capability decisions](outputs/b4_5/v1/snapshots/final-v1/eligibility_decisions.json) separate historical training, current features, future labels, historical execution and prospective observation. Missing execution microstructure does not independently block an otherwise qualified daily ranking input.
