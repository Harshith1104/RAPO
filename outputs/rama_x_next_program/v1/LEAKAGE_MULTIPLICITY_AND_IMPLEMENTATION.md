# Leakage, selection budget and bounded implementation plan

Implemented `research/rama_x_next_program/v1/eligibility.py`: dual effective/availability membership versions; supported conservative-bound alternative; explicit timezone and source/version/hash gates; complete dated candidate-pool scope requirement; no current-survivor inference; exact 60 canonical liquidity sessions; stable-ID deterministic selection; identity/unit/action and listing-age rejection; no duplicate or filled bars. It is a diagnostic consumer of verified evidence, not an authenticator of caller-supplied source claims. It never computes a factor, fits an estimator or writes a genuine event.

22 final tests pass, covering future downloads, equal/unknown cutoff, naive clocks, valid versus unsupported historical bounds, future-effective and later-revised delistings, symbol recycling, ambiguous versions, future turnover, incomplete candidate pools, missing/duplicate sessions, units/actions/identity/listing age. The first 20-case run preceded an independently identified missing complete-pool gate; its XML is retained and the final 22-case receipt supersedes it. No market metric was inspected to make that engineering correction.

Next implementation, after the data pilot: retain raw versioned masters/bars/filings; validate source provenance; construct as-of memberships plus explicit shareholder-wealth/action/exit records; generate paired eligibility before outcomes; independently test all feature/endpoints/purge/preprocessing; seal final data/code/config; then, in a separately authorized mission, fit exactly the declared two arms and evaluate once. No HMM, allocation search, model zoo, repeated V1 tuning or automatic activation is included.

The new primary hypothesis is explicitly selected after a negative volume study. Keep that history in the trial registry. One primary contrast, fixed231/21 window,100 names,alpha 100,20-session target,annual folds and thresholds; no choices made from challenger performance. Secondary risk and cost diagnostics cannot rescue a failed primary. If a data incompatibility requires a change, issue a versioned amended proposal before computing any new performance and disclose the change. Do not label 2021-2023 or 2024-2025 pristine.

Reproduce diagnostics from the required project root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_x_next_program/v1/test_eligibility.py --basetemp=/tmp/rama_x_next_program_REVIEW --junitxml=/tmp/rama_x_next_program_REVIEW.xml
.venv/bin/python -B research/rama_x_next_program/v1/eligibility.py /path/to/verified_universe_input.json
```

The input JSON supplies `records`, `bars`, `decision_session`, timezone-aware `cutoff`, `information_session`,60 `lookback_sessions` and `universe_scope` with complete-master evidence. The returned selection includes rejections and explicitly states no performance was used. Current unqualified retrospective rows must not be relabeled as verified input just to make the diagnostic pass.
