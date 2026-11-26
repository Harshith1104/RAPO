# A3.4 regime forecasting status

**Stage 2 NOT STARTED.** No new risk forecasters were fitted. The audit examines
the saved A3.3 two- and three-state forecasts only.

Exports include normalized posterior entropy, maximum probability, state runs,
implied transition durations, current/future volatility associations, and
future market/stock-return diagnostics. Saved forecasts are inverted through
their archived transition matrices to recover filtered probabilities solely
for diagnostics. No full-sample smoothing supplies a trading decision.

The archived HMM risk rank is not an observable downside-event probability.
Brier scores, calibration curves, predictive log scores, false-alarm rates, and
EWMA superiority tests therefore remain unmeasured. Evaluating those requires
properly specified and trained observable risk targets in Stage 2.

The initial later model budget remains M0 EWMA, M1 two-state Gaussian,
M2 three-state Gaussian, and M3 regularized Gaussian. Heavy-tailed and duration
models are deferred unless diagnostics and simpler predictive comparisons
justify them. Predictive scoring must use completed historical training labels,
purge five-session label overlap at fold boundaries, and account for serial
dependence. No HMM may be promoted on in-sample fit or posterior confidence alone.
