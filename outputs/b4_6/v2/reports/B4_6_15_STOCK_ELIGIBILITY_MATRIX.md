# B4.6 — measured forty-stock qualification funnel

These are independent checks, not a cascade that suppresses later diagnostics:

| Check | Stocks |
|---|---:|
| Raw/structurally valid history≥127 closes |40|
| Calendar-aligned observed history≥127 closes |40|
| Consecutive raw price-return intervals≥126 |40|
| Current provider identity resolved |40|
| No daily jump exceeding30% detected |40|
| Bounded historical identity independently supported |0|
| Reported dividend in candidate127-close window |40|
| Current action-screened consecutive returns≥126 |0|
| Supported action/unit basis under frozen policy |0|
| Numerically finite unchanged-core feature vector |36|
| Semantically qualified frozen feature vector |0|
| Requested October23 cutoff present |0|
| Fully qualified simultaneous Ridge universe |0|

Each stock has198 observed calendar-aligned closes/197 raw consecutive returns. Those counts are **not** qualified adjusted returns. All7,920 bars meet the two identical post-close snapshot completion check. Latest source-complete session is October22; latest model-qualified cutoff is **none**.

The exact40-row matrix is [qualification_matrix_final.json](../qualification_matrix_final.json); an inspectable CSV is [qualification_matrix_final.csv](../qualification_matrix_final.csv). These include current keys/ISINs, candidate and frozen windows, calendar gaps, unit checks, actual actions, first/all blockers, qualified status and documentary sources. The final matrix supersedes initial v2 projection interval counts, which remain retained for audit.

First blocker: `KNOWN_ISIN_CHAIN_EXCLUDED` for BAJFINANCE/DRREDDY/KOTAKBANK/NESTLEIND; `DOCUMENTED_ACTION_IN_CANDIDATE_WINDOW` for the other36. Independent secondary blockers remain visible: bounded identity support, provider/training adjustment semantics, feature compatibility and missing current cutoff.

Four excluded chains were not reintroduced to make the cross-section larger. No14-stock inference, mixed-cutoff ranking, return-gap bridging, stock selection by performance, or historical pseudo-signal was permitted. Later valid windows can outlive an old excluded event; no event outside a required interval is used as a global permanent rejection.
