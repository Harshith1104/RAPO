"""One-shot AX1 reports and closed-file seal;no market fitting or activation."""
import importlib.metadata
import platform
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
from .integrity import ROOT,OUT,read,digest,canonical,write_json,write_frame,preservation
from .run import validate_spec


def test_results(path):
    counts=dict(passed=0,failed=0,skipped=0,xfail=0);cases=[]
    for c in ET.parse(path).iter('testcase'):
        failure,error,skip=c.find('failure'),c.find('error'),c.find('skipped')
        state='failed' if failure is not None or error is not None else 'xfail' if skip is not None and skip.get('type')=='pytest.xfail' else 'skipped' if skip is not None else 'passed'
        counts[state]+=1;cases.append(dict(id=c.get('classname')+'::'+c.get('name'),state=state))
    return dict(counts=counts,cases=cases)


def prose(text):
    rows=[];fenced=False
    for row in text.strip().splitlines():
        if row.startswith('```'):fenced=not fenced
        if not fenced and not row.startswith('```'):
            parts=row.split('`')
            for i in range(0,len(parts),2):
                parts[i]=re.sub(r'(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])',' ',parts[i])
                parts[i]=re.sub(r'([,;])(?=\S)',r'\1 ',parts[i])
            row='`'.join(parts)
        rows.append(row)
    return '\n'.join(rows)


def report(name,title,body):
    path=OUT/name
    with path.open('x') as f:f.write('# '+title+'\n\n'+prose(body)+'\n')


def publish():
    spec=validate_spec();audit=read(OUT/'data_audit.json');run=read(OUT/'execution_receipt.json')
    tests=test_results(OUT/'research_regression_verified.xml');own=[c for c in tests['cases'] if c['id'].startswith('tests.test_rama_x_ax1::')]
    assert tests['counts']==dict(passed=181,failed=0,skipped=0,xfail=0) and len(own)==54
    integrity=preservation();archive=read(OUT/'archived_result_reproduction.json')
    per=pd.read_csv(OUT/'per_asset.csv');official=pd.read_csv(OUT/'official_volume_checks.csv');registry=read(OUT/'experiment_registry.json')
    assert run['market_model_fits']==run['new_market_forecasts']==run['qualified_OOS_dates']==0
    assert len(pd.read_parquet(OUT/'AX1_NEW_predictions.parquet'))==0
    assert len(official)==10 and official.volume_exact_match.all() and official.isin_match.all()
    write_json(OUT/'preservation_receipt.json',integrity)
    write_json(OUT/'validation_receipt.json',dict(final=tests,new_AX1_cases=len(own),existing_research_cases=len(tests['cases'])-len(own),
        intentionally_deselected=1,deselected_case='research/rama_x/tests/test_rama.py::test_research_api_is_readonly_and_account_isolated',
        reason='AX1research/numerical scope;no application/account initialization or order route exercised',
        full_python='NOT_RUN:application/account/order tests outside explicit no-order AX1scope;prior16failure B496status remains preserved,not declared green',
        cpp='NOT_RERUN:no engine code changes;order-matching tests not part of AX1research scope',
        frontend_browser='NOT_RUN:no UI/API changes',warnings='One existing Starlette/httpx TestClient import deprecation;not suppressed',
        synthetic_fits_only=True,historical_fits=0))
    files=list((ROOT/'research/rama_x_ax1').glob('*.py'))+[ROOT/'tests/test_rama_x_ax1.py']
    write_json(OUT/'implementation_manifest.json',dict(protocol_hash=canonical(spec),
        source_hashes={str(p.relative_to(ROOT)):digest(p) for p in files},
        environment=dict(python=platform.python_version(),**{n:importlib.metadata.version(n) for n in ['numpy','pandas','scipy','scikit-learn','xgboost-cpu','hmmlearn']}),
        changed_prior_source_files=[],market_model_artifacts=[],version='AX1_ENGINEERING_V1'))
    requests=[]
    for date in audit['missing_sessions']:
        filename='cm'+pd.Timestamp(date).strftime('%d%b%Y').upper()+'bhav.csv.zip'
        requests.append(dict(session=date,expected_legacy_filename=filename,local_file_present=(ROOT/filename).exists(),
            required_symbols=40,source_page='https://www.nseindia.com/all-reports#cr_equity_archives',
            instructions='Official CM Equity archive for this session;verifyactual member/date/series/ISIN/OHLCV/hash;no assumed success or usage rights',
            purpose='Fill320raw quote/volume gaps;does not by itself establish source vintage or sector membership'))
    write_frame(OUT/'missing_original_sessions_request.csv',pd.DataFrame(requests))
    source_review=[dict(url='https://www.nseindia.com/static/products-services/industry-classification',
        inspected_on='2026-10-27',scope='Official four-level classification structure/reference route;no dated company-assignment history acquired',
        dataset_or_rights_grant=False,payload_saved=False),
        dict(url='https://www.nseindia.com/all-reports',inspected_on='2026-10-27',
        scope='Official current/historical report route;legacy CMCSVdiscontinued July8,2024in favor ofUDiFF;existing2023files parsed using legacy schema',
        dataset_or_rights_grant=False,payload_saved=False)]
    write_json(OUT/'official_source_reference_review.json',source_review)
    source_keys=['src/hmm_model.py','src/phase6.py','research/nse_mvo_stability/optimizer.py','research/rama_x/model.py',
        'research/rama_rank/core.py','research/nse_direct_a35/data.py','research/b4/pilot.py']
    write_json(OUT/'reuse_source_map.json',{name:dict(sha256=digest(ROOT/name),modified=False) for name in source_keys})
    final=dict(schema_version='AX1_FINAL_GATE_V1',decision='INCONCLUSIVE',execution_status='BLOCKED_REQUIRED_DATA',
        recorder='OFF',paused=True,registered_RAMA_Rank_changed=False,safety='B496_FAIL_UNREPAIRED',
        genuine_predictions=0,genuine_outcomes=0,market_model_fits=0,executed_market_configurations=0,new_market_forecasts=0,
        out_of_sample_dates=0,primary_rank_IC=None,paired_incremental_IC=None,uncertainty=None,net_cost_sensitivity=None,
        best_candidate=None,model_promotion=False,prospective_activation=False,
        measured=dict(raw_rows=audit['raw_rows'],screened_returns=audit['screened_return_observations'],
            missing_raw_rows=audit['missing_raw_records'],structural_volume_windows=int(per.structural_volume_windows.sum()),official_sample_volume_matches=10),
        qualified=dict(price_rows=0,volume_rows=0,sector_rows=0),tests=tests['counts'],
        next_experiment='AX2qualified-volume-only ablation versus matched B2on a source-qualified fixed16pilot;no fit until availability/action/unit evidence is supported;C1/C2still require dated sectors')
    write_json(OUT/'final_gate_decision.json',final)
    report('AX1_ARCHITECTURE_AND_REUSE.md','AX1 — Existing systems and isolated reuse',f'''
| Component | Actual reusable interface | AX1treatment |
| --- | --- | --- |
| `research/rama_rank/core.py` | Original15features,strict20-session labels | Reused unchanged;AX1adds declared190-prior-close warmup and input qualification |
| Frozen Ridge JSON/runtime manifest | Coefficients,imputation,scales and empty indicator projection | Read-only numerical inference interface;no fit;no real-input inference executed |
| `research/nse_direct_a35/data.py` | Hash-bound `FreeSourceStore`,screened prices/actions | Reused for actual retrospective inventory;existing lower-trust capability preserved |
| `research/rama_x/model.py` | Residual experts and reliability design | Inspected;in-sample error calibration/penalized intercept are not reused in new reliability utility |
| `research/b4/pilot.py` | Training-cutoff HMM/scaler and causal filtering design | Reusable research reference;AX1tests a small forward filter and no historical HMMfit |
| `src/hmm_model.py`,`src/phase6.py` | Original HMM,Markowitz/hybrid architecture | Preserved;generic fitted full-sequence state outputs are not automatically accepted as causal features |
| `research/nse_mvo_stability/optimizer.py` | Unit-checked constrained allocation | Preserved;not run on historical AX1data before predictive gate |
| B49/5/6recorders | Unapproved prospective machinery | No execution dependency;read controls and hashes only;no recorder calls |

New workspace is only `research/rama_x_ax1/`,one isolated test module and this output namespace. No second app,website,account service or replacement recorder was built. The useful delivered components are gates,feature blocks,training/OOF/error-proof helpers,filtering,paired statistics,cost arithmetic and measured data diagnostics. This is not a claim of a fully exercised historical training orchestration with qualified inputs. All market fits are blocked before estimator construction.
''')
    report('AX1_DATA_INVENTORY.md','AX1 — Point-in-time data inventory and measured coverage',f'''
| Dataset/use | Class | Measured status |
| --- | --- | --- |
| Strict AX1PITforecast observations | A—verified and usable | **0**currently qualified;this does not say all underlying prices are false |
| Existing screened price returns | B—verified but limited | {audit['screened_return_observations']}observations,40stocks,1733canonical sessions;hash-screened retrospective exploratory scope |
| Actual supplied OHLCV | B—verified but limited | 69000rows/1725sessions;positive integer volume in all69000rows;no inferred substitutes |
| Whole historical availability/action/identity/basis support | C—incomplete or ambiguous | Native data has no publication/observation timestamp fields;475action records for40stocks are retrospective and lack publication timestamps |
| Historical sector assignments | D—unavailable in repository | No dated sector/industry/constituent file found;no current labels backfilled |
| Two original2023NSEarchives | B—limited corroboration | 10/10pilot volume andISINsamples match exactly;not a full rolling-volume/vintage certificate |

There are69320expected symbol/session quote slots,69000actual rows and320missing raw records over8entire sessions. `per_asset.csv`measures every stock;`required_observations.parquet`lists the exact69320symbol/date requirements and which320lackraw bars. Raw prices have no duplicate symbol/date/series keys. Existing screening/action/gap flags are preserved;no forward filling or adjustment inversion. The actual structural normalization coverage is **{int(per.structural_volume_windows.sum())}volume windows**,not that many qualified features. No volume model/feature experiment was executed on those windows.

Source receipt and all22original data-file hashes are verified through the existing loader. Prior publisher permission review records private educational exploratory use;underlying exchange redistribution/commercial authority remains unresolved. A public link does not establish usage rights. Original acquisition/first observation in2026is never reassigned to2017–2023publication time.

The AX1gate does not require B49approval or a new VERIFIED_ANALYTICAL_RETURNcertificate. It requires support for the temporal/action/unit assumptions of the proposed calculation. An archived observation or documented conservative availability upper bound could support a timestamp;an unauthenticated original-download time is not demanded for its own sake. This repository presently supplies neither such historical bounds nor dated sector mapping for these experiments. Old FREE_SOURCE_EXPLORATORY_RETURNpermissions remain intact for retrospective diagnostics and archived result checks.
''')
    report('AX1_UNIVERSE_AND_TEMPORAL_LIMITS.md','AX1 — Universe and evaluation limitations','''
Potential universe is the exact earlier40-stock survivor-selected cohort. Do not present it as an unbiased historical listing/constituent universe. The prior36-stock RAMA-Rank experiment excludes BAJFINANCE,DRREDDY,KOTAKBANK,NESTLEIND for unresolved historical/current identity chains. AX1declares the same explicit exclusions;the raw40-stock inventory still reports all names and does not suppress failures. Historical price-row ISINs are preserved without relinking using today's master.

The pinned exploratory panel covers2017–2023. AX1v1intentionally limits itself to that existing panel. 2024–2025remain exposed;their exclusion here is a bounded-scope choice,not a claim they could become a pristine holdout. Pre-freeze2026history/current previews are also not automatically fresh validation. Source-vintage,action/publication and sector-history limitations prevent a defensible AX1PITsample;no model-training/evaluation dates are qualified. Existing earlier retrospective analyses are preserved,not retroactively invalidated or upgraded.

B49's registered monthly126-matched-month/180-slot experiment is separate and unchanged. AX1would use daily research diagnostics with dependence controls,not replace that protocol or relabel stock-day counts as independent months. Future qualified AX1evidence would still be exploratory and would require separately frozen fresh observations for confirmation.
''')
    report('AX1_FROZEN_PROTOCOL_AND_REGISTRY.md','AX1 — Frozen specification and hypothesis registry',f'''
Canonical protocol hash: `{canonical(spec)}`. Exact file/registry hashes are in `protocol_freeze_receipt.json`. The specification was written before any market fitting;market fit count remains0. The immutable registry contains **{len(registry['entries'])}declared entries** including fixed signals/reference,B2/C1/volume-only/C2/conditionalC3andR0–R3. All have BLOCKEDexecution and INCONCLUSIVEscientific dispositions;none is a negative predictive result or an executed trial. B1is an existing fitted artifact,not a newly untrained model;AX1did not invoke its real-input prediction method.

No feature/tuning budget was expanded after outcome inspection. Primary question remains sector-relative Ridge plus actual volume surprises. Registered ablations isolate baseline,sector-only,volume-only andboth. Ridge alpha100is fixed,not selected by these data. One shallow nonlinear configuration is conditional;its50prescheduled nonoverlapping-date requirement cannot be met by only a roughly3-year20-session evaluation grid,so it remains disabled without a new version/period. Thresholds are declared research heuristics,not externally proven optimal values.

There are five declared primary incremental comparisons with Holm correction. Unexecuted hypotheses have null results,not invented p-values or scores. A new dataset/correction or material methodological change requires a new immutable version;existing files refuse overwrite. This is an AX1local research specification,not a B49registration or approval.
''')
    report('AX1_FEATURES_AND_CUTOFF_PROOFS.md','AX1 — Feature definitions and cutoff proofs','''
All features are stamped at information session s and shifted to decision t=s+1. Calendar completeness,observed availability and supported historical source intervals must qualify before model construction. `available_before`requires an aware completed-session bound≤availability<decision;missing/naive/future timestamps reject. Dates alone are not timestamps. Exact historical special-session completion support cannot be invented from a current ordinary-session clock.

Sector momentum20is stock compound20-return minus the mean compound20-return of other qualified same-sector names. Sector reversal3is the negative analogous3-session difference. Strength divides the20-relative feature by own20-session volatility. At least3other peers are required. Effective-dated sector assignments must have been available at the cutoff,source-bound and unambiguous. No present-day classification,company-name guess or market fallback supplies missing sectors.

Volume surprise at s is log(actual volume_s) minus the median log volume over s−20…s−1. The current value is excluded from its own baseline. All21slots must contain actual positive integer volumes with explicit boolean unit/identity/action compatibility. An action/unit break or missing source resets the normalization span;string/integer truthiness cannot authorize a window. Interaction is surprise times the last completed-session price return. No turnover/price-derived substitute volume,global normalization or future filling is used.

Pure feature functions are tested on synthetic panels. AX1historical feature experiments were not executed:current evidence fails before these functions feed a real-data model. Structural-window counts are data-quality diagnostics only.
''')
    report('AX1_MODEL_CONFIGURATIONS_AND_CHRONOLOGY.md','AX1 — Exact models and training chronology','''
`research_protocol.json/models`is authoritative. B0contains complete20-session momentum and ordinary3-session reversal. B1uses the unchanged frozen2023artifact and original15feature definition;`frozen_predict`does no fitting. B2is a newly re-estimated Ridge baseline;C1,C_VOLUME_ONLY,C2use the identical alpha100,training-only median/missing indicators,scaler and unpenalized intercept,with only their registered feature blocks changed. These models are distinct from B1. C3is fixed shallow histogram boosting,depth2/100iterations/leaf50/rate.05/L2=10/seed49,and is not enabled by the available qualified sample.

For evaluation year y,train through y−3,validation y−2,calibration y−1;freeze for y. No tuning uses the final year. Each training label must end strictly before the next boundary. There are at least126distinct eligible training dates;stock rows cannot substitute. AX1also enforces190prior close slots and126valid returns. Validation found and corrected a new-workspace warmup mismatch in the reused builder before any market fit;the original module remains unchanged.

OOFexpert predictions use21-session chronological blocks and only completed earlier labels. Their per-row training-end proof travels with the predictions. Reliability error fitting rejects plain unproven arrays,in-sample/future proofs and fewer than126distinct completed OOFerror dates. The same intercept treatment applies to HMM/non-HMM arms. An initial numerical minimum was aligned to the frozen126-date requirement before final validation;no historical results or specification were retuned.

**Models actually trained on market data:0. HMMfits on market data:0. Executed market configurations:0.** Synthetic unit-test Ridge/XGBoost fits exercise code only and do not count as historical evidence. No market model artifact was exported. Source/version pins are in `implementation_manifest.json`.
''')
    report('AX1_BASELINE_AND_PREDICTION_RESULTS.md','AX1 — Actual baseline evidence and prediction status',f'''
AX1new market forecasts: **0**. Qualified out-of-sample decision dates: **0**. `AX1_NEW_predictions.parquet`is an explicitly empty schema-bearing table,not a zero-forecast strategy. No primary candidate/reference ICcomparison was executed.

Read-only reproduction of104250already-saved B4.3score rows gives mean Ridge IC **{archive['mean_rank_IC']['ridge']:.16f}**,XGBoost **{archive['mean_rank_IC']['xgb']:.16f}**,reversal **{archive['mean_rank_IC']['reversal']:.16f}**. The first two match the forensic audit to numerical precision. This verifies old reporting/math only. It does not establish Ridge significance,independent data vintage,tradable alpha or a new AX1result. `archived_date_IC.csv`is explicitly an archival check.

The old saved Ridge predictions use year-specific fold coefficients,whereas B1is one frozen2023artifact. They are **NOT COMPARABLE AS IDENTICAL MODELS** and old ICis not substituted for B1's unexecuted AX1score. Old RAMA-X uses one-session beta-residual labels and40names;old RAMA-Rank uses20-session price labels and36names. Their reported metrics cannot be directly merged. `comparison_bridge.json`records all differences. Existing HMMnegative findings and uncertain Ridge superiority remain intact.
''')
    report('AX1_PAIRED_IC_AND_UNCERTAINTY.md','AX1 — Paired statistics and current uncertainty','''
New primary rank IC:null. Paired incremental IC:null. Confidence interval:null. Significance:null. There are no qualified new evaluation dates,and null is not failure/success evidence about a signal.

Implemented evaluator requires aligned prediction universes and target grids. Missing challenger predictions cannot select a favorable scoring basket;infinite scores/labels reject;datewise Spearman requires at least15matched finite names. Unscorable dates remain missing. The paired moving-block procedure preserves scheduled NaNcalendar gaps,uses2000resamples/63session blocks/seed49,and never counts pooled stock rows as independent evidence. Every20th scheduled date is selected before label availability for a separate nonoverlap count. The63-session dependence choice is a declared heuristic with residual uncertainty,not a universal optimum.

Holm correction applies to the five declared incremental questions. Further benchmark comparisons remain explicitly secondary and all prior research exposure must be disclosed. Synthetic tests demonstrate deterministic arithmetic and failure handling only;they do not calibrate real market false-positive rates or prove investment success.
''')
    report('AX1_VOLUME_AND_SECTOR_ABLATIONS.md','AX1 — Feature-block ablations',f'''
| Registered arm | Information relative to B2 | Market execution |
| --- | --- | --- |
| B2 | Original15features,matched refit | BLOCKED—PIT/action/identity/basis support |
| C1 | Add3dated-sector-relative features | BLOCKED—above plus historical sector mapping |
| C_VOLUME_ONLY | Add2actual-volume features | BLOCKED—above plus availability/unit continuity |
| C2 | Both blocks | BLOCKED—both dependencies |

There are **{int(per.structural_volume_windows.sum())}structural volume windows** and10/10exact official sample matches. Neither establishes the required historical rolling-window availability or adjustment/identity chain. No volume predictor was fit and no volume-block ICwas generated. No sector relative predictor was fit. No proxy clusters,current sector labels or additional feature families were introduced after discovering the gap. All failed qualification entries remain in the registry as INCONCLUSIVE/BLOCKED,not silently omitted.
''')
    report('AX1_RAMA_X_REGIME_AND_RELIABILITY.md','AX1 — Secondary regime/reliability component','''
R0/R1/R2/R3historical experiments: **NOT RUN**. The primary qualified baselines are unavailable. The old HMM's failure to establish incremental value is preserved;the new components do not rescue it by relabeling old outcomes.

Implemented/tested: chronological OOFprediction proofs,held-out expert error calibration,unpenalized intercepts,conventional-control expert interactions,stock-varying filtered-state expert interactions,validated probability dimensions and a two-state diagonal Gaussian causal forward filter. Missing emissions are marginalized and future observations do not affect earlier probabilities. Smoothed-state inputs are refused at the interaction interface. A common positive gate is tested to preserve cross-sectional ordering;clipping ties are not counted as an alpha mechanism.

AX1R-arms deliberately share the primary20-session rank target for matched comparisons;they are not claimed to replicate the old one-session residual-label experiment. R2must beat R1's conventional volatility/trend interactions;R3must add held-out-error information over the same baseline. No historical HMMparameters,scaler,state mass,convergence diagnostics or regime-specific performance are exported because no fit was permitted. A full historical HMMtraining/refit run remains unexecuted,not implicitly validated by a pure filter unit test.
''')
    report('AX1_ECONOMIC_AND_RISK_EVALUATION.md','AX1 — Economic evaluation boundary','''
Gross/net portfolio returns,CAGR,Sharpe,drawdown,slippage-adjusted utility and executed turnover are **UNAVAILABLE**. No credible new predictive comparison or execution/unit/cost chain exists. No hypothetical historical allocation path,Markowitz run,broker order or paper-account order was generated by AX1.

The cost helper is scenario arithmetic only:cost fraction=total actually traded stock-notional fraction×(fee+halfspread+slippage basis points)/10000. Buy/sell notional is already included once;cash is not another charged security leg. Synthetic arithmetic tests use hypothetical numbers,not current/historical NSEtariffs. Financial viability must later include appropriate dated charges,liquidity/capacity and fill evidence.

The original9%-per-name plus10%-cash convention remains attached to the frozen methodology. Existing robust-MVOcode is preserved and its old negative/conditional findings remain. Numerical constraints or lower ex-ante variance cannot manufacture predictive information. Risk/allocation research is secondary to qualified forecasts.
''')
    report('AX1_SELECTION_AND_EXPOSED_PERIOD_LIMITS.md','AX1 — Multiple testing and exposed history','''
There is no untouched historical final validation period in this package. 2021–2023are development/exposed research evidence;2024–2025were previously examined and are not a pristine holdout. The frozen Ridge model/choice itself reflects earlier selection history. An exactly reproduced old ICcannot erase this exposure.

The new registry records every declared arm and null result. No model was trained on historical data,so no incremental-value p-value or winner was selected. A later qualified run must keep the fixed family,chronological purge and all outcomes,report paired uncertainty and account for the broader research history beyond local Holm correction. It may be entirely negative. Fresh confirmation would require a separately frozen future observation plan with actual qualified timestamps;AX1does not authorize recording or alter the B49monthly stopping rule.
''')
    report('AX1_TEST_AND_PRESERVATION_REPORT.md','AX1 — Executed tests and preservation',f'''
Final research-only regression: **181passed,0failed,0ordinary skips,0xfail,1explicitly deselected**. It comprises **54new AX1cases and127existing research/data/numerical cases**. The deselected test initializes an application/account API;the new mission forbids account/order execution. Full application/order suites,C++matching-order tests and browser/frontend checks were not run or claimed. No existing test was deleted,weakened or rewritten. The prior B4.9.6full suite remains FAIL;this scoped passing suite does not make the project globally green.

First54case predecessor had49passes before additional boolean-volume/warmup tests. Two broader intermediate runs had180passes before the added190-slot guard case. Logs/XMLremain separate;counts are not pooled into unique-case totals. Final tests cover availability/completion/timezones,source correction hashes,dated sectors,volume units/rolling windows,190/126minimums,overlap purge,training-only preprocessing,OOFproofs,frozen inference,matching,filtering,regime probabilities,feature ablations,statistics,cost arithmetic and namespace/preservation. One existing Starlette/httpx import deprecation remains;no warning suppression or dependency change.

After all work:**{integrity['protected']['matched']}/{integrity['protected']['total']}protected prior files and{integrity['runtime']['matched']}/{integrity['runtime']['total']}runtime files unchanged**. B495/B496seals reverify and all protected previous seals/research/models/registrations/receipts remain byte-identical. Genuine47-event chain/head `{integrity['ledger']['head']}`unchanged;0predictions/0outcomes;real controls OFF/paused/null approvals. `.env`metadata only;contents not read/hashed by AX1. No Git cleanliness claim.

Reproduce tests with the six paths and explicit `-k`selection in `research_regression_verified.log`'s command record described by `validation_receipt.json`;the exact command is in `REPRODUCE.md`. One-shot writers refuse overwrite;never rerun old archived experiment generators or edit occupied outputs. Source/environment pins and the final completion seal support numerical reproduction,not independent market-data certification.
''')
    backlog=read(OUT/'rama_rank_stabilization_backlog.json')['items']
    table='\n'.join('| '+q['id']+' | '+q['severity']+' | '+q['defect']+' |' for q in backlog)
    report('AX1_RAMA_RANK_STABILIZATION_BACKLOG.md','AX1 — Bounded RAMA-Rank stabilization backlog',f'''
| Preserved finding | Severity | Defect |
| --- | --- | --- |
{table}

All remain OPEN/UNREPAIRED in the sealed candidate6implementation. Exact original reproductions,affected call paths,consequences,minimal potential repair,acceptance criteria and dependencies are preserved in `rama_rank_stabilization_backlog.json`. No B4.9.7was launched,no production code patched,and no new giant safety audit performed. Evidence comes from the preserved B4.9.6findings,not an assertion that this AX1suite independently re-audited all safety cases.

RAMA-Rank baseline bytes are unchanged. Candidate6is inactive,unregistered and unapproved;recorder OFF and paused;genuine predictions/outcomes0;November2operation remains blocked. AX1data/mathematical gates do not consult B49approval as a precondition to research;the work is blocked by its own input evidence. Later stabilization is a separate authorization/release decision.
''')
    report('AX1_FINAL_RESEARCH_VERDICT.md','AX1 — INCONCLUSIVE;required data blocks market experiments',f'''
**Decision: INCONCLUSIVE / BLOCKED_REQUIRED_DATA.** No new predictive or economic advantage is established. No candidate is promoted. This is a completed bounded data audit,archival reproduction and tested research-component delivery,not successful completion of the proposed historical alpha experiment.

Measured real-data work:69000raw OHLCVrows;67336screened lower-trust returns;1733canonical sessions;320missing quote/volume records across8sessions;{int(per.structural_volume_windows.sum())}structural volume windows;10/10official sample volume/identity matches. Old Ridge/XGBoost mean ICs reproduce exactly. Qualified AX1PITprice/volume/sector observations:0/0/0. Models fit on historical data:0;executed market configurations:0;new forecasts:0;OOSdates:0;primary/paired IC,CI,p-values andnet-cost sensitivity:null. No best candidate can be selected. Unit synthetic fits are numerical tests only.

The existing retrospective exploratory capability is not revoked or upgraded. It does not supply the missing historical availability,basis/action/identity scope or dated sectors required for these new feature experiments. Official sample agreement alone cannot qualify thousands of rolling windows. The source-vintage gap is separate from B49's approval failure.

**One highest-value AX2experiment:**after a source-qualified fixed16pilot is actually available,test the already-declared volume-only block against matched B2with the same20-session target,training algorithm,dates and uncertainty procedure. This isolates one obtainable information block while C1/C2remain blocked by dated sectors. It is conditional,not automatically launched. `AX1_REQUIRED_DATA_AND_NEXT_EXPERIMENT.md`and the exact symbol/date grid give the missing evidence. There is no reason to spend a new HMMor nonlinear search budget before that gate passes.

RAMA-Rank unchanged,recorder OFF/paused,B4.9.6FAILand five blockers preserved,candidate6unregistered/unapproved,genuine0/0. Protected{integrity['protected']['matched']}/{integrity['protected']['total']}and runtime{integrity['runtime']['matched']}/{integrity['runtime']['total']}unchanged;181research tests passed. No automatic model promotion,protocol approval,prospective activation or account trading. Stop after AX1.
''')
    report('AX1_REQUIRED_DATA_AND_NEXT_EXPERIMENT.md','AX1 — Exact missing evidence and conditional AX2',f'''
Exact69320symbol/session requirements are in `required_observations.parquet`;all69000existing quote rows lack an accepted historical availability bound and dated sector assignment in this package,and320raw rows are absent. `per_asset.csv`gives each original name's count/identity issue/volume-window coverage. The8missing whole sessions are **{', '.join(audit['missing_sessions'])}**;`missing_original_sessions_request.csv`gives their expected filenames,local presence and official browser procedure. Verify actual ZIPmembers,trading dates,EQseries,ISIN,OHLCVand SHA-256;do not claim acquisition from a URL or filename.

Required additions:source-bound actual or conservatively bounded historical availability/revision evidence for price/volume;effective security identities and unit continuity;complete relevant corporate-action scope with announcement/publication timing;historical ordinary/special session completion support;and dated per-security sector assignments with taxonomy version,effective interval,publication/availability and source rights. Current-only classifications are inadequate. The existing2026interval review cannot be stretched into2017–2023evidence. New downloads today do not automatically prove historical vintages.

Official routes were inspected,not downloaded or purchased:[NSE industry classification](https://www.nseindia.com/static/products-services/industry-classification)provides classification structure/reference information,not a dataset obtained here with historical company assignments;[NSE All Reports](https://www.nseindia.com/all-reports)provides current/historical CMreport access. These links grant no research/redistribution licence by themselves. Archive availability,lawful use and source context must be verified for actual approved files. No inaccessible endpoints were retried,no credentials requested,no email/subscription/purchase made.

For AX2use the predefined16-stock secondary cohort as a clearly limited pilot,not a newly optimized universe. Supply enough consecutive qualified history for190warmup closes,126completed training decisions,purge and20-session evaluation labels. Even one first forecast needs at least355consecutive session closes under that simple schedule,and action/gap masks may require more;a10–20session download cannot unblock training. A meaningful paired126-date evaluation needs substantially more. Required original2017–2023date grid is supplied rather than an invented calendar. Freeze a new data-bound version before fitting.

The conditional single experiment is C_VOLUME_ONLYversus B2,with matched data/labels/algorithm and no further tuning. C1/C2need dated sector evidence before their primary question can be answered. If this evidence remains unavailable,the proper result stays blocked;no new data purchase,collection,fit or AX2run is authorized by this report.
''')
    report('REPRODUCE.md','AX1 — Reproduction and scope','''
Use the existing environment,no dependency upgrade needed:
```sh
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pytest -q tests/test_rama_x_ax1.py research/rama_rank/tests/test_rank.py research/rama_x/tests/test_rama.py research/nse_direct_a35/tests/test_direct.py research/nse_mvo_stability/tests/test_optimizer.py research/nse_exploratory_a352/tests/test_exploratory.py -k 'not research_api_is_readonly_and_account_isolated'
.venv/bin/python -m research.rama_x_ax1.report verify
```

The first command runs isolated synthetic/data/research tests and reads hash-bound existing data;no order tests are selected. The second checks the completed package and old protected state read-only. To inspect qualification in memory,use `research.rama_x_ax1.qualification.inspect_data`;it does not fit or acquire data. Archived metric reproduction is also read-only. Do not rerun `integrity`,`protocol`,`run`or publication writers into this occupied output namespace;they are intentionally one-shot. A distinct reviewed output version is required for changed inputs/experiments. Never redirect a new run over sealed logs or old results.

No market-trained model is supplied because qualification failed. Numerical test fits are recreated from deterministic synthetic seeds. There are no account/recorder/startup commands,automatic tasks or activation instructions in AX1.
''')


def seal():
    validate_spec();p=preservation();final=read(OUT/'final_gate_decision.json')
    assert final['decision']=='INCONCLUSIVE' and final['market_model_fits']==0
    paths=[q for q in OUT.rglob('*') if q.is_file() and '__pycache__' not in q.parts]
    paths+=list((ROOT/'research/rama_x_ax1').glob('*.py'))+[ROOT/'tests/test_rama_x_ax1.py']
    write_json(OUT/'completion_receipt.json',dict(schema_version='AX1_COMPLETION_V1',recorded_at=datetime.now(timezone.utc).isoformat(),
        decision=final['decision'],execution_status=final['execution_status'],preservation=p,
        sha256={str(q.relative_to(ROOT)):digest(q) for q in sorted(paths)},self_hash_excluded=True,
        no_market_fit=True,no_recorder_calls=True,no_account_or_order_calls=True,no_old_source_changes=True))


def verify():
    receipt=read(OUT/'completion_receipt.json')
    wrong=[p for p,h in receipt['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    if wrong:raise ValueError(wrong)
    validate_spec();p=preservation()
    print(dict(sealed=len(receipt['sha256']),matched=len(receipt['sha256']),protected=p['protected'],runtime=p['runtime'],ledger_unchanged=p['ledger_unchanged'],decision=receipt['decision']))


if __name__=='__main__':
    if sys.argv[1:]==['publish']:publish()
    elif sys.argv[1:]==['seal']:seal()
    elif sys.argv[1:]==['verify']:verify()
    else:raise SystemExit('publish,seal or verify')
