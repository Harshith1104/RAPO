"""One evidence-gated next-study proposal. No factor/backtest/model execution."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path

import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/rama_x_next_program/v1'
PRIOR=ROOT/'outputs/rama_x_exploratory_b2_v1/v1'


def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(name,x):
    with (OUT/name).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')


def main():
    results=read(PRIOR/'results.json');primary=results['primary'];inventory=read(OUT/'prior_study_and_inventory_receipt.json')
    assert inventory['prior_study_seal_present_matching']==78 and not inventory['prior_study_seal_missing'] and not inventory['prior_study_seal_mismatches']
    cases=list(ET.parse(OUT/'eligibility_tests_final.xml').iter('testcase'))
    assert len(cases)==22 and all(c.find('failure') is None and c.find('error') is None for c in cases)
    stamp=datetime.now(timezone.utc).isoformat()
    sources=[
        dict(id='FRENCH_DAILY_MOMENTUM',url='https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_mom_factor_daily.html',
             observation='The primary academic data library defines daily momentum using prior2-12 returns and skips the latest month. Its US universe and construction are a research rationale, not proof of an Indian-market signal or a directly copied factor.',scope='Primary methodology reference; no return dataset downloaded.'),
        dict(id='NSE_CURRENT_SECURITY_MASTER',url='https://www.nseindia.com/static/market-data/securities-available-for-trading',
             observation='NSE provides equity securities and symbol/company-name change downloads. The current page is not a dated complete historical listing/delisting/suspension universe.',scope='Acquisition route verified; historical complete export/version evidence still unavailable.'),
        dict(id='NSE_CORPORATE_ACTIONS',url='https://www.nseindia.com/companies-listing/corporate-filings-actions',
             observation='NSE corporate-action interface exposes symbols, series, purposes, face values, ex-dates and record dates. Complete historical correction/announcement coverage is not established by viewing the current table.',scope='Acquisition route only; no new complete historical action export obtained.'),
        dict(id='NSE_ANNOUNCEMENTS',url='https://www.nseindia.com/companies-listing/corporate-filings-announcements',
             observation='NSE filing search offers custom date queries and downloads. Exact original filing bytes, dissemination records and revision bounds must be retained where available.',scope='No historical filing corpus or certified clock acquired.'),
        dict(id='NSE_RESEARCH_DATA_LIST',url='https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20list%20under%20NSE%20Data%20Sharing%20Policy%20for%20Research%20and%20Analysis_20250728.pdf',
             observation='NSE research-data list identifies historical daily OHLC/turnover and security-report routes. It distinguishes freely available or cost-associated voluminous research data; a historical complete versioned master is not thereby promised free.',scope='Policy/reference inspection; no purchase, contact, subscription or large download. Later targeted page-find timed out; initial text inspection retained.'),
    ]
    for row in sources:row.update(inspected_at_utc=stamp,method='web tool primary-source text inspection',original_source_bytes_saved=False)
    save('primary_source_notes.json',sources)
    oldcfg=read(PRIOR/'protocol_config.json')
    pilotdates=[]
    for year in range(2017,2024):
        for month in [1,7]:pilotdates.append(next(d for d in oldcfg['permitted_sessions'] if d.startswith(f'{year}-{month:02d}')))
    c=dict(schema='RAMA_X_LONG_MOMENTUM_DYNAMIC_UNIVERSE_PROPOSED_V1',status='PREREGISTRATION_READY_PROPOSAL_DATA_BLOCKED',created_at_utc=stamp,
        hypothesis='On a dated liquid NSE universe, adding one fixed skipped-month12-2 total-return momentum feature to a matched15-feature Ridge improves20-session future total-return rank IC by at least0.005.',
        source_of_selection='Conceptual evidence/data feasibility after completed negative volume study; no new candidate performance computed',
        prior_volume_hypothesis='RETIRED_FROM_ACTIVE_TUNING; preserve completed null/negative result',
        universe=dict(exchange='NSE_CM',instrument='ORDINARY_FULLY_PAID_EQUITY',series='EQ',exclude=['ETFs','REITs','InvITs','SME','partly_paid','preference','warrants','debt'],
            historical_membership='Complete dated security/status/identity master required; include later disappeared/delisted firms; no current-member or future-survival filter',
            rebalance='First actual NSE session of each calendar month; rank candidate pool using information through d-2',
            count=100,liquidity='Median raw INR traded value on60 exact canonical sessions ending d-2; positive actual shares; no gap/zero filling',
            minimum_median_turnover_inr=20000000,minimum_listing_sessions=252,tie_break='Stable security_id ascending',
            daily_status='Known effective suspension/delisting/series changes remove admission prospectively; no midmonth replacement or outcome-driven substitution',
            master_completeness_gate=True,minimum_selected_names=100,listing_age_and_unit_scopes_required=True),
        history=dict(required_start='2010-01-01',required_end='2023-12-31',canonical_calendar='Actual dated NSE session files required; not invented weekday calendar',
            first_model_decision_not_before='2011-01-01',evaluation_years=[2021,2022,2023],
            folds=[dict(evaluation_year=y,train_decisions_after='2011-01-01',train_and_label_end_before=f'{y-2}-01-01',validation_year=y-2,reserved_calibration_year=y-1) for y in [2021,2022,2023]],
            validation_use='Fixed alpha100, no tuning; validation/calibration reserved for predeclared diagnostics only, never parameter/sample selection',
            exposure='2021-2023 already exposed in earlier project;2024-2025 excluded; this remains retrospective, not fresh OOS'),
        availability=dict(cutoff='09:00 Asia/Kolkata on decision d; information end d-2 for bars and eligibility liquidity',
            clock_rule='Only source bytes observed before cutoff OR independently documented bound tied to the exact historical source version; arbitrary assumed lags do not qualify this program',
            corrections='Bitemporal effective/availability versions retained; choose only version available as-of. No present-day back-adjusted feed or future action factor in earlier features',
            label_rule='Outcomes may become known later, but all training-label and correction versions must be available before that fold training cutoff'),
        primary_pair=dict(baseline='M0: newly fit15 price-derived feature Ridge; independent of frozen B1 and earlier raw-return B2',
            challenger='M1: same pipeline/sample/labels plus exactly one momentum252_skip21 feature',
            baseline_feature_names=oldcfg['features_B2'],baseline_basis='Use the same15 algebraic definitions on historically qualified total-return increments; this differs from the completed raw-price-return study',
            new_feature='At information session s=d-2: exp(sum(log(1+r_TR[k])) for k=s-251..s-21)-1; exactly231 consecutive qualified return intervals; skip latest21',
            estimator='Training-only median+missing indicators+standardization+Ridge(alpha100,unpenalized intercept)',
            feature_missing='New momentum cannot be imputed; no entire-missing baseline feature; any outcome/survival information cannot choose predictor eligibility',
            annual_refit=True,alpha=100,search_budget=0,minimum_training_dates=250),
        outcomes=dict(horizon_sessions=20,entry='Official OPEN on decision session d, after09:00 score cutoff',exit='Official CLOSE on d+19',
            type='Gross holding-period total shareholder return; not executable fill PnL',
            adjustments='Holdings/cash ledger: splits/bonuses affect shares on effective dates; cash dividends after entry accrue gross cash; exclude entitlement already ex before entry; no assumed future factor or missing cashflow',
            complex_events='Explicit rights, merger, suspension/delisting payoff/conversion records required. Unknown stays unknown and counts against coverage; never remove firms because they later disappear or substitute zero/last-price liquidation',
            labels='Cross-sectional percentile rank among same fixed past-selected cohort; paired scoring on identical computable outcomes; report missingness by exit/event state'),
        sample_gates=dict(complete_master_coverage_fraction=1.0,source_hash_matches_fraction=1.0,min_daily_matched_names=80,
            minimum_evaluation_dates=500,minimum_dates_each_year=126,minimum_prescheduled_nonoverlap_dates=26,
            minimum_outcome_coverage_fraction=.95,maximum_complete_date_missing_fraction=.05,
            minimum_training_dates_each_fold=250,require_inactive_delisted_outcome_evidence=True,change_thresholds_after_metrics=False),
        inference=dict(primary='Mean paired datewise Spearman IC(M1)-IC(M0)',bootstrap=dict(repetitions=2000,block_scheduled_sessions=63,seed=49,calendar_nan_gaps_retained=True,two_sided=True),
            nonoverlap='Prescheduled every20 canonical evaluation sessions starting first2021 session; never select offset for performance',
            positive='All mandatory gates, mean_delta>=0.005,CI95_lower>0,two_sided_p<.05,>=2/3 positive annual deltas; no single-fold-only promotion',
            negative='UpperCI<=0 OR point_mean<=0: null/negative exploratory result, not proof of zero effect',
            inconclusive='Executed but other positive criteria fail; CI upper<0.005 can additionally rule out the declared practical minimum',
            blocked='Any mandatory evidence/coverage gate fails; no fit. Record exact missing security/session/scope.',
            multiple_testing='One new primary comparison; previous volume study/prior selections disclosed. No parameter, feature, universe-size or window tournament.'),
        costs_and_exposures=dict(primary_portfolio_diagnostic='Long-only top20 equal weights versus same dated100-name equal-weight benchmark;20-session prescheduled rebalance; paired weights selected without future outcomes',
            reference_capital_inr=1000000,participation_cap_fraction_past_ADV20=.01,
            fee_rule='Dated official buy/sell statutory and exchange fee schedules required; no current tariff backdating',
            spread_impact='Dated spread/fill or independently supported conservative costs required for net claims. Without them label10/25/50bps one-way scenarios as illustrative only',
            diagnostic_cost_bps=[10,25,50],impact_sensitivity='If supporting data exist: fee+halfspread+gamma*sigma20*sqrt(order_notional/ADV20), gamma fixed0.1/0.3/0.5, no fitted calibration on test',
            short_portfolios='No net short-spread claim without dated borrow availability/cost evidence',
            risk_checks='Past beta120 to historically qualified NIFTY50; size/liquidity exposures; sector exposure only with dated classifications. These diagnose, never choose an alternative primary arm.',
            risk_neutralization='No adaptive post-result neutralization. Sector-neutral model would require separate proposal and dated sector data.'),
        stop_rules=['No fitting in current mission','No acquisition beyond small evidence pilot without a concrete authorized follow-up','Stop on missing master/action/version/delist scope; do not revert to fixed16 survivors',
            'If next study is null/negative, retire this feature rather than vary skip/window/alpha','Any preregistration change needs new version before metrics and selection-history disclosure'],
        prospective_justification='Only after evidence gates and statistically/economically robust exploratory results, independently reviewed untouched future period/universe design and separate registration/design/activation authorizations. No automatic transition.',
        free_evidence_pilot=dict(dates=pilotdates,scope='Fourteen first-Jan/first-Jul2017-2023 dated master/status/identity snapshots, with source availability/version evidence and examples of later-disappeared issuers. Content first/last trading dates do not substitute.',
            after_pilot='If viable, obtain full scope2010-2023. If unavailable free, stop and document gap; no paid purchase authorized.'),
        required_input_files=['dated_security_master_versions.jsonl','complete_master_scope_receipts.jsonl','raw_CM_OHLCV_INR2010_2023.parquet','dated_action_versions_and_cashflows.jsonl','delisting_merger_rights_outcomes.jsonl','NSE_actual_sessions2010_2023.json','historical_source_revision_manifest.json'],
        model_fits_authorized_this_mission=False,protocol_registered=False,strict_AX2_replaced=False,V1_study_replaced=False)
    save('proposed_protocol_config.json',c)
    report('PROPOSED_PROTOCOL.md','''# Proposed study — long momentum on a dated liquid NSE universe

**Status: preregistration-ready design, execution BLOCKED by data evidence. No model fit is authorized in this mission.** This proposal is separate from strict AX2, the completed B2/V1 study and the frozen RAMA-Rank protocol. Configuration is executable as a specification, not an authorization or automatically runnable backtest. All constants and required input names are in `proposed_protocol_config.json`.

**One falsifiable hypothesis.** One fixed skipped-month12-2 momentum feature adds at least0.005 mean paired20-session rank IC to an otherwise matched15-feature Ridge on a historically defined liquid100-name NSE universe. The economic rationale is persistent cross-sectional information diffusion at a longer horizon, while skipping the latest month reduces mechanical short-term reversal overlap. This is a hypothesis from established methodology, not newly observed Indian performance.

**Universe.** At the first actual NSE session of every month, start from the complete dated ordinary fully paid NSE EQ pool, including firms that disappear later. Exclude ETFs, funds, REITs/InvITs, SME, partly paid securities, preference/warrant/debt series. Require252 supported listing sessions and60 exact canonical positive-share trading observations ending d-2. Select100 by median raw traded value in INR, minimum₹20,000,000; ties use stable security ID. Identity, complete pool scope and admission status must be known by09:00 IST on decision d. Known daily suspensions/delistings change admission without future survivor filtering or midmonth replacement. Nominal liquidity threshold is fixed, not optimized for inflation or returns.

**History and timing.** Require2010-01-01 through2023-12-31 actual session and source coverage. First fitting decisions start no earlier than2011 after full feature warmup. Evaluate2021/2022/2023; for y train only decisions and label endpoints before January1 of y-2. Reserve y-2 for validation and y-1 for calibration diagnostics with no tuning. Fold parameters are fixed. This historical period is already exposed in earlier research; neither new universe membership nor a new feature makes it pristine. 2024-2025 are excluded.

**As-of contract.** Price/liquidity information ends at d-2. The hypothetical scoring cutoff is09:00 Asia/Kolkata on d. Actual historical observation or an independently documented bound tied to exact contemporaneous source bytes/revision scope is required. Assumed lag alone is not enough for this new program. Membership and actions use separate effective and availability dates. No future-adjusted prices, later-announced share factors or postdated listing/survival knowledge may enter an earlier feature. Training labels and revisions must also be known before the fold fit.

**Matched arms and feature.** M0 is a new Ridge(alpha100,unpenalized intercept) using the same15 algebraic price-feature definitions as the earlier study, now on consistently qualified total-return increments. M1 differs only by one feature: at s=d-2, compound231 qualified return intervals s-251 through s-21 and skip the latest21. Both arms use identical universe, predictors' past eligibility, labels, folds and preprocessing. Median/missing indicators and scaling fit on training rows only. The new momentum is never imputed. This basis change and the dynamic universe are common to both arms; the comparison isolates momentum's increment, not the effect of universe correction or a direct improvement over old B2/B1.

**Outcome.** Twenty actual sessions from official opening price on d, which follows the cutoff, to official closing price on d+19. Use gross holding-period shareholder wealth with explicit shares/cash changes: split/bonus share factors on effective dates, dividends after entry as cash, no pre-entry ex-dividend entitlement and no invented reinvestment. Rights, mergers and delisting/suspension terminal claims need documented payoffs/conversions. Unknown labels remain missing and count against gates; no post-exit survivor filtering, zero fallback or forced last-price liquidation. Entry/exit marks are labels, not certified executable fills.

**Evidence/sample gates.** Complete dated candidate pool, exact source hashes, dated identity/unit/action coverage and usable delisted outcomes are mandatory. Require100 selected names, ≥80 matched outcomes per scored date, ≥95% outcome coverage, ≤5% entirely unscorable scheduled dates, ≥500 scored evaluation dates, ≥126 per year, ≥26 fixed20-stride observations and ≥250 distinct training dates per fold. All231 momentum intervals must be present and compatible. No threshold or fold relaxation after metrics. Missing scopes block fitting before an estimator is constructed.

**Inference and costs.** Primary is date-average paired Spearman IC difference. Use2,000 moving-block resamples of63 scheduled sessions, seed49, preserve NaN gaps, and report a two-sided test/95% interval plus fixed20-stride contrast and annual stability. Positive requires Δ≥0.005, lower interval>0, p<.05 and at least two positive folds; a nonpositive mean or upper interval≤0 is null/negative; other executed findings are inconclusive. An interval entirely below0.005 can rule out the practical minimum. One primary hypothesis only, with prior selection history retained.

Secondary diagnostics are long-only top20 versus the same100-name equal-weight universe, capital₹1,000,000, fixed20-session rebalance and1% past-ADV20 participation cap. Dated fees, spread/fill/impact evidence are required for economically meaningful net claims. If unavailable,10/25/50bps one-way cost arithmetic stays illustrative. Optional documented impact scenarios use gamma0.1/0.3/0.5 without test-data fitting. No short-net result without dated borrow evidence. Past beta120, size and liquidity are exposure checks; sectors are checked only with dated classification evidence. No post-result neutralized alternative arm is selected.

**Stop and future validation.** Obtain a small dated-master evidence pilot before broad acquisition. If free original-version/action/delist evidence cannot be secured, stop rather than weaken to current survivors. No HMM, architecture search or feature/window/alpha tournament. A positive retrospective result would justify only designing a separately reviewed untouched future test with explicit source capture, registration, design approval and activation authorization. It would not activate any recorder or establish deployable alpha.
''')
    report('V1_SCIENTIFIC_CLOSEOUT.md',f'''# Retire V1 from active tuning; preserve the completed result

The exact completed primary result remains B2 IC={primary['B2_IC']:.12f}, V1 IC={primary['V1_IC']:.12f}, paired delta={primary['paired_delta_IC']:.12f},95% block interval=[{primary['uncertainty']['CI95'][0]:.12f},{primary['uncertainty']['CI95'][1]:.12f}], two-sided p={primary['uncertainty']['p_two_sided']:.9f},723 scored dates. All78 prior sealed artifacts match. The saved datewise mean/count and pre-performance protocol/config seal were independently checked; no old predictions, coefficients or reports changed.

**Decision: retire this20-session-normalized volume-surprise feature from active development on this panel.** There is no supported incremental improvement. This is not proof that every possible use of volume is useless. Lag1 delta+0.000774957 and lag5 delta−0.000476539 both have intervals spanning zero; neither prespecified sensitivity supports a materially different interpretation. All-actions sensitivity remains unexecuted because its2021 training fold has112 rather than126 dates. No newly tuned lag, feature or model was tried here.

The price-only baseline's near-zero IC does not uniquely identify a cause. Weak feature relevance, the selected large survivor sample, training-window/distribution shift, raw price-return target/dividend treatment and exclusion/coverage effects are plausible competing explanations. This mission did not run the factorial experiments needed to distinguish them. Engineering leakage checks do not establish predictive relevance; a negative result is a legitimate answer.

The archived Ridge IC0.0495663359691228 is not a matched B1-versus-B2 comparison. The archived results use year-specific models on a different36-name historical scope, while B1 is one frozen2023 artifact and new B2 is re-estimated on16 survivors with different source restoration, eligibility/action masks, lag and matched labels. The frozen reference trained2017-07-21 through2020-11-13. Older RAMA-X also used a different one-session residual target and40 names. Data, target, dates, universe, preprocessing/model identity and outcome samples must all match before comparing ICs causally. `outputs/rama_x_ax1/v1/comparison_bridge.json` documents those differences; no archived IC is substituted for a new score.

Earlier HMM/reliability/allocation work established no incremental alpha in the directly relevant qualified comparison. A common positive scaling gate can preserve ordering and cannot itself create cross-sectional rank information. Regime/covariance complexity does not resolve weak ranking inputs or source/universe limitations. That evidence does not justify a new HMM or allocation search.

All conclusions remain retrospective because fixed16 is survivor-selected,2021-2023 and model choices were already exposed, sources lack original vintage/revision bounds, action coverage is partial and the availability lags were assumptions. Raw price/cost proxies omit executable-fill/borrow/cash-dividend proof. Strict AX2 remains blocked. No scientific promotion or operational recommendation follows from the completed null/negative result.
''')
    directions=[
        dict(direction='Dated dynamic universe + one long-horizon skipped-month momentum ablation',economic_rationale='Broader cross-sectional dispersion; established longer-horizon continuation rationale',incremental_information='231-return skipped-month horizon exceeds existing1/5/20/60-session blocks',PIT_feasibility='Raw turnover/identity content exists2017-2023; full dated master/version/action/delist scope missing',survivorship_leakage='Controlled only by complete as-of pool and exit outcomes, not current survivors',statistical_testability='One matched15-vs16 feature comparison, purged annual folds, paired block inference',cost='Low CPU; nontrivial free evidence acquisition; small master pilot first',selection_risk='One explicitly post-V1-selected hypothesis; no performance search',priority='SELECTED_CONDITIONAL_ON_EVIDENCE'),
        dict(direction='Sector-neutral or market-residual momentum',economic_rationale='Reduce common exposure/industry effects',incremental_information='Residualized price factor may differ from rawmomentum',PIT_feasibility='Dated sector classifications/factor releases not available; market proxy basis/vintage incomplete',survivorship_leakage='Same universe prerequisites plus classification look-ahead',statistical_testability='Possible matched comparison after additional evidence',cost='Low CPU but higher data burden',selection_risk='Choosing neutralization after observing factor results would add selection',priority='DEFER; beta/sector exposures diagnostic only'),
        dict(direction='Liquidity/tradability predictor',economic_rationale='Liquidity premia or price pressure',incremental_information='Activity may add information, but currentV1 does not support this inference',PIT_feasibility='Daily turnover is available; spread, borrow and execution histories are not',survivorship_leakage='Post-selection by observed trading activity risks bias',statistical_testability='Requires separate feature and realistic cost question',cost='Moderate acquisition cost; no order-book scraping authorized',selection_risk='Risks replacing a negative volume feature with nearby data-mined activity variants',priority='USE_LIQUIDITY_FOR_COMMON_UNIVERSE_ELIGIBILITY_ONLY'),
        dict(direction='Fundamentals/announcement or broader alternative families',economic_rationale='Distinct cashflow/information sources',incremental_information='Potentially new nonprice information',PIT_feasibility='Historical filing availability/revisions and standardized values missing',survivorship_leakage='High restatement and reporting-delay risk',statistical_testability='Not yet evidenced',cost='High acquisition/engineering burden',selection_risk='Large implicit feature/search budget',priority='DEFER'),
    ]
    pd.DataFrame(directions).to_csv(OUT/'DIRECTION_COMPARISON.csv',index=False)
    report('SELECTED_DIRECTION_AND_RATIONALE.md','''# One next program: longer-horizon momentum on a dated liquid universe

The selected hypothesis is one skipped-month12-2 momentum feature added to a matched baseline on a historically defined liquid100-name NSE universe. A dynamic universe is the common sampling foundation, not a separately selected alpha strategy. The paired test isolates one feature; it does not attribute changes versus old B2 to universe expansion or claim that survivor correction itself generates alpha.

[French's primary daily-momentum methodology](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/det_mom_factor_daily.html) supplies an established skipped-month/longer-horizon rationale. It concerns US securities and does not demonstrate an Indian signal. This proposal's exact231-interval daily approximation, matched Ridge and universe rules are separately declared. No academic coefficient, foreign return series or new backtest selects this direction.

The tradeoff is deliberate: one interpretable price feature requires fewer new predictor-release sources than fundamentals or alternative data, yet changes the information horizon beyond the current60-session baseline. Broader dated membership addresses a known inference limitation rather than repeating nearby volume variants. It still needs substantially better membership, vintage, action and exit data; low computation does not make the evidence free or easy.

Sector-neutral/residual momentum is deferred because dated classifications/factor clocks add unresolved dependencies. Liquidity is used for common tradability eligibility, not another alpha feature selected after negativeV1. Broader nonprice and HMM/nonlinear directions are deferred. `DIRECTION_COMPARISON.csv` records rationale, incremental information, feasibility, leakage, statistical testing, cost and selection risks for the small conceptual candidate set.
''')
    requirements=[
        dict(dataset='Complete historical NSE security/status master',required_fields='security_id,symbol,ISIN,series,instrument_type,status,listing_date,valid_from,valid_to,announcement/version availability,scope completeness',scope='All candidate ordinary EQ securities;2010-2023; includes exits',source_url=sources[1]['url'],local_status='UNAVAILABLE_AS_DATED_COMPLETE_VERSIONED_SCOPE',smallest_request='Fourteen explicit Jan/Jul2017-2023 master snapshots and change/exit evidence first'),
        dict(dataset='Raw daily CM bars and turnover',required_fields='date,symbol,series,ISIN,OHLC,actual shares,turnoverINR,trades,source/member hash,release/version evidence',scope='2010-2023 actual sessions for complete candidate pool',source_url='https://www.nseindia.com/all-reports#cr_equity_archives',local_status='3058587 source-content rows2017-2023; not complete qualified2010-2023 vintage',smallest_request='Bind current annual snapshots; no repeated special-session download; obtain missing early scope only after master pilot'),
        dict(dataset='Dated actions and cashflows',required_fields='security_id,type,announcement_at,effective/ex_date,ratio,cash,currency,revision,complete_scope,source_hash',scope='Price/total-return lookbacks and20-session outcomes; no absence inferred',source_url=sources[2]['url'],local_status='150 positive pilot facts; incomplete broader universe scope',smallest_request='Dated raw filings for splits/bonuses/dividends/rights/mergers; source availability and complete export scope'),
        dict(dataset='Exit/delist/suspension outcomes',required_fields='security_id,event_date,announcement_at,cash/share conversion,payoff entitlement,source_version',scope='All securities selected before later disappearance',source_url=sources[3]['url'],local_status='UNAVAILABLE_AS_COMPLETE_PAYOFF_HISTORY',smallest_request='At least independently identified disappeared issuers in master pilot; never a survivor-only sample'),
        dict(dataset='Actual session calendar and source-version availability',required_fields='session,open,close,special_session,release/completion clock,bound documentation,revision policy,exact bytes/hash',scope='2010-2023; same time basis as every feature and fit cutoff',source_url='https://www.nseindia.com/all-reports',local_status='1733-session2017-2023 calendar and eight authenticated files; historical vintage/earlier scope incomplete',smallest_request='Retain special sessions; seek independently supported original-version bounds rather than assume lag'),
        dict(dataset='Cost and risk diagnostics',required_fields='dated fees,spread/fill/borrow if needed,NIFTY50 historical index,dated sector IDs if available',scope='Each economic evaluation and risk diagnostic date',source_url='https://www.niftyindices.com/reports/historical-data',local_status='Historical full economic certification not acquired; no claimed realistic net alpha',smallest_request='Public dated official tariff/benchmark routes; use only labeled cost scenarios if fill/spread evidence absent'),
    ]
    save('free_data_acquisition_manifest.json',dict(created_at_utc=stamp,required_datasets=requirements,pilot_dates=pilotdates,
        downloads_this_mission=0,purchases_authorized=False,contacts_or_messages_sent=False,bulk_acquisition_authorized=False,
        free_route_not_free_complete_delivery_guarantee=True,stop_if_free_historical_versioned_scope_unavailable=True))
    matrix=[]
    for q in requirements:matrix.append(dict(requirement=q['dataset'],status='BLOCKED_OR_PARTIAL',available_evidence=q['local_status'],required_scope=q['scope'],historically_qualified_next_study_rows=0))
    pd.DataFrame(matrix).to_csv(OUT/'SOURCE_AVAILABILITY_AND_ACTION_GATE_MATRIX.csv',index=False)
    report('COVERAGE_FEASIBILITY.md',f'''# Evidence feasibility — model execution blocked

Local metadata verifies **{sum(a['rows'] for a in inventory['annual_source_metadata']):,} annual all-symbol/all-series source rows over seven2017-2023 files**, with daily symbol/series/ISIN, OHLC, raw quantity and rupee turnover fields. This is promising content breadth for price/liquidity diagnostics. It does not identify a complete historical investible universe or certify that each file version existed before past cutoffs. The fixed16 recovered panel remains27,728 complete positions; eight original special-session ZIPs were already authenticated and are not downloaded again.

The proposed study requires2010-2023 coverage, complete as-of candidate-pool/status masters,252-session listing/feature scope,60 actual liquidity sessions, dated action/cashflow compatibility and exit payoffs. None of the current master page, first/last observed trade, annual identity aggregation or40-name normalized panel certifies those conditions. The full historical master/version and delisted-outcome requirements remain unavailable. **Historically qualified next-study rows/universe dates:0; new model fits:0.** This is a blocked data gate, not evidence of a weak or strong proposed factor.

Smallest practical milestone: assess the fourteen exact dates in `free_data_acquisition_manifest.json` for complete dated master/status/identity and source-availability scope, including later-disappeared firms. Do not build a new full data platform or download a decade of bars first. If that pilot can establish source feasibility, acquire the remaining2010-2023 calendar/bar/action/exit/version scope and seal all hashes before any fit. If free evidence cannot support it, stop with the exact missing files/scopes; no paid purchase is authorized.

[NSE's research-data list]({sources[4]['url']}) and [current security-master route]({sources[1]['url']}) are authoritative acquisition pointers. They do not guarantee complete historical-version delivery at zero cost. No large dataset, subscription or contact was used here. The22 synthetic diagnostic tests validate fail-closed temporal logic; they do not supply missing real evidence.
''')
    report('LEAKAGE_MULTIPLICITY_AND_IMPLEMENTATION.md','''# Leakage, selection budget and bounded implementation plan

Implemented `research/rama_x_next_program/v1/eligibility.py`: dual effective/availability membership versions; supported conservative-bound alternative; explicit timezone and source/version/hash gates; complete dated candidate-pool scope requirement; no current-survivor inference; exact60 canonical liquidity sessions; stable-ID deterministic selection; identity/unit/action and listing-age rejection; no duplicate or filled bars. It is a diagnostic consumer of verified evidence, not an authenticator of caller-supplied source claims. It never computes a factor, fits an estimator or writes a genuine event.

22 final tests pass, covering future downloads, equal/unknown cutoff, naive clocks, valid versus unsupported historical bounds, future-effective and later-revised delistings, symbol recycling, ambiguous versions, future turnover, incomplete candidate pools, missing/duplicate sessions, units/actions/identity/listing age. The first20-case run preceded an independently identified missing complete-pool gate; its XML is retained and the final22-case receipt supersedes it. No market metric was inspected to make that engineering correction.

Next implementation, after the data pilot: retain raw versioned masters/bars/filings; validate source provenance; construct as-of memberships plus explicit shareholder-wealth/action/exit records; generate paired eligibility before outcomes; independently test all feature/endpoints/purge/preprocessing; seal final data/code/config; then, in a separately authorized mission, fit exactly the declared two arms and evaluate once. No HMM, allocation search, model zoo, repeated V1 tuning or automatic activation is included.

The new primary hypothesis is explicitly selected after a negative volume study. Keep that history in the trial registry. One primary contrast, fixed231/21 window,100 names,alpha100,20-session target,annual folds and thresholds; no choices made from challenger performance. Secondary risk and cost diagnostics cannot rescue a failed primary. If a data incompatibility requires a change, issue a versioned amended proposal before computing any new performance and disclose the change. Do not label2021-2023 or2024-2025 pristine.

Reproduce diagnostics from the required project root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_x_next_program/v1/test_eligibility.py --basetemp=/tmp/rama_x_next_program_REVIEW --junitxml=/tmp/rama_x_next_program_REVIEW.xml
.venv/bin/python -B research/rama_x_next_program/v1/eligibility.py /path/to/verified_universe_input.json
```

The input JSON supplies `records`, `bars`, `decision_session`, timezone-aware `cutoff`, `information_session`,60 `lookback_sessions` and `universe_scope` with complete-master evidence. The returned selection includes rejections and explicitly states no performance was used. Current unqualified retrospective rows must not be relabeled as verified input just to make the diagnostic pass.
''')
    report('SCIENTIFIC_HANDOFF.md','''# RAMA-X next-program handoff

Completed: immutable V1 result verification and scientific retirement from active tuning; comparison of four conceptually distinct directions; selection of one long-horizon momentum hypothesis; complete preregistration-ready protocol/config; free-source evidence/acquisition manifest and coverage gates; tested dated-universe/identity diagnostic; preservation receipt and additive seal.

Not completed or claimed: original historical-vintage qualification, a complete representative historical universe, complete action/delist outcomes, any new factor performance, new estimator fitting, alpha, net tradable returns, untouched OOS evidence, prospective approval or recorder activation.

One next research milestone: complete the fourteen-date historical master/version/exit evidence feasibility pilot. Only if it passes should the single proposed comparison proceed through data/code sealing and a separately authorized execution. Keep the completed negative V1 result and strict AX2 blockers intact.
''')
    bindings={str(p.relative_to(ROOT)):digest(p) for p in Path(__file__).parent.glob('*.py')}
    save('proposal_seal.json',dict(sealed_at_utc=stamp,status='PROPOSED_ONLY_NOT_REGISTERED_OR_EXECUTED',
        config_sha256=digest(OUT/'proposed_protocol_config.json'),protocol_sha256=digest(OUT/'PROPOSED_PROTOCOL.md'),source_sha256=bindings,
        primary_hypotheses=1,new_candidate_performance_calculations=0,model_fits=0,data_gate='BLOCKED',test_cases=22,
        prior_V1_result_unchanged=True,strict_AX2_unchanged=True))
    print(json.dumps(dict(proposal='ONE_LONG_MOMENTUM_DYNAMIC_UNIVERSE_STUDY',status='DATA_BLOCKED_PROPOSED_ONLY',diagnostic_tests=22,model_fits=0,pilot_dates=pilotdates),indent=2))


if __name__=='__main__':main()
