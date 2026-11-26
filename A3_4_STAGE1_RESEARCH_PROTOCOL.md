# A3.4 Stage 1 research protocol

Mode: historical exploratory predictive analysis of a retrospective fixed panel.
No pristine holdout is available. No 2024–2025 observations enter research,
parameter selection, features, or forward labels.

## Freeze and chronology

The initial protocol was frozen before signal evaluation at
`outputs/nse_a3_4_stage1/v1/protocol_frozen.json`. Protocol SHA-256:
`574d26430cb9d726afb1d5bd2737db180e3d30bdc3e4a9b873020ca1d09d80a5`.

2017–2020 supplies initial history. Evaluation proceeds sequentially through
2021, 2022, and 2023. Liquidity partition thresholds use only history ending
before each evaluation year. Rolling beta and volatility estimates may update
using newly observed past sessions according to the fixed rules. No parameters
are selected using fold results.

Labels are compounded adjusted returns from t+1 through t+h for h in {1,5}.
The signal uses information through close t. Any label ending after its fold
year is purged, including the final incomplete tail. No training objective uses
future-return labels; the beta fit uses past observed stock/market returns.

## Fixed candidates

Six primary definitions: residual reversal at 3 and 5 sessions; high-activity
3-session residual reversal; volatility-adjusted 126-session and 12-minus-1-month
momentum; and an equal-weight defensive composite. Five initial controls cover
ordinary reversal at 3/5, ordinary momentum at both horizons, and low volatility.

Beta/intercept use a trailing 126-session window, at least 100 paired
observations, and a one-session fitting lag. Residual volatility uses 63 sessions,
at least 50 observations, also lagged one session. Momentum volatility uses a
252-session window with at least 200 observations. Low volatility uses 63
sessions with at least 50 observations. Composite factors are fixed at one third
each: residual-3, low volatility, and scaled 126-session momentum.

H2 uses the upper approximately half of cross-sectional trailing activity proxy
ranks (percentile >=0.5). Eight high/low partitions of traded-value proxy, volume
shock, realized volatility, and absolute return are secondary diagnostics.
Sensitivity excludes the signal date and forward windows touching supplied
corporate-action dates. No learned factor weights are tested.

## Trial accounting and reference control

The initial run comprises 180 fold-level analyses: 66 main, 66 corporate-action
sensitivity, and 48 activity partitions. There are 60 pooled IC tests and eight
paired IC comparisons.

The initial ordinary reversal controls sum daily arithmetic returns. A3.3's
original signal compounded returns. To fulfill the exact original-control
comparison, two compounded references were frozen and evaluated separately:
12 additional fold analyses, four pooled tests, and four paired comparisons.
They use no new fitted parameters and do not overwrite or replace the initial
results. Final registry totals are **192 fold analyses, 64 pooled tests, and
12 paired comparisons**. The supplement's definition and reason are preserved.

Twenty-two descriptive missing-coverage queries are separately recorded by the
read-only reporting layer. They do not alter the frozen predictive screen and
carry no new significance claims.

## Inference and decision

Daily IC is cross-sectional Spearman correlation with at least 15 valid names.
IC information ratio is mean daily IC divided by daily IC standard deviation;
it is not annualized. Use HAC with 10 session lags and year-stratified 10-session
moving blocks, 999 draws, seed 20261021. Blocks do not cross missing IC gaps or
fold years. Global BH adjustments are reported for the original 60 and expanded
64 pooled tests; paired tests have separate eight/12-test families.

The fixed predictive screen requires three positive fold IC means, pooled
bootstrap lower bound above zero, adjusted q<0.05, and IC-session coverage >50%.
This is a research screen, not proof of tradable alpha. Correlated/duplicated
tests, only three evaluation years, fixed-panel selection, and revisable vendor
history limit inference. Adding the required references does not authorize
choosing parameters or upgrading new primary hypotheses after seeing outcomes.
