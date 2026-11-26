# B4.6 — frozen feature audit and explicit real-input abstention

**No real Ridge inference ran.** Current eligible cross-section0<15; current cutoff is absent and input semantics do not pass. `inference_preview.json` records ABSTAIN and null predictions. Numeric feature diagnostics are not forecasts.

The saved Ridge artifact, coefficients, indicator positions, imputation, scales, regularization and all frozen processing hashes remain unchanged. API reads now verify those hashes as well as source/projection hashes. No new model fit, historical strategy evaluation or profitability calculation occurred.

## Precise training-source finding

The original B4.3 producer actually uses `FreeSourceStore`: screened exchange-derived tejhq close returns,2017–2023, with the saved model training cutoff2020-11-13. It is not trained on the newer aswinv90 adjusted-reference panel. Earlier shorthand calling it simply vendor-trained is imprecise. `training_source_audit.json` records actual code, dataset and hashes without rewriting old reports. Exact training-source/new2026 provider overlap is0 sessions.

The newer auxiliary vendor panel **does** overlap2026:7,751 stock/date comparisons and7,659 matched consecutive return pairs. Maximum OHLC absolute difference0.04001465; largest return difference0.0001405489, KOTAKBANK. Price ratios are close to1 in this window, including HDFCBANK/RELIANCE/TCS. Volume differences and session offsets are recorded, not assumed away. This corroborates sampled numeric values, not independent corporate-action, identity or publication evidence. Constant positive scaling cancels in simple returns; changing scale does not.

## Exact schema

| Feature | Unchanged mathematical input |
|---|---|
| ret1 / ret5 / momentum20 |1 /5 /20 prior screened returns; full5/20 compounding |
| logsum60 | log1p sum60 slots,min50 |
| vol20 / vol60 | sample return SD20,min15 /60,min50 |
| downside20 | negative-return RMS20,min15 |
| beta60 | stock/basket covariance60,min50 divided by basket variance |
| relative20 | stock20 return minus basket20 return |
| momentum_rank / volatility_rank | same-information-date cross-sectional percentile ranks |
| market20 / market_vol20 | equal-weight basket20 return /20-slot basket SD;≥15 stock returns |
| breadth / dispersion | positive-return proportion /cross-sectional return SD |

All use the unchanged production one-session shift and saved preprocessing. No trade-volume normalization or external index input is required: “vol” means return volatility, and the market input is the qualified cross-sectional basket. Units are decimal price returns or dimensionless ranks/beta, never annualized monetary forecasts.

The formula implementation is EXACTLY COMPATIBLE; required **input semantics remain NOT YET VERIFIED**. No feature is claimed compatible via an invented transformation. All15 unmasked numeric features are finite for36 non-excluded candidates. Applying the original observed-action masks leaves34 with finite current feature values; beta/market/relative/ranking values also change across the cross-section. `feature_screening_comparison.json` measures changes per feature without evaluating Ridge or selecting a model. Finite34 does not satisfy126 consecutive action-clean intervals or the frozen wrapper's stricter whole-window action rule.

The core's≥126 observations within189 slots is not identical to the frozen wrapper's whole-window action exclusion or the user's consecutive126 requirement. Neither was silently relaxed. A later review of those conservative policy differences would require an explicit prospective protocol decision, not tuning or retroactive promotion in this phase.
