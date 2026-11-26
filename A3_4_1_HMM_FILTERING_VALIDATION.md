# A3.4.1 HMM filtering and refit validation

Engine version: `nse-correctness-v2.0.0`.

## Time semantics

`SessionClock` requires named, ordered, unique admitted trading sessions.
Calendar days, weekends, or generic business-day generation do not define the
model clock. Production callers must supply a verified NSE session calendar.
The clock's source and SHA-256 are recorded in refit diagnostics.

At the first historical training observation, `startprob_` is the distribution
for that observation's session; it is not advanced an extra step. Subsequently,
the prior is the previous filtered posterior multiplied by the transition
matrix. Full observations use the full Gaussian likelihood. Partial vectors use
the exact available-coordinate Gaussian marginal, including the corresponding
covariance submatrix. Completely missing vectors use the predicted prior.

Dataset gaps are reindexed to the admitted clock and explicitly flagged as
missing-emission sessions. Holidays absent from the clock do not advance the
chain. A supplied observation on a non-session is rejected. The forecast after
session t is the filtered posterior multiplied once by the transition matrix,
with the next admitted session recorded. If the supplied clock has no successor,
the timestamp is explicitly unavailable (`NaT`).

## Refits

`fit_refit` fits only the supplied historical window, using a training-only
standardizer and fixed model configuration. It rejects incomplete training
windows rather than silently deleting missing rows and compressing transitions
for hmmlearn. This conservative restriction is explicit; missing evaluation
features are supported by the filter.

`refilter_refit` replays the historical window under the new model, obtains its
terminal filtered posterior in the new model's numerical state order, then
filters the succeeding sessions. It never transfers an old-model posterior into
new state definitions and never feeds the terminal training row twice.

State alignment sorts a declared risk-feature training emission mean and records
the permutation and means. It does not claim semantic identity across economic
regimes. Both the terminal numerical posterior and next-session forecast are
logged alongside train boundaries, model/engine version, scaler parameters,
calendar hash, and forecast timestamps. No smoothed probabilities are used.

## Tests and limits

Closed-form Gaussian/Bayes examples and transition-matrix powers validate full,
partial, and consecutive missing observations. Other tests cover holidays,
dataset gaps, long calendar gaps, non-session rejection, finite normalized
probabilities, invalid covariance/transition/posterior parameters, state
permutations, deterministic synthetic refits, training-only scaling, boundary
overlap rejection, and future-prefix invariance.

Synthetic refits are mechanical fixtures; no historical alpha model was fitted.
Probability-update correctness is established, but empirical calibration against
future NSE risk events has not been measured in this phase. Training-terminal
initialization removes an artificial reset; continuity across a true parameter
refit is not forced and is not guaranteed.
