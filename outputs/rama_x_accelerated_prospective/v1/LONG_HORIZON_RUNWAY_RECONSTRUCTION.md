# Original 7.2–8.3-year runway reproduced

`runway.py` and `long_runway_calculation.json` reproduce the saved estimate exactly:

`255 + 249 + 19 + 5 = 528` session positions before the initial 250-date matured training cohort. The terms are 253 captured price levels plus d-2 spacing, 249 further decision spacings, the 20-session label's 19-session endpoint offset, and five maturity-grace sessions.

Add 0–21 sessions for monthly alignment, 0–1 year to the next calendar split boundary, one validation year, one calibration year, three evaluation years and the final 24-session label/grace offset:

```text
minimum = 528/250 + 2 + 3 + 24/250     = 7.208 years
maximum = 549/250 + 1 + 2 + 3 + 24/250 = 8.292 years
```

No material double-counting was found. Initial and final maturity terms concern different cohorts. Monthly universe refresh is not monthly forecasting: scoring is daily after runway. Monthly alignment is conservative. Inclusive versus zero-based counting may move one boundary by a session, not remove years. The 250-session year is a planning assumption, not an invented NSE calendar.

The feature requires 231 compatible return intervals from a 252-interval history. Annual fits use only labels and versions known before January 1 of evaluation-year minus two. Purging follows actual label endpoints and availability; validation/calibration are reservations without tuning. Listing-age, complete pool, identity/action and terminal evidence can delay or block the program further.

The original estimate is not a power calculation. Five hundred daily dates with overlapping 20-session labels provide far fewer independent temporal observations. Cross-sectional stocks, shared markets/sectors and missingness cannot be counted as independent stock-days. The original protocol and estimate remain unchanged.
