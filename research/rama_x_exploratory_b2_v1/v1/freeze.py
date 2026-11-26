"""Freeze the retrospective question before feature eligibility or performance."""
from study import *


def main():
    strict=read(ROOT/'outputs/rama_x_ax2/v1/experiment_specification.json')
    d=pd.read_csv(SOURCE)
    files=[SOURCE,ACTION,ROOT/'outputs/rama_x_ax2/v1/experiment_specification.json',
        ROOT/'outputs/rama_x_ax2/v1/freeze_receipt.json',ROOT/'research/rama_x_ax2/core.py',
        ROOT/'research/rama_rank/core.py',ROOT/'research/rama_x_ax1/research.py',
        ROOT/'outputs/rama_x_ax2_official_recovery/v2/archive_manifest.json',
        ROOT/'outputs/rama_x_ax2_official_recovery/v2/split_identity_evidence.csv',
        ROOT/'outputs/rama_x_ax2_official_recovery/v2/provider_reconciliation_18.csv',
        ROOT/'research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv']
    files+=list((ROOT/'research_data/rama_x_ax2_official_recovery/v1/raw').glob('*.zip'))
    files+=list((ROOT/'research_data/free_sources/v1/raw/tejhq/nse').glob('year=*/*.parquet'))
    files+=list((ROOT/'research_data/free_sources/v1/raw/tejhq/actions').glob('nse_*.parquet'))
    c=dict(schema='RAMA_X_EXPLORATORY_B2_V1_RETROSPECTIVE_V1',study_name='RAMA-X Exploratory B2 vs V1 Retrospective Study',
        created_at_utc=now(),client_date='2026-10-30',pilot=strict['pilot'],research_period=['2017-01-02','2023-12-29'],
        permitted_sessions=sorted(d.session.unique()),expected_sessions=1733,expected_rows=27728,
        special_sessions=list(import_recovery().GAPS),universe='FIXED16_SURVIVOR_SELECTED_EXPLORATORY_ONLY',
        primary_lag_sessions=2,decision_cutoff='09:00 Asia/Kolkata each permitted decision session; precedes normal/special trading',
        availability_policy='ASSUMED_RETROSPECTIVE_LAG_NOT_DOCUMENTED_HISTORICAL_BOUND; current archive vintage may contain later corrections',
        primary_return_basis='RAW_CLOSE_PRICE_RETURN_NO_DIVIDEND_REINVESTMENT; dividend/AGM rows retained',
        primary_exclusions='Known non-dividend/non-AGM event and next return; reported ISIN change and next return; abs daily return>0.30 and next return; prior-close mismatch>.011 and next return; no adjustments or inferred bars',
        corporate_action_policy='Positive retrospective events censor effective/later intervals only; no action features, future adjustments or complete-absence claims. Britannia debenture bonuses are distributions, not equity share multipliers.',
        volume_policy='Actual raw positive integer quantity only; exact 21 compatible slots; known structural/identity/quality boundary resets span; no filling, inverse adjustments or unit factors applied',
        features_B2=strict['features_B2'],feature_V1='volume_surprise20: log V_s - median(log V_s-20,...,log V_s-1)',
        feature_lag='Reuse frozen inputs()/volume_surprise(), then shift lag-1 additional sessions. Primary latest observation d-2; lags1 and5 sensitivity only.',
        horizon=20,minimum_history=126,warmup_closes=190,minimum_cross_section=15,
        minimum_training_dates=126,minimum_evaluation_dates=126,minimum_fold_evaluation_dates=42,
        max_absolute_daily_return=.30,previous_close_tolerance=.011,
        evaluation_years=[2021,2022,2023],training='For year y train decision and label endpoints before Jan1 y-2; validate y-2 and calibration y-1 reserved and UNUSED; no selection; freeze annual models for y',
        labels='Twenty consecutive raw close-to-close returns r_d,...,r_d+19; past eligibility fixed before future labels; >=15 labels/date; percentile ranks; no missing outcome filling',
        model='NEW independent sklearn pipeline SimpleImputer(median,indicator)+StandardScaler+Ridge(intercept)',ridge_alpha=100,
        preprocessing='Fit each component on fold training rows only; identical rows for B2/V1; volume never imputed',
        retraining='Annual per frozen y rule; six primary model fits maximum',hyperparameter_search_budget=0,
        primary_metric='Mean datewise matched Spearman IC(V1)-IC(B2); identical finite outcome basket >=15',
        bootstrap_repetitions=2000,bootstrap_block_sessions=63,seed=49,
        uncertainty='Reuse frozen moving-block percentile CI and centered-bootstrap two-sided p; preserve NaN calendar slots; daily stock rows are not independent',
        inference='EXPLORATORY_POSITIVE only if primary mean>0, CI95 lower>0,p<.05,>=26 pre-scheduled20-stride dates and >=2 positive folds; primary mean<=0 gives NULL_OR_NEGATIVE; otherwise INCONCLUSIVE. No sensitivities can promote a failed primary.',
        sensitivities=[dict(name='lag1',lag_sessions=1,action_mode='structural'),dict(name='lag5',lag_sessions=5,action_mode='structural'),dict(name='all_actions_lag2',lag_sessions=2,action_mode='all_actions')],
        sensitivity_rule='Each must pass SAME coverage gate or be reported BLOCKED; no threshold relaxation, sample redesign or result-driven retries',
        secondary='Monthly paired means; per-fold IC; fixed20-stride delta; past60-session market-sign regimes (>=42 dates); top4-minus-bottom4 spread and turnover proxy on20-stride dates',
        cost_one_way_bps=[0,5,10,25,50],
        portfolio_policy='Stylized price-mark spread only; gross exposure2; weights chosen using past scores, never reselect on missing future labels; no fills, borrow, tax or execution certification; skip uncomputable paired spread and report censorship; no annualized Sharpe',
        source_choice='Official-source restored annual history only. Materially adjusted/conflicted vendor rows excluded. No fit on a second incompatible source.',
        exposure='Existing b4_3/v2 predictions and labels cover 2021-2023. Prior price-model/universe/design selection exposure; 2024-2025 excluded. Neither pristine nor prospective OOS.',
        original_AX2_gates_changed=False,strict_AX2_execution=False,operational_authorization=False,
        exploratory_minimum_gates=['Current NSE provenance for recovered eight archives','Exact16x1733 complete EQ content and unique keys','Positive finite OHLC/integer shares, checksum-valid ISIN','Turnover/quantity within OHLC bounds','All source hashes match','Explicit unit/identity boundaries censored without factors','All21 volume slots compatible','No future inputs/train-only transformations','At least126 distinct train dates per fold','At least42 evaluation dates per fold and126 overall'],
        original_vintage_required_for_exploratory=False,complete_historical_action_absence_claimed=False,
        input_sha256={str(p.relative_to(ROOT)):digest(p) for p in files})
    save(OUT/'protocol_config.json',c)
    text='''# RAMA-X Exploratory B2 vs V1 Retrospective Study — v1

The primary question is whether exactly one volume-surprise feature improves cross-sectional twenty-session **price-return** ranking beyond a matched price-only Ridge. This is a separate retrospective study. Strict AX2 stays blocked. No RAMA-Rank operational state is authorized.

The exact 16 identities, 1,733 permitted sessions (2017-01-02 through 2023-12-29), source hashes, exclusions and thresholds are in `protocol_config.json`. All eight legitimate special sessions remain. No later data, artificial bars, vendor substitutions, split adjustments or share-factor concatenation are allowed. Source content and original historical vintage are separate facts.

Primary latest information is session d-2, with a hypothetical 09:00 IST cutoff on decision d. This deliberately leaves an intervening session. It is an **assumed availability scenario**, not verified historical point-in-time reconstruction. Sensitivities use d-1 and d-5. Later corrections to an unversioned source remain a limitation regardless of lag. No new original-publication timestamp is fabricated.

Keep raw closes and share quantities. Ordinary cash dividends and AGM dates remain in the primary **price-return** series; dividends are not share-unit conversions and no cash reinvestment is claimed. This explicitly differs from strict AX2's unresolved complete correction scope. Exclude known non-dividend/non-AGM events, reported ISIN transitions, unexplained prior-close mismatches and absolute daily returns exceeding 30%, each on its effective interval and following interval. No future-effective event masks earlier features. These are disclosed retrospective quality exclusions, not claims about when historical announcements were known. The all-actions sensitivity additionally censors dividend/AGM dates. Britannia bonus debentures never create equity share factors. Unknown vintage and action completeness remain disclosed instead of being declared passed.

Reuse the exact existing 15 price features, 190-close warmup, 126 minimum valid return history, one strict 21-slot volume-surprise normalization and twenty consecutive outcome returns. Both arms use identical past-qualified names, training labels and dates; future outcome absence never selects predictor eligibility. Minimum 15 matched outcomes per scored date. B2 and V1 use separate new sklearn median+missing-indicator, standardization and Ridge(alpha=100,unpenalized intercept) pipelines, each fitted on training rows only. No hyperparameter search, interactions, sectors or neural models.

For evaluation year y in 2021,2022,2023, train only on decisions and completed labels before January 1 of y-2. Years y-2 and y-1 remain reserved/unused for validation and calibration; parameters are fixed. Annual models are frozen through evaluation year y. Enforce >=126 distinct training dates in each fold, >=42 computable evaluation dates in each fold and >=126 in total before fitting. Entirely missing training features, mismatched samples, changed inputs, duplicate keys or unsupported unit coercions block fitting. Sensitivities failing these same gates stay blocked; no redesign after metrics.

Primary inference is the mean paired datewise Spearman rank-IC difference V1 minus B2. Moving-block uncertainty uses 2,000 resamples, 63 scheduled sessions, seed49, and retains calendar NaN gaps. Report two-sided p, 95% interval, per-year results, monthly means, and the fixed 20-session stride from the first scheduled 2021 session. Daily stock observations are not independent trials. Block-equivalent count is only a rough dependence diagnostic.

Only a positive primary mean with CI lower>0, two-sided p<.05, >=26 fixed-stride nonoverlap dates and >=2 positive folds merits EXPLORATORY_POSITIVE. A nonpositive mean gives EXPLORATORY_NULL_OR_NEGATIVE; other executed outcomes are EXPLORATORY_INCONCLUSIVE. A failed minimum gate gives EXPLORATORY_BLOCKED. Sensitivities cannot rescue a failed primary.

Permitted sensitivities are exactly lag1, lag5 and all-actions/lag2, with the same models/gates and no tuning. Report past60-session market-sign regime diagnostics only with >=42 scored dates. Secondary top4-minus-bottom4 spreads use the fixed 20-session stride and past scores. Never replace selected names because outcomes are missing. Report such censoring. Turnover is absolute weight change; costs0/5/10/25/50bps per one-way notional. These are stylized mark-return/cost proxies, excluding taxes, dividends, borrow constraints and fills; they do not establish economically executable alpha.

Existing 2021-2023 b4_3/v2 predictions/labels and prior project choices expose this period. Fixed16 is survivor-selected; current identities do not reconstruct historical investibility. 2024-2025 are excluded and not relabeled pristine. No result is prospective, an untouched holdout, or deployment authorization.

This protocol/config is sealed before eligibility construction, model fitting or B2/V1 evaluation metrics. Implementation code is additionally sealed after engineering tests and before the first historical fit. All outputs remain in this additive v1 namespace. Original sources, strict AX2 freezes and RAMA-Rank remain untouched.
'''
    with (OUT/'EXPLORATORY_PROTOCOL.md').open('x') as f:f.write(text)
    save(OUT/'protocol_freeze_receipt.json',dict(frozen_at_utc=now(),protocol_sha256=digest(OUT/'EXPLORATORY_PROTOCOL.md'),config_sha256=digest(OUT/'protocol_config.json'),protocol_identity=canonical(c),
        historical_model_fits_so_far=0,evaluation_metrics_calculated_so_far=False,prior_exposure_disclosed=True,strict_AX2_replaced=False))
    print(json.dumps(dict(protocol_identity=canonical(c),input_files=len(c['input_sha256']),frozen_before_historical_fitting=True),indent=2))


if __name__=='__main__':main()
