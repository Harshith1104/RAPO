# B4.9 universe and eligibility

Original population: **40**, preserved exact current instrument keys/ISINs in [original40_universe.json](original40_universe.json).

ICICIBANK, INFY, ADANIPORTS, APOLLOHOSP, ASIANPAINT, AXISBANK, BAJAJ-AUTO, BAJAJFINSV, BAJFINANCE, BHARTIARTL, BRITANNIA, CIPLA, COALINDIA, DIVISLAB, DRREDDY, EICHERMOT, GRASIM, HCLTECH, HDFCBANK, HINDALCO, HINDUNILVR, INDUSINDBK, ITC, JSWSTEEL, KOTAKBANK, LT, MARUTI, NESTLEIND, NTPC, ONGC, POWERGRID, RELIANCE, SBIN, SUNPHARMA, TATASTEEL, TCS, TECHM, TITAN, ULTRACEMCO, WIPRO

Initial historical reference: **33** at October23,2026 cutoff. [Snapshot](initial33_reference_snapshot.json). Saved evidence hashes and two independent real-input reconstructions rechecked; no new provider request or future-cutoff qualification is implied.

ICICIBANK, INFY, ADANIPORTS, APOLLOHOSP, ASIANPAINT, AXISBANK, BAJAJ-AUTO, BAJAJFINSV, BHARTIARTL, BRITANNIA, CIPLA, COALINDIA, DIVISLAB, EICHERMOT, GRASIM, HDFCBANK, HINDALCO, HINDUNILVR, INDUSINDBK, ITC, JSWSTEEL, LT, MARUTI, NTPC, ONGC, POWERGRID, RELIANCE, SBIN, SUNPHARMA, TATASTEEL, TITAN, ULTRACEMCO, WIPRO

Remaining reference exclusions:

- BAJFINANCE: OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE; SCOPED_PRICE_BASIS_OR_RETURN_INTEGRITY_UNRESOLVED; CURRENT_OCT23_PROVIDER_BAR_NOT_OBSERVED_TWICE
- DRREDDY: OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE; SCOPED_PRICE_BASIS_OR_RETURN_INTEGRITY_UNRESOLVED; CURRENT_OCT23_PROVIDER_BAR_NOT_OBSERVED_TWICE
- HCLTECH: FROZEN_CURRENT_FEATURES_NONFINITE_AFTER_UNCHANGED_EVENT_MASKS
- KOTAKBANK: OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE; SCOPED_PRICE_BASIS_OR_RETURN_INTEGRITY_UNRESOLVED; CURRENT_OCT23_PROVIDER_BAR_NOT_OBSERVED_TWICE
- NESTLEIND: OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE; SCOPED_PRICE_BASIS_OR_RETURN_INTEGRITY_UNRESOLVED; CURRENT_OCT23_PROVIDER_BAR_NOT_OBSERVED_TWICE
- TCS: FROZEN_CURRENT_FEATURES_NONFINITE_AFTER_UNCHANGED_EVENT_MASKS
- TECHM: FROZEN_CURRENT_FEATURES_NONFINITE_AFTER_UNCHANGED_EVENT_MASKS

Dynamic rule: `ELIGIBLE(t)` is **all** original40 members passing supported identity, action coverage, compatible raw-close basis, original event/quality masks,190-close/126-valid-return history, finite exact features, the same stable completed cutoff and source/time/hash gates. No score/return/outcome filter. No hardcoded permanent33. No replacement candidates. Additional original members—including four excluded from the old historical36 adapter—require the same new bounded identity/unit/action evidence before prospective inclusion, without altering historic decisions.

Build features on the evidence-qualified basket, remove nonfinite members and recompute to a stable coherent basket; if fewer than15 remain, ABSTAIN with reasons and no candidate. Never fill a missing bar or relax an action mask to preserve count. QA passes counts15/31/33/36/40;0/1/14 abstain. Both ordinary and formerly excluded original candidates participate in synthetic tests, not invented real approvals.

Secondary preselected16: INFY, HDFCBANK, ASIANPAINT, BAJAJ-AUTO, BRITANNIA, CIPLA, DIVISLAB, EICHERMOT, GRASIM, HINDALCO, ICICIBANK, INDUSINDBK, JSWSTEEL, LT, MARUTI, TATASTEEL. Use these stocks' **already committed primary scores**, not a refitted/recomputed alternative basket. Report qualifying and valid-outcome counts each month; subgroup IC requires at least15. It cannot override primary results. WIPRO's authenticated buyback is a wider-universe event only, not a fixed16 event.

B48 action/identity/basis review endsOctober23. It cannot be reused as freshOctober30 evidence. The November2 preflight must extend reviewed source coverage and stable bars throughOctober30; exact new regular sessions areOctober26,27,28,29,30. Reuse existing authenticated evidence and extend it, not redownload already verified files gratuitously.
