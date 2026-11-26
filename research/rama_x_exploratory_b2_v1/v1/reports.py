"""Describe the frozen result without changing research or execution settings."""
import importlib.metadata
import os
import platform
import re
from study import *


def prose_spaces(text):
    # Human-readable prose; preserve code, source URLs and file identifiers.
    parts=re.split(r'(```[\s\S]*?```|`[^`]+`|https?://[^\s)]+|[A-Za-z0-9]+(?:[_/][A-Za-z0-9_.-]+)+)',text)
    for i in range(0,len(parts),2):
        t=re.sub(r'(?<=[a-z])(?=\d)',' ',parts[i])
        t=re.sub(r'(?<=\d)(?=[a-zA-Z])',' ',t)
        t=re.sub(r';(?=\S)','; ',t)
        parts[i]=t.replace('.37 fixed-stride','. 37 fixed-stride')
    return ''.join(parts)


def report(name,text):
    with (OUT/name).open('x') as f:f.write(prose_spaces(text.strip())+'\n')


def main():
    c=config();r=read(OUT/'results.json');p=r['primary'];u=p['uncertainty'];data=read(OUT/'qualified_dataset_manifest.json')
    recovery=read(OUT/'initial_recovery_verification.json');events=pd.read_csv(OUT/'event_unit_mapping.csv')
    pred=pd.read_parquet(OUT/'primary/predictions.parquet');ic=pd.read_csv(OUT/'primary/datewise_paired_IC.csv')
    foldrows='\n'.join(f"| {a['year']} | {a['dates']} | {a['B2_IC']:.8f} | {a['V1_IC']:.8f} | {a['delta_IC']:+.8f} |" for a in p['folds'])
    sensitivity=[]
    for name,s in r['scenarios'].items():
        if s['status']=='EXECUTED':sensitivity.append(f"| {name} | {s['scored_dates']} | {s['paired_delta_IC']:+.8f} | [{s['uncertainty']['CI95'][0]:+.8f}, {s['uncertainty']['CI95'][1]:+.8f}] | {s['uncertainty']['p_two_sided']:.4f} |")
        else:sensitivity.append(f"| {name} | Not fit | — | Coverage blocked: 2021 training dates 112 < 126 | — |")
    sensitivity='\n'.join(sensitivity)
    cost=[]
    for b in c['cost_one_way_bps']:
        a=r['cost_proxy_means'][f'B2_net_proxy_{b}bps'];v=r['cost_proxy_means'][f'V1_net_proxy_{b}bps']
        cost.append(f'| {b} | {a*10000:+.3f} | {v*10000:+.3f} | {(v-a)*10000:+.3f} |')
    cost='\n'.join(cost)
    frame(OUT/'PROVENANCE_GATE_MATRIX.csv',pd.DataFrame([
        dict(requirement='Current original-source archive origin',strict_AX2='CONTENT_PROVENANCE_PASS',exploratory='PASS',evidence='archive_refetch_receipt.json: all8 HTTP200 hashes match',availability_class='CURRENT_OBSERVATION_2026_ONLY',limitation='Not an original2017-2023 publication-version proof'),
        dict(requirement='Original historical availability',strict_AX2='BLOCKED',exploratory='ASSUMPTION_DISCLOSED',evidence='No contemporaneous release/version receipts',availability_class='UNKNOWN_ORIGINAL_VINTAGE',limitation='Zero confirmed historical-version observations'),
        dict(requirement='Supported historical conservative bound',strict_AX2='BLOCKED',exploratory='NOT_CLAIMED',evidence='NSE snapshot specification is dated2024, after this panel',availability_class='NO_SUPPORTED_BOUND_FOR_THESE_BYTES',limitation='Generic end-of-day generation does not bind historical ZIP revision'),
        dict(requirement='Lag scenarios',strict_AX2='INSUFFICIENT',exploratory='PASS_AS_SCENARIO',evidence='Frozen d-2 primary; d-1/d-5 sensitivities',availability_class='ASSUMED_LAG_NOT_PROVEN_BOUND',limitation='Longer lag does not remove later-revision contamination'),
        dict(requirement='Exact content/session/universe grid',strict_AX2='CONTENT_PASS',exploratory='PASS',evidence='27728 unique16x1733 EQ rows;8 special sessions retained',availability_class='SOURCE_CONTENT',limitation='Fixed16 survivor selection; not historical investibility'),
        dict(requirement='Raw share/price unit integrity',strict_AX2='CONTINUITY_SCOPE_BLOCKED',exploratory='PASS_WITH_CENSORING',evidence='OHLC/quantity/turnover and ISIN checks; no predecessor mismatches; structural boundaries excluded',availability_class='RETROSPECTIVE_QC',limitation='No complete original unit/vintage guarantee'),
        dict(requirement='Corporate-action completeness',strict_AX2='BLOCKED',exploratory='LIMITATION_ACCEPTED_IN_SEPARATE_PROTOCOL',evidence='150 positive retrospective events; full absence not certified',availability_class='PARTIAL_POSITIVE_FACTS',limitation='No complete-action or total-return claim'),
        dict(requirement='Effective identity chronology',strict_AX2='FULL_SCOPE_BLOCKED',exploratory='PASS_LOCAL_CONTENT_AND_BOUNDARY_SCREEN',evidence='All gap IDs match adjacent source IDs;5 known transitions;63 action-ID conflicts retained',availability_class='RETROSPECTIVE_DATED_FACTS',limitation='Action IDs not treated as historical security masters'),
        dict(requirement='Historical release/completion/corrections',strict_AX2='BLOCKED',exploratory='LIMITATION_DISCLOSED',evidence='Raw data are a retrospective snapshot; currentNSE matches retained',availability_class='UNKNOWN_HISTORICAL_REVISION_SCOPE',limitation='No true PIT reconstruction claimed'),
        dict(requirement='Training/evaluation coverage',strict_AX2='NOT_QUALIFIED',exploratory='PASS',evidence='Primary254/474/726 train dates;248/248/227 eval dates',availability_class='ELIGIBLE_RETROSPECTIVE_SAMPLE',limitation='All-actions sensitivity fails112 training dates in2021; no fit'),
    ]))
    report('SOURCE_AND_COVERAGE_REPORT.md',f'''# Source and coverage

All work resolves from `{ROOT}`. The additive output namespace is `{OUT.relative_to(ROOT)}`. No input from rama-free-probe is read.

The copied v2 seal has **29 present matching files, zero hash mismatches, and19 missing referenced v2 data/snapshot files**. Missing items are enumerated in `initial_recovery_verification.json`. Original report text contains historical references to the old workspace; those sealed historical statements were not rewritten. Existing recovery code resolves WORK from this repository and ORIGINAL points here. Its default v2 data files are missing, so the15 reused archive/corruption tests bind only their in-memory DATA variable to intact main-project v1/raw. No sealed code was changed. The old54-test receipt is retained;37 engineering tests now pass.

All eight staged legacy archives were independently fetched once from the confirmed NSE route `https://nsearchives.nseindia.com/content/historical/EQUITIES/YYYY/MON/cmDDMONYYYYbhav.csv.zip` on **2026-10-30**. Every HTTP200 payload SHA-256 exactly matches the prior staged archive. Exact retrieval timestamps/URLs, current bytes and hashes are retained. These are current-source authentication receipts, not original publication timestamps.

The intact v1 fact panel contains27,600 annual exchange-derived rows plus128 recovered official-source rows. The new study validates and binds these33 source/specification files. Exactly16 survivor-selected EQ names x1,733 permitted sessions =27,728 complete positions. Dates span2017-01-02 through2023-12-29, including all eight special sessions. Every row has positive finite OHLC, integer positive share quantity, valid OHLC ordering and checksum-valid ISIN. Traded value/quantity lies within observed daily low/high; predecessor-close comparisons find0 mismatches. No source row is overwritten and no bars are inferred.

Primary exclusions remove{data['primary_excluded_return_intervals']} structural/identity/large-jump intervals, leaving{data['primary_valid_return_intervals']} nonmissing raw price-return intervals (16 initial returns also undefined). Past eligibility admits{data['primary_eligible_feature_positions']} stock/decision positions across the full panel. There are{data['primary_valid_outcome_positions']} complete twenty-session outcome positions over the research period. These are **exploratory eligible**, never strict AX2-qualified; strict count remains0.

Evaluation2021-2023 has742 scheduled dates;723 meet the fixed15-name paired-outcome rule, with11,438 stock/outcome observations. The19 unscorable tail dates lack complete future outcomes. There are593 dates with16 outcomes and130 with15. Stored primary prediction grid has{len(pred)} rows, of which{int(pred.score.notna().sum())} are finite forecasts; remaining rows explicitly retain unavailable forecast slots. Each arm has the same finite prediction keys. No 2024–2025 data are used.

The previous18 provider positions contain12 exact OHLCV matches and six HDFCBANK price/volume conflicts. Older vendor panels already contained96 special-session payload positions, so128 newly recovered original annual-source positions means110 beyond the prior provider set, or26 beyond the inspected vendor/provider union. This accounting is preserved; adjusted observations are never raw-source substitutes.

Primary fold training dates/rows are254/3,935,474/7,396 and726/11,341, with label ends strictly before2019,2020 and2021 respectively. Evaluation dates are248,248 and227. The separate all-actions sensitivity fails its2021 training gate at112<126 and is not fit. The exact rejected-date coverage is retained in `all_actions_training_date_exclusions.csv`.
''')
    report('ACTION_IDENTITY_UNIT_AUDIT.md',f'''# Action, identity and unit audit

`event_unit_mapping.csv` preserves150 positive retrospective action facts, effective dates, raw subjects, original action ISIN, contemporaneous quote ISIN, source hashes and documented factors. **{int((~events.identity_matches).sum())}** action identifiers disagree with quote identifiers. They are retained and never used as dated security masters. No absence/completeness claim is inferred from this partial feed.

| Security | Ex-date | Raw identity changes on | Old → new ISIN | Documented share factor |
|---|---|---|---|---:|
| BRITANNIA |2018-11-29|2018-11-30|INE216A01022 → INE216A01030|2|
| HDFCBANK |2019-09-19|2019-09-20|INE040A01026 → INE040A01034|2|
| EICHERMOT |2020-08-24|2020-08-25|INE066A01013 → INE066A01021|10|
| TATASTEEL |2022-07-28|2022-07-29|INE081A01012 → INE081A01020|10|

[NSE BRITANNIA clearing notice](https://nsearchives.nseindia.com/content/circulars/CMPT39438.pdf) supports its split, ex/record dates and old code; new code is observed in raw rows. [NSE HDFCBANK clearing notice](https://nsearchives.nseindia.com/content/circulars/CMPT42091.pdf) supports its split; [dated MSE identity notice](https://www.msei.in/SX-Content/Circulars/2019/September/Circular-8106.pdf) names both codes. EICHERMOT is supported by [NSE Clearing](https://archives.nseindia.com/content/circulars/CMPT45406.pdf) and the [dated MSE identity notice](https://www.msei.in/SX-Content/Circulars/2020/August/Circular-9380.pdf). [NSE TATASTEEL listing notice](https://archives.nseindia.com/content/circulars/CML53019.pdf) specifies the new code,10-to-1 split and ex-date applicability. All these PDFs were freshly retrieved and hashed; note that raw identity can change later than trading units. JSWSTEEL's fifth observed split/identity boundary is also excluded.

Known equity bonus rows include ICICIBANK1:10, LT1:2 and INFY1:1. Their dated positive source records supply diagnostic multipliers1.1,1.5 and2, which are **never applied**. Rights, buybacks, structural arrangements and ambiguous material events receive conservative boundary exclusion. The two Britannia 'bonus' rows refer to debenture distributions and never create an equity share multiplier. Ordinary dividends remain raw **price returns**, excluding cash reinvestment; the frozen all-actions sensitivity removes them. No adjusted total-return series is manufactured.

The six HDFCBANK provider volumes are exactly2x official quantity, while prices are approximately half. The issuer's [2025-08-28 allotment notice](https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/about-us/stakeholders-information/disclosures/other-stock-exchange-disclosure/18/28aug2025-se-disclosure-allotment.pdf) independently confirms a1:1 equity bonus with record date2025-08-27. The dated action is verified in a freshly downloaded issuer PDF (`hdfcbank_bonus_verification.json`); the old issuer URL timed out. A later bonus adjustment is compatible with the numerical discrepancies. **The provider's adjustment policy/causal attribution remains unproved**, and no inverse correction is inferred. That2025 event is outside the panel and never used in features or rescaling.

For primary returns, an effective structural event, reported ISIN change, >30% daily raw move or >.011 predecessor-close mismatch invalidates that interval and the following interval. Volume requires21 actual compatible positive-integer slots; unit boundaries reset the full span. No event affects a feature before its effective date; retrospective exclusion is disclosed quality screening, not proof of historical announcement knowledge. No factor is concatenated across any incompatible unit boundary. Unknown full action/correction scope remains a strict AX2 blocker.
''')
    report('B2_V1_RESULTS.md',f'''# B2 versus V1: {r['decision']}

The frozen primary two-session-lag study executed six historical model fits, with twelve further fits for predeclared lag1/lag5 diagnostics: **{r['market_model_fits']} total; zero parameter searches**. All-actions sensitivity failed coverage and had zero fits. Strict AX2 was not trained.

| Primary metric | Value |
|---|---:|
| B2 mean rank IC | {p['B2_IC']:.12f} |
| V1 mean rank IC | {p['V1_IC']:.12f} |
| Paired V1 − B2 | {p['paired_delta_IC']:.12f} |
|95% moving-block interval|[{u['CI95'][0]:.12f}, {u['CI95'][1]:.12f}]|
|Centered-bootstrap two-sided p|{u['p_two_sided']:.9f}|
|Scored / scheduled dates|{p['scored_dates']} / {p['scheduled_dates']}|
|Fixed-stride nonoverlap dates|{p['prescheduled_nonoverlap_dates']}|
|Nonoverlap mean delta IC|{p['nonoverlap_delta_IC']:.12f}|
|Approximate63-session block-equivalent count|{p['conservative_block_count_approx']:.2f}|

| Year | Paired dates | B2 IC | V1 IC | Delta IC |
|---|---:|---:|---:|---:|
{foldrows}

**No supported incremental volume signal.** Both absolute mean ICs are near zero; the primary increment is slightly negative and the interval includes zero. Only one of three annual increments is positive. This is not evidence that all volume information is useless: it is a negative/null result for this one feature, estimator, survivor-selected panel and disclosed vintage assumptions.

`primary/datewise_paired_IC.csv`, predictions, model/preprocessing artifacts, monthly diagnostics and optional replay code permit exact review. NaN forecast slots are retained rather than asserted as real predictions. Portfolio/cost and lag results are secondary and cannot change the primary classification. The diagnostic regime split has positive-past-market60 delta−0.00184139 over532 dates and nonpositive delta+0.00354063 over191 dates; no regime-specific model was selected or trained.
''')
    report('STATISTICAL_AND_COST_SENSITIVITY.md',f'''# Dependence, timing and stylized cost sensitivity

The prespecified inference resamples2,000 blocks of63 scheduled sessions with seed49 and retains missing calendar slots. Daily overlapping20-session outcomes and stock rows are not independent. There are723 scored dates but only37 fixed-stride nonoverlap observations and roughly11.48 scorable63-session block-equivalents. The interval/p are approximations, not a guarantee of correct small-sample coverage. No multiplicity-adjusted claims are made for secondary sensitivities.

| Frozen scenario | Scored dates | Paired delta IC |95% block interval / status|Two-sided p|
|---|---:|---:|---|---:|
{sensitivity}

The primary and lag5 increments are negative; lag1 is positive but its interval includes zero. Timing robustness therefore does not support a stable positive increment. All-actions exclusion is **not demonstrated robust**: the2021 fold has only112 valid training dates versus126 required. No parameter, threshold or fold was changed to force that sensitivity to run. A future separate protocol would need sufficient additional pre2017 training coverage or a newly specified chronology; inventing fourteen training dates is not permitted.

Source-choice sensitivity is constrained: the alternate vendors contain adjusted and materially conflicting values, with no compatible verified raw unit chain. No alternate-source fit or substitution was attempted. Official versus vendor differences remain in the inherited reconciliation artifacts.

Cost diagnostics use36 computable fixed20-stride top4-minus-bottom4 paired **price-mark spreads**, gross exposure2. The forecast selection uses past scores; missing future selected outcomes cause an omitted pair, never replacement. Of38 scheduled rebalances,2 are uncomputable. Mean absolute one-way weight change is2.5000 for B2 and2.4444 for V1, as fractions of reference capital.

|One-way cost bps|B2 mean20-session spread bps|V1 mean20-session spread bps|V1−B2 bps|
|---:|---:|---:|---:|
{cost}

The volume arm does not improve this gross or cost-subtracted spread proxy. **These are not executable net returns**: close marks are not fills, the forecast cutoff does not certify access at the prior close, cash dividends are omitted, short borrow/taxes/impact constraints are absent, and future-label censoring conditions the diagnostic sample. No annualized return, Sharpe, turnover-optimized rule or deployable alpha claim is reported.
''')
    report('LIMITATIONS_AND_EXPOSURE.md','''# Limits and prior exposure

This is a retrospective survivor-panel comparison. The fixed16 names survived selection; current membership/identities do not establish historical investibility. A future broader universe needs dated listing/delisting, series, liquidity/free-float, suspension and inclusion rules, plus treatment of disappeared firms and complete actions, without outcome-based inclusion.

The inherited b4_3/v2 predictions.parquet already exposes104,250 predictions/labels for2021-2023 across momentum, reversal, volmom, Ridge and XGBoost. Earlier AX1/AX2 new market prediction files were empty/blocked, but the project period, model class and universe were already exposed. This study's own protocol was frozen before its new paired metrics; that does not erase earlier exposure. 2024-2025 are excluded and are not called pristine holdouts.

Current original-source authenticity for the eight recovered archives is now strong: newly fetched NSE bytes match. The remaining historical annual history is exchange-derived and hash-bound. Neither current matching files nor the snapshot specification establishes the original historical version/revision state. No confirmed original release timestamp or independently defensible bound tied to these historical bytes was obtained. d-1/d-2/d-5 are explicitly assumed lag scenarios, not true PIT reconstruction. Later revisions could affect any retrospective result.

Positive dated actions/identity facts support conservative interval exclusions; complete corporate-action absence is not certified. Retrospective event and identity screening can change which labels are measurable, even though future-effective events do not alter earlier feature calculations. Ordinary dividends are raw price-return effects, not reinvested total returns. All-actions sensitivity lacks sufficient2021 training dates. No unknown rights/merger/split interval is repaired with an inferred factor.

Market-average inputs use the same fixed16 panel, not an independently historical market index. Rank-IC and portfolios are conditional on matched computable outcomes; rejected outcomes stay missing. Overlapping horizons reduce effective sample size substantially. The bootstrap is an approximate moving-block procedure. Cost and spread calculations are censored price-mark arithmetic, not fill, borrow or trading evidence.

The negative/null finding supports neither deployment nor a search for a favorable lag on the same exposed panel. Any new feature family, estimator or universe requires a new frozen study and multiplicity disclosure. Strict AX2 remains blocked, independent of whether this separate exploratory result were positive or negative.
''')
    report('DATA_LEAKAGE_TEST_REPORT.md','''# Leakage and engineering validation

37 tests passed, with0 failures:15 reused archive/corruption recovery cases and22 study cases. The old54-case receipt remains preserved. Test timestamps and source hashes are bound before historical fitting. The test suite uses four synthetic-only model fits to check training/preprocessing; these are separate from18 historical exploratory fits.

Checks cover future returns/volume not changing earlier features; exact1/2/5-session shifts; the21-slot normalization and complete reset after missing, fractional or incompatible volume; effective-date-only event masks; split ex-date before reported ISIN transition; Britannia debenture classification; all six HDFCBANK conflicts; eight special sessions; duplicate/missing bars; explicit missing20-session outcomes; past eligibility independent of later labels; training labels ending before validation; identical B2/V1 training rows; training-only medians/scalers and invariance to future feature/label perturbation; matched-prediction omission rejection; changed input hashes invalidating execution; no relabeling of strict AX2; and no portfolio reselection on missing selected outcomes.

The executable study reuses exact numerical feature/label/IC/bootstrap functions extracted from hash-bound existing source. New estimator fitting lives only under the separate exploratory protocol and never forges strict AX2 evidence. Original protected state matched before the first fit. `reproduce.py` verifies saved numerical model projections and primary/sensitivity IC/bootstrap values without refitting by default. Optional explicit refits remain offline and write only a temporary receipt.

`validation.xml`, `test_receipt.json`, `before_fit_receipt.json`, `implementation_freeze_receipt.json` and the replay receipt document the checks. Final preservation and artifact checksums are recorded separately. Engineering tests validate the implementation, not historical availability or an economic alpha claim.
''')
    report('VERIFICATION_RECEIPT.md',f'''# Main-repository recovery verification

Confirmed root `{ROOT}`. Copied v2 seal:29 present files match,0 mismatches,19 data/snapshot references missing; exact list retained in `initial_recovery_verification.json`. No protected report/source is rewritten to hide the incomplete copy. The valid v1 data supplies a separate frozen study binding.

Eight independent current NSE re-fetches on2026-10-30 returned HTTP200 and identical staged SHA-256. ZIP CRC, exact member/header/date, all128 EQ pilot rows, numerical fields and ISINs reverified. Original data-vintage and first-download dates remain unknown; current re-fetch times are recorded as current retrieval only. Fifteen existing recovery cases pass using an isolated in-memory path adapter; no legacy test source changes. Recovered panel and sources are read from this repository throughout.

Pre-fit preservation verified7,648 files, all33 bound source/specification inputs, the47-event ledger and recorder OFF. The new exploratory protocol is separate from all strict frozen gates.
''')
    report('FINAL_SCIENTIFIC_VERDICT.md',f'''# {r['decision']}

1. **DATA:** Eight current NSE ZIP re-fetches authenticate all128 recovered EQ rows;27,728 complete pilot positions pass raw integrity checks. Primary analytical input has27,675 valid price-return intervals. Evaluation uses723 paired dates and11,438 stock/outcome observations; source and excluded rows are retained.
2. **PROVENANCE:** Strict AX2 remains blocked: original historical versions/availability bounds, complete correction/action/identity/unit scope and completion evidence are missing. Current-download authentication closes source-origin uncertainty for the eight files, not original historical vintage.
3. **PROTOCOL:** Fixed16 survivor-selected retrospective study;15 price features plus exactly one volume surprise; alpha100;190-close warmup;126 training dates;15-name outcomes;20-session horizon; primary assumed lag2; purged annual2021-2023 folds. Protocol/config frozen before eligibility or performance; implementation frozen after37 passing tests and before the first historical fit.
4. **EXECUTION:** Six primary fits plus12 lag-sensitivity fits;0 searches. All-actions sensitivity did not fit because112 training dates in its2021 fold miss the126 requirement. Strict AX2 and prospective models were not trained.
5. **RESULT:** B2 IC={p['B2_IC']:.12f}; V1 IC={p['V1_IC']:.12f}; paired delta={p['paired_delta_IC']:.12f};95% block interval=[{u['CI95'][0]:.12f},{u['CI95'][1]:.12f}]; two-sided p={u['p_two_sided']:.9f}.37 fixed-stride nonoverlap dates. No supported incremental rank information for the tested volume feature.
6. **VALIDITY:** Timing sensitivity changes the small point estimate's sign; every interval includes zero. One positive annual increment out of three, constrained action sensitivity, unversioned retrospective sources and survivor/prior-period exposure preclude a stable positive inference. No economic improvement is established by the stylized spread/cost diagnostics.
7. **PRESERVATION:** Original Ridge, candidates, frozen scientific evidence,47-event genuine ledger, runtime files, approvals and OFF/paused state remain unchanged; see final preservation receipt. No orders, accounts, genuine signals or outcomes were created.
8. **NEXT SCIENTIFIC STEP:** Before further volume-feature search, build a broader historically defined universe with versioned raw releases and dated action/unit records, then preregister the same simple comparison on an independently unexamined period. This result alone gives no reason to activate a prospective recorder or deploy V1.

This answers a limited scientific question with a negative/null result. It is not proof that volume is universally uninformative, and it is not alpha or a deployment recommendation.
''')
    # Diagnostic attribution, not a new model or selected alternative hypothesis.
    target=pd.read_parquet(OUT/'primary_outcomes20.parquet')
    ranks=target.rank(axis=1,pct=True)
    attr=[]
    for arm in ('B2','V1'):
        q=pred[pred.model==arm].pivot(index='decision',columns='symbol',values='score').reindex(columns=c['pilot'])
        valid=target.reindex(q.index).notna();pr=q.where(valid).rank(axis=1,pct=True);err=(pr-ranks.reindex(q.index)).abs().where(valid)
        attr.append(err.mean().rename(arm))
    attribution=pd.concat(attr,axis=1);attribution['V1_minus_B2_mean_abs_rank_error']=attribution.V1-attribution.B2
    frame(OUT/'primary/per_symbol_rank_error_diagnostic.csv',attribution.rename_axis('symbol').reset_index())
    mm=masks(pd.read_csv(SOURCE),events,c,'all_actions');pp=matrices(mm,c,2)
    train,_,dates,ends=fold_masks(pp,2021)
    idx=pp['target'].index;datecount=pd.Series(train.reshape(pp['target'].shape).sum(axis=1),index=idx)
    ex=pd.DataFrame(dict(session=idx,training_labels=datecount.to_numpy(),complete_outcome_names=pp['target'].count(axis=1).to_numpy(),past_eligible_names=pp['eligible'].sum(axis=1).to_numpy(),label_end=pp['label_end'].to_numpy()))
    ex=ex[ex.session<pd.Timestamp('2019-01-01')]
    frame(OUT/'all_actions_training_date_exclusions.csv',ex)
    featurewindow=dict(ret1='1',ret5='5',momentum20='20 complete',logsum60='60,min50',vol20='20,min15',vol60='60,min50',downside20='20,min15',beta60='60,min50',relative20='20 complete',momentum_rank='20 complete cross-section',volatility_rank='60,min50 cross-section',market20='20 complete market',market_vol20='20 complete market',breadth='current past observation cross-section',dispersion='current past observation cross-section',volume_surprise20='21 actual compatible slots')
    frame(OUT/'feature_availability_contract.csv',pd.DataFrame([dict(feature=f,window=window,latest_observation='decision d-2',cutoff='09:00 Asia/Kolkata on d',availability_status='ASSUMED_LAG_NOT_PROVEN_HISTORICAL_BOUND',missing_policy='Training median+indicator for baseline only;volume ineligible if incomplete',action_policy='Raw price return;structural/identity/quality intervals censored') for f,window in featurewindow.items()]))
    save(OUT/'environment_receipt.json',dict(recorded_at_utc=now(),python=sys.version,platform=platform.platform(),
        packages={k:importlib.metadata.version(k) for k in ['numpy','pandas','scipy','scikit-learn','pyarrow','pytest','matplotlib']},
        thread_environment={k:os.environ.get(k) for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']},
        credentials_read=False,external_downloads_used_in_fit=False))
    report('REPRODUCE.md',f'''# Reproduction and checkpoints

Run from `{ROOT}` with its existing `.venv/bin/python -B`. All paths resolve here. No hidden account state or credentials are used. Existing artifacts are exclusive/immutable: do not rerun a producer against occupied outputs.

Completed execution sequence:

```bash
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/freeze.py
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/study.py prepare
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_x_exploratory_b2_v1/v1/test_study.py --basetemp=/tmp/rama_x_exploratory_b2_v1_v1 --junitxml=outputs/rama_x_exploratory_b2_v1/v1/validation.xml
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/preflight.py
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/study.py run
```

To verify all frozen projections, paired IC and seeded bootstrap outputs **without refitting or modifying results**:

```bash
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/reproduce.py
```

Optional `--refit` repeats the same18 fixed historical fits and compares saved coefficients. Its receipt goes to a new `/tmp/rama_x_exploratory_reproduce_*` directory; no protected file changes. It is not needed for routine review. The default replay was run for this handoff. Source/config drift raises an error before computation. Frozen inputs, precise source URLs and current response bytes are supplied in the manifests/evidence directory, with original vintage left unknown. The initial preservation baseline, source re-fetch and protocol/config freeze are retained checkpoints; do not recreate or overwrite them on interruption.

Environment and package versions are in `environment_receipt.json`. `completion_receipt.json` binds every delivered artifact. It grants no RAMA-Rank scientific or operational approval.
''')
    # Standalone scientific export: no interactive UI or architectural changes.
    os.environ.setdefault('MPLCONFIGDIR','/tmp/rama_x_exploratory_matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,3.7))
    names=['primary','lag1','lag5'];means=[r['scenarios'][n]['paired_delta_IC'] for n in names]
    lows=[r['scenarios'][n]['uncertainty']['CI95'][0] for n in names];highs=[r['scenarios'][n]['uncertainty']['CI95'][1] for n in names]
    axes[0].errorbar(means,np.arange(3),xerr=[np.array(means)-lows,np.array(highs)-means],fmt='o',capsize=4,color='#285b75')
    axes[0].axvline(0,color='black',linewidth=.8);axes[0].set_yticks(np.arange(3),['Primary lag2','Lag1 sensitivity','Lag5 sensitivity']);axes[0].set_xlabel('Paired delta rank IC, 95% block interval');axes[0].invert_yaxis()
    ii=ic.dropna(subset=['delta_ic']);axes[1].plot(pd.to_datetime(ii.decision),ii.delta_ic.expanding().mean(),color='#285b75')
    axes[1].axhline(0,color='black',linewidth=.8);axes[1].set_ylabel('Cumulative mean paired delta IC');axes[1].tick_params(axis='x',rotation=25)
    fig.suptitle('No supported incremental volume signal — retrospective fixed16 study');fig.tight_layout()
    fig.savefig(OUT/'B2_V1_comparison.png',dpi=180);fig.savefig(OUT/'B2_V1_comparison.svg');plt.close(fig)
    print(json.dumps(dict(reports_written=True,decision=r['decision'],primary_predictions=int(pred.score.notna().sum()),tests=37),indent=2))


if __name__=='__main__':main()
