"""B49 versioned handoff and closed-log seal. No activation or data collection."""
import re
from pathlib import Path

from research.nse_data_recovery.controls import digest,json_new,write_new
from research.dividend_b47.checkpoint import compare,metadata
from research.prospective_b45.ledger import Ledger,clock,sha
from research.prospective_b45.operator import DB
from .registry import ROOT,OUT,OLD,SPEC,read,active_protocol


def save(name,text): write_new(OUT/name,text.encode())


def main():
    p=active_protocol();ph=sha(p);processing=sha(p['processing']);b=read(OUT/'before.json')
    full=(OUT/'python_full_v2.log').read_text()
    m=re.search(r'(\d+) failed, (\d+) passed(?:, \d+ warnings?)? in ([\d.]+)s',full)
    if not m: raise ValueError('Full Python suite has not finished')
    failed,passed,seconds=int(m[1]),int(m[2]),float(m[3])
    assert failed==1 and 'test_every_pre_b0_file_preserved' in full and 'AssertionError: .gitignore' in full
    targeted=(OUT/'python_targeted_attempt1.log').read_text();assert '50 passed' in targeted
    cpp=(OUT/'cpp_release_v2.log').read_text();assert len(re.findall(r'\d/5 Test #\d:.*Passed',cpp))==5
    front=(OUT/'frontend_tests.log').read_text();assert 'pass 87' in front and 'fail 0' in front
    build=(OUT/'frontend_build.log').read_text();assert 'built in' in build and 'tsc --noEmit' in build
    regression=dict(python=dict(passed=passed,failed=failed,seconds=seconds,new_targeted_passed=50,
        unexpected_failures=0,known_failure='Pre-B0 .gitignore baseline hash mismatch;secret-ignore protection retained'),
        frontend=dict(passed=87,failed=0,typescript='PASSED',production_build='PASSED',
            changed=False,warnings='Existing Framer Motion use client/module directive warnings'),
        cpp=dict(release_passed=5,failed=0,changed=False),
        browser=dict(executed_this_phase=False,reason='No UI/API/frontend changes;actual Firefox platform acceptance not required or claimed'),
        orchestration_attempt='Initial parallel regression launch had an invalid build working directory;two empty attempt logs retained. Corrected independent launches completed;no result inferred from empty logs.')
    json_new(OUT/'regression_results.json',regression)
    files=compare(b['files']);runtime=compare(b['runtime']);old=compare(read(OLD/'completion_receipt.json')['sha256'])
    assert not files['mismatches'] and not runtime['mismatches'] and not old['mismatches']
    assert metadata()==b['env_metadata']
    events=Ledger.readonly(DB).events();assert events[-1]['record_hash']==b['ledger_head'] and len(events)==b['ledger_events']
    assert not any(e['kind'] in ['PREDICTION','SCORE'] for e in events)
    assert [e for e in events if e['kind']=='MODE'][-1]['payload']['mode']=='OFF'
    assert digest(p['model']['file'])==p['model']['file_sha256']
    runtime_set={str(f.relative_to(ROOT)) for f in (ROOT/'paper_trading/runtime').iterdir() if f.is_file()}
    assert runtime_set==set(b['runtime'])
    preservation=dict(protected=files,runtime=runtime,runtime_file_set_unchanged=True,b48_v3_seal=old,
        env_metadata_unchanged=True,env_contents_not_read=True,model_file_sha256=p['model']['file_sha256'],
        model_artifact_hash=p['model']['artifact_hash'],model_unchanged=True,
        ledger_head=b['ledger_head'],ledger_events=len(events),genuine_predictions=0,genuine_outcomes=0,
        recorder='OFF',genuine_ledger_writes=False,account_writes=False,provider_requests=0,broker_orders=False,
        original_evidence_files_preserved=True,old_protocols_and_seals_preserved=True)
    json_new(OUT/'model_ledger_and_protected_preservation.json',preservation)
    json_new(OUT/'model_processing_registry_v2.json',dict(model=p['model'],processing=p['processing'],
        protocol_hash=ph,processing_hash=processing,registered_protocol_file='registered_protocol_v2.json',
        registry_v1_superseded_not_overwritten=True))
    feature_rows=read(ROOT/'outputs/b4_6/v2/feature_compatibility.json')
    features='\n'.join(f"{i+1}. `{r['name']}` — {r['formula']}" for i,r in enumerate(feature_rows))
    names=', '.join(r['symbol'] for r in p['population'])
    initial=read(OUT/'initial33_reference_snapshot.json')['rows'];eligible=', '.join(r['symbol'] for r in initial)
    cohort=', '.join(p['robustness_cohort'])
    exclusions=[r for r in read(OLD/'forty_stock_evidence_matrix.json') if not r['full_inference_eligibility']]
    exclude_text='\n'.join(f"- {r['symbol']}: {'; '.join(r['blockers'])}" for r in exclusions)
    blockers=[dict(code='NOVEMBER8_SPECIAL_HOURS_NOT_VERIFIED',kind='OFFICIAL_CALENDAR_DEPENDENCY',
        detail='NSE announces November8 Muhurat trading but current primary sources say timing is to follow. Preserve date;do not use synthetic QA18:00–19:00 as official hours.'),
        dict(code='NOVEMBER2_INPUTS_NOT_YET_OBSERVABLE',kind='FUTURE_DECISION_PREFLIGHT',
        detail='November2 requires stable October30 cutoff and refreshed190-close evidence throughOctober30. Existing authentic sources/reviews stopOctober23. No provider requests made.'),
        dict(code='SEPARATE_DESIGN_AND_ACTIVATION_REVIEW_PENDING',kind='OPERATOR_AUTHORIZATION',
        detail='Local protocol hash is registered but not approved by an external/operator reviewer. B49 has no genuine-write/activation entry point;legacy generic ON switch is not B49 authorization.')]
    json_new(OUT/'activation_blockers.json',blockers)
    json_new(OUT/'negative_and_failure_path_cases.json',dict(source='tests/test_protocol_b49.py',cases=50,
        synthetic_only=True,real_reference='Old engineering preview reconstruction only',
        groups=['33/31/36/40 dynamic stock counts','0/1/14 ABSTAIN','Wrong protocol/model/features/processing',
            'Monthly first-session vs daily/catch-up rejection','Unresolved special-session hours',
            'Source/returns/review binding and availability','190 close slots and126 valid returns',
            'Recent event-mask/nonfinite feature exclusion','Committed anchor revisions',
            'Duplicate/concurrent commitment,restart and transaction rollback',
            'Append-only triggers and chain integrity','20 exchange-session maturity and calendar changes',
            'Pending and5-session-deadline censoring','Late evidence and no favorable label rescue',
            'Same-name paired IC and no top10 survivor replacement','Monthly HAC/bootstrap underpowered gate',
            'Genuine namespace rejected,recorder OFF,no trading/account writes']))
    json_new(OUT/'readiness_status.json',dict(verdict='B4_9_READINESS_BLOCKED',
        design='LOCALLY_REGISTERED_REVISION2_NOT_OPERATOR_APPROVED',dry_run_engineering='VALIDATED_IN_ISOLATED_TEST_NAMESPACE',
        operational_activation='BLOCKED',blockers=blockers,protocol_hash=ph,processing_hash=processing,
        candidate_population=40,initial_reference_eligible=33,minimum=15,secondary=16,
        next_planned_decision='2026-11-02',cutoff='2026-10-30',planned20th_session='2026-11-30',
        missing_deadline_planned='2026-12-07',real_calendar_hours_confirmed=False,
        recorder='OFF',genuine_predictions=0,genuine_outcomes=0))

    save('B4_9_PROSPECTIVE_RESEARCH_PROTOCOL.md',f'''# B4.9 prospective research protocol

Experiment: `{p['experiment_id']}`, active **revision 2**. Local design hash: `{ph}`. Registered before any genuine observation; no claim of independent public preregistration or human/operator approval. [Exact machine protocol](registered_protocol_v2.json) and [active registration](active_registration.json) are authoritative; no future engineer should choose favorable interpretations after outcomes.

Question: Does the existing frozen Ridge rank signal have genuinely forward **monthly** cross-sectional predictive value for the next20 NSE-session screened price returns, relative to its fixed20-session momentum comparator? Primary estimand: equal-decision-date mean **Ridge-minus-momentum Spearman IC** on matched valid names. Absolute Ridge IC and the original16-stock subgroup are secondary. No HMM, model fit, strategy selection, net tradable alpha or execution claim.

## Reconciliation with actual frozen research

`research/rama_rank/run.py` generated **daily** score/rank-IC observations; `risk.py` selected first trading sessions for **monthly** Top10 targets. `protocol.json` records first admitted session each month and pre-open/previous-close inputs. B45's generic service permits any session pre-open and has no monthly scheduler. Therefore B49 monthly-only prospective rank IC is an explicit new sampling design, not a claim that B43 historical rank IC was computed only monthly. Missing qualification on the first exchange session means a missed monthly observation, not a discretionary later admitted day. B43 Top10 targets were90%equities/10%cash, not100%equity. These differences must be reviewed at design approval; no historic result is rewritten.

Original trained model, B48 evidence-qualified processing projection and new B49 monthly/dynamic40 design have separate identifiers/hashes. Frozen model remains alpha100;15 features/learned imputation/indicators/scales/coefficients/intercept unchanged. New scope uses all currently eligible original candidates, no cap at15 or33. Historical four-identity exclusions stay in historical artifacts but are not a lifetime ban on prospectively evidence-qualified original members.

## Frozen decision and evaluation contract

- Monthly first actual NSE CM live session, including reviewed special sessions; previous actual session close is the anchor. Generate only after cutoff normal/special end+30minutes, two stable observations/reviews and eventual explicit approval, strictly before the decision session opens. No daily forecasts, next-day catch-up or backfill.
-190 close slots,189 within-window return slots, at least126 valid screened observations. Apply original action-effective and following-return exclusions and quality checks; require current finite features and a coherent cross-section of at least15.
- Outcome: exactly20 exchange sessions after anchor, decision day counted1, endpoint decision+19. All20 screened intervals must be valid per stock. No dividend cash, inverse split factors, synthetic closes or valid-observation horizon extension.
- Compare matched Ridge/momentum ranks with average ties; descending score means higher future return. Alphabetical symbol ascending resolves only deterministic Top10 selection ties. Missing/censored outcomes are reported, never dropped without counts or replaced by favorable survivors.
- One terminal primary analysis after126matched monthly decisions (or180scheduled-month cap). Before that: descriptive evidence only. New monthly2-lag HAC and3-month block bootstrap; gaps retained; no reinterpretation of old40-session settings as40months. Full details in the evaluation plan.
- Material protocol changes create a new immutable hash/experiment; no coefficient refit or retrospective relabeling. Preserve missing/negative evidence and old versions. Pause on tamper, identity/unit/action/calendar conflict or explicit operator request; three consecutive monthly abstentions trigger operational review, not retuning.

Revision1 and its isolated QA remain preserved. Revision2 adds committed-anchor binding, conservative late/censored outcome handling and time-state idempotency safeguards **before approval and before any genuine prediction**. [Active registration](active_registration.json) records supersession; `model_processing_registry.json` is the preserved initial revision, and [registry v2](model_processing_registry_v2.json) is active. This is not a post-outcome amendment.

Historical B44 findings remain: weak/uncertain retrospective evidence, model-selection and survivor/publication-vintage limitations. B48's three official dates are not a full historical price/return certificate. Prospective timing cannot erase historical model-selection bias. No untouched2024–2025 validation is claimed. Formal minimum126monthly dates implies at least10.5years, not six months of daily predictions.

**Status: design locally registered; approval and operational prerequisites outstanding. Recorder OFF.**
''')

    save('B4_9_UNIVERSE_AND_ELIGIBILITY_POLICY.md',f'''# B4.9 universe and eligibility

Original population: **40**, preserved exact current instrument keys/ISINs in [original40_universe.json](original40_universe.json).

{names}

Initial historical reference: **33** at October23,2026 cutoff. [Snapshot](initial33_reference_snapshot.json). Saved evidence hashes and two independent real-input reconstructions rechecked; no new provider request or future-cutoff qualification is implied.

{eligible}

Remaining reference exclusions:

{exclude_text}

Dynamic rule: `ELIGIBLE(t)` is **all** original40 members passing supported identity, action coverage, compatible raw-close basis, original event/quality masks,190-close/126-valid-return history, finite exact features, the same stable completed cutoff and source/time/hash gates. No score/return/outcome filter. No hardcoded permanent33. No replacement candidates. Additional original members—including four excluded from the old historical36 adapter—require the same new bounded identity/unit/action evidence before prospective inclusion, without altering historic decisions.

Build features on the evidence-qualified basket, remove nonfinite members and recompute to a stable coherent basket; if fewer than15 remain, ABSTAIN with reasons and no candidate. Never fill a missing bar or relax an action mask to preserve count. QA passes counts15/31/33/36/40;0/1/14 abstain. Both ordinary and formerly excluded original candidates participate in synthetic tests, not invented real approvals.

Secondary preselected16: {cohort}. Use these stocks' **already committed primary scores**, not a refitted/recomputed alternative basket. Report qualifying and valid-outcome counts each month; subgroup IC requires at least15. It cannot override primary results. WIPRO's authenticated buyback is a wider-universe event only, not a fixed16 event.

B48 action/identity/basis review endsOctober23. It cannot be reused as freshOctober30 evidence. The November2 preflight must extend reviewed source coverage and stable bars throughOctober30; exact new regular sessions areOctober26,27,28,29,30. Reuse existing authenticated evidence and extend it, not redownload already verified files gratuitously.
''')

    save('B4_9_FROZEN_RIDGE_AND_PROCESSING_REGISTRY.md',f'''# B4.9 frozen Ridge and separate processing registry

| Layer | Version / binding |
| --- | --- |
| Original model | `{p['model']['version']}`, alpha100, trained{p['model']['training_start']}–{p['model']['training_cutoff']} |
| Original model file SHA256 | `{p['model']['file_sha256']}` |
| Canonical artifact hash including saved preprocessing | `{p['model']['artifact_hash']}` |
| B48 source projection | `{p['processing']['source_projection_version']}`; hash `{p['processing']['source_projection_sha256']}` |
| New prospective adapter | `{p['processing']['version']}` |
| Active processing registry canonical hash | `{processing}` |
| Active protocol | revision2, `{ph}` |

Full source paths/hashes: [model_processing_registry_v2.json](model_processing_registry_v2.json). All old model/source hashes rechecked; no refit. B49 code is additive under `research/protocol_b49/`; no old service, data gate, model, API or frontend source was edited.

Frozen feature order/formulas (original `inputs()` implementation, one shift after completed cutoff):

{features}

Units are decimal price-return-derived values, with dimensionless ranks/beta/breadth; these are not expected monetary returns. `momentum20` requires20 complete screened returns. Volatility/logsum/beta60 require the original50-of60 support; eligibility126-of189 and current moment/return requirements remain. Preserve original cross-sectional arithmetic, medians, missing indicators and standardization. No alternate imputation fit, lookback selection or coefficient calibration.

B49 separately constrains monthly scheduling and permits any qualified original40 member. The B48 artifact adapter had a36-universe guard; that old object is preserved, not edited to pretend it always supported40. Exact model math is asset-agnostic; prospective population/cross-sectional input changes are explicitly registered. Old lifetime bans are not fabricated; unresolved **new** identity windows still fail closed.

Input screening is the original `screen_symbol`: event date and following return, bad OHLCV/identity, extreme or nonfinite intervals, suspicious flat runs, previous-close inconsistency when actually supplied. No unavailable previous-close field is invented. Stable provider snapshots are an operational completion policy, not irreversible exchange finality. Legacy B45's blanket action ban and arbitrary-session cadence are not silently activated for this new protocol.

Real reference preview reproduced twice, matching saved scores exactly; see [real_reference_reconstruction_v2.json](real_reference_reconstruction_v2.json). It remains a past engineering preview. No new real monthly observation or coefficient comparison/performance study was run.
''')

    save('B4_9_DECISION_CALENDAR_AND_OUTCOME_LABELS.md',f'''# B4.9 decision calendar and outcome labels

**Monthly, first actual exchange session—not first convenient weekday or first day with attractive/available scores.** January15 closure and February1 special session remain in the reviewed2026 convention. The February1 Sunday live session is the first February decision. May1 holiday pushes May's first session toMay4. A failed first-session preflight abstains for that month; daily acquisition does not create daily forecasts.

Next planned decision after a timely separate approval: **November2,2026**, with **October30 close** anchor. On regular hours the earliest clock is strictly afterOctober30 16:00IST **and** actual source/review/approval availability, latest strictly beforeNovember2 09:15IST. Two identical post-close observations separated at least2seconds remain necessary. Approval after that window moves consideration to the next scheduled month, not a historical commitment. No November2 data/approval currently exists; October23/26 preview cannot be reused as the first genuine observation.

The official [CM2026 holiday circular](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf) schedules November8 Muhurat trading and November10/24 holidays. The [current NSE holiday page](https://www.nseindia.com/resources/exchange-communication-holidays) still says special hours will be separately notified. Normal equities hours are documented on [NSE market timings](https://www.nseindia.com/static/market-data/market-timings). This phase freshly checked primary pages; it does not claim a fresh original PDF byte receipt. Prior structured official-circular reviews remain sealed. Normal-session end means the normal daily-close source convention; closing-session/final bhavcopy generation is not assumed complete by that clock.

**November8 hours remain null** in [planning_calendar.json](planning_calendar.json); do not substitute synthetic QA18:00–19:00. Current real-candidate calendar gate correctly rejects this unresolved horizon. Fresh official hours/current exceptions must be reviewed before activation/commitment.2027+ calendars are not invented.

With the currently scheduled dates, November2 throughNovember30 contains20 exchange sessions (decision day is#1; November8 is counted, November10/24 are not). Hence reference endpoint **November30** and five-session missing-data deadline **December7**. These are planned dates, not claimed realized future sessions or matured outcomes.

Outcome formula: if anchor is t−1 and decision is t, multiply `(1+r)` on the20 explicit sessions t…t+19. This equals endpoint close/anchor close−1 only when all20 intervening screened intervals are valid. It is the twentieth exchange session **after anchor**, not the twentieth after decision plus one, not20calendar days and not20valid stock observations. Normalization never extends a horizon to recover missing/favorable values.

Maturity requires actual endpoint close+30minutes, stable observed source data, reviewed identity/action/basis covering anchor…endpoint and timestamps before evaluation. All21 close records(anchor+20) are required. Suspensions,delistings and unverified dates/prices remain pending until the frozen five-exchange-session deadline, then censored. Known event/quality-screened intervals censor the stock. No zero-return assumption, synthetic close, dividend reinvestment or split repair. Fixed16 and primary metrics report valid-name counts; below15 matched names means no IC.

Revisions: preserve committed anchors and source/evidence hashes. Input/anchor changes invalidate affected observation semantics, never rewrite scores. Outcome changes append new source-lineage receipts and retain earlier results; previously censored labels cannot be silently rescued into primary results. Late evidence after the deadline is sensitivity only. Calendar changes to the committed20-slot sequence render the label unscorable rather than silently moving its endpoint. Report pending/censoring/revision causes; missingness may be nonrandom.
''')

    save('B4_9_PRIMARY_AND_SECONDARY_EVALUATION_PLAN.md',f'''# B4.9 prospective evaluation plan

Primary: per registered monthly decision compute Spearman average-tie rank IC between Ridge scores and valid20-session screened price-return labels. Compare fixed backward-looking `momentum20` on **identical names and labels**: `delta_IC = Ridge_IC − momentum_IC`. Both score orientations are higher→higher return; no fitted comparator or lookback search. Exclude nonfinite/degenerate rank vectors explicitly. Require15 matched names. Date-level equal weighting, not pooled stocks or independence of stock-level observations.

Report Ridge/momentum/delta monthly and mean IC, scheduled/committed/matured/scored dates, eligible and matched stock counts, labels pending/censored by cause, revisions, coverage, subgroup eligibility and overlap status. Keep abstention months and missing metric slots. No finite score vector establishes predictive accuracy.

The **monthly** protocol uses one preregistered Bartlett HAC lag2 months and moving-block bootstrap length3 calendar months,1000replications,seed49. Scheduled gaps stayNaN; contiguous complete three-month windows only. A monthly calendar grid—not every20observations or a compressed scored sequence—controls dependence. This is a new monthly analysis version; old40-session/40-observation settings are preserved in historical artifacts, not transplanted as40monthly lags. Residual longer dependence/nonrandom missingness and limited effective sample remain limitations; estimates cannot guarantee coverage.

Formal sample minimum remains126matched **decision dates**, now monthly: at least10.5years if fully observed. Stop at first126matched months or180scheduled-month cap; at the cap without126valid months report **INSUFFICIENT EVIDENCE**. One terminal formal primary assessment, no repeated interim p-value stopping, no early promotion. Family: only `ridge_vs_momentum`; Holm for one test equals its two-sided p-value. Positive paired mean,bootstrap lower95%bound>0,and p<.05 permit manual predictive review only, not trading/Level4 promotion. Underpowered bootstrap/HAC or contradictory quarter/nonoverlap signs remain explicit limitations. Fixed nonoverlap sensitivity uses greedily nonintersecting committed20-slot horizons,not a chosen subset with favorable scores.

Secondary analyses, never substitutions for primary:

- Absolute Ridge IC versus zero and original16-stock subgroup IC/descriptive uncertainty. Subgroup uses existing primary scores and needs15valid names; no alternate-basket refit. Do not turn a favorable subgroup into a primary claim.
- Monthly/quarter/year stability,matched coverage,censoring and rank stability. Sector/concentration only when existing trustworthy mappings support them; otherwise unavailable.
- **Top10:** descending Ridge,alphabetical tie-break; ten equal9%target positions and10%cash,matching B43's90%equity allocation. No Top5/20 search. If a committed top10 member lacks a valid label,portfolio diagnostic is missing—no survivor reweighting/replacement. Top10/33 andTop10/16 are different objects; the latter is not a primary substitute.
- Target-to-target turnover `.5*L1` over full population plus cash; no realized drift/fills. After missing monthly target report gap/no turnover estimate. Horizon20 may overlap or end before next monthly decision; no stitched wealth path,CAGR,Sharpe or executable P&L.
- Transaction-cost sensitivity **withheld**: no verified fees/taxes/spread/slippage/impact/execution assumptions. No numeric zero-cost proxy misrepresented as net returns. Passive paper research diagnostics never authorize account orders.

Evaluation ledger design retains dry candidate/outcome/abstention and source-lineage revisions append-only,including negative/missing/contradictory outcomes. A future genuine adapter must retain the same audit trail and predeclared terminal orchestration before activation; no genuine evaluation exists now. Any material statistical amendment must be separately hashed and approved before new observations,not selected from emerging results. Historical Ridge selection,exposed2024–2025 data and survivor-population limitations remain disclosed.
''')

    save('B4_9_PASSIVE_RECORDER_DRY_RUN.md',f'''# B4.9 isolated passive-recorder dry-run

**DRY_RUN only; genuine recorder OFF.** New adapter rejects every genuine-namespace ledger before writing. No activation method,genuine-write command,scheduler,broker or account dependency exists in B49. Legacy `enable-passive` is NOT a valid B49 activation route; its daily/blanket-action/frozen36 semantics are different.

Chain tested: reviewed completed-bar evidence → hash-bound screened returns → unchanged features/Ridge → deterministic momentum/ranking → exact protocol/source hashes → isolated candidate → transactional append-only chain →20-slot future maturity → matched IC/censoring receipts. Saved real B48 inputs are separately reconstructed,not backdated into a monthly commitment.

[Final dry receipts](recorder_dry_run_receipts_v2.json) demonstrate synthetic33,31,36 eligible counts and14-stock ABSTAIN. Targeted tests additionally exercise15/40 and0/1counts. All synthetic calendars,prices,research outcomes and injected clocks are **clearly synthetic QA**, not new NSE data or genuine prospective evidence. November8's synthetic QA hours are not official.

Final synthetic33 case: one unique candidate despite retries/restart,early outcome rejected,20-slot outcome observed under injected test clock,then a changed action mask appended a censored revision without rewriting old records. Late/missing labels,anchor/input revisions,source-hash failures and calendar changes fail closed. Exact retries are idempotent;different inputs for the same decision reject;SQLite uniqueness/transactions,CAS head checks,concurrent retries,rollback,append-only triggers and chain verification tested. Restart persistence applies to the **isolated research test database**; existing paper-account restart behavior is covered only by the complete preexisting regression suite,no account mutation was made in this phase.

50targeted tests passed. See [negative cases](negative_and_failure_path_cases.json) and `python_targeted_attempt1.log`. No genuine record of any kind—not even a real abstention—was appended. The old genuine ledger remains47events/head`{b['ledger_head']}`. User databases remain byte-identical.

Earlier revision1 synthetic QA is preserved under `dry_run/`;active revision2 QA is `dry_run_v2/` and `_v2` receipts. Initial design remains immutable;preapproval guard amendment is registered explicitly. These are not multiple scientific model trials: no real outcomes or performance-based selection informed the correction.

No live/genuine end-to-end monthly recorder acceptance is claimed. The production adapter and terminal evaluation orchestration are NOT connected to the application;they require separately approved review/integration before any genuine recording. For that reason and unresolved real calendar/input dependencies,the final readiness verdict is conservative **BLOCKED**,despite passing dry-run engineering.
''')

    save('B4_9_OPERATOR_APPROVAL_CHECKLIST.md',f'''# B4.9 separate operator approval checklist

**NOT APPROVED. This prompt authorized preparation only. No switch or command below enables recording.**

| Binding | Active value |
| --- | --- |
| Experiment | `{p['experiment_id']}` |
| Design revision |2;registered locally,not operator approved |
| Canonical protocol hash | `{ph}` |
| Model artifact | `{p['model']['artifact_hash']}` |
| Original model file | `{p['model']['file_sha256']}` |
| Processing | `{p['processing']['version']}` |
| Canonical processing hash | `{processing}` |
| Genuine destination (future only) | `{DB}` |
| Mode now |OFF;genuine predictions0,outcomes0 |

## Design approval — distinct from activation

- [ ] Review exact revision2 JSON and eight reports;acknowledge B43 daily-IC/monthly-Top10 distinction and B49 monthly-only prospective sampling.
- [ ] Approve fixed40 exact identities,dynamic all-qualified rule,no count cap,minimum15 and126history;original16secondary subset.
- [ ] Approve unchanged Ridge/preprocessing,screened price-return—not total-return—basis,and separately hashed dynamic40 processing.
- [ ] Approve first-exchange-session monthly timing,previous-close anchor,strict20-slot horizon,censoring/deadline,revisions and fixed momentum comparator.
- [ ] Approve matched IC primary,secondary-only Top10 nine-percent weights/ten-percent cash,126monthly-date terminal sample and fixed monthly dependence methods. No executable return claim.
- [ ] Acknowledge retrospective model-selection/survivor/publication limitations and local hash seals not independent public timestamp certification.

Reviewable future **design-only** instruction: “Approve RAMA_RANK_MONTHLY_DYNAMIC40_B49_V1 revision2,protocol hash `{ph}`,as a research design. This does not authorize recorder activation.”

## Activation — separate later instruction,only after prerequisites

- [ ] Resolve officialNovember8 session hours and review current calendar exceptions/full20-slot horizon. Do not use the synthetic QA hours.
- [ ] Refresh real stable completed bars and window-scoped identity/action/basis evidence through the decision's actual cutoff. For earliest plannedNovember2:cutoffOctober30;new sessionsOctober26–30. Use all currently qualified originals,not assume the old33 remain eligible.
- [ ] Review/test a genuine monthly registration/commitment adapter and terminal evaluation orchestration. B49 deliberately contains only a genuine-write-refusing dry adapter;old generic B45 ON is incompatible. Integration must preserve no-backfill,exact hashes,atomic commits,censoring/revision rules and account isolation.
- [ ] Verify model/code/evidence hashes immediately before use,all sources available after completion/before generation,>=15finite current names,and explicit per-stock anchors/evidence lineage.
- [ ] Register approval and new processing in an append-only genuine protocol record **only in that later authorized step**;do not alter old frozen records. Account DBs and trading remain isolated.
- [ ] Choose the next allowed first-of-month session strictly after approval/readiness. IfNovember2 open is missed,ABSTAIN and wait for next scheduled month after a qualified calendar;no October26/November2 backfill.
- [ ] Review stop/pause conditions:source/model/protocol tamper,identity/price/action/calendar conflict,provider failure,under15,current-feature failure,three consecutive abstentions or operator pause.

Only after those checks,a separate instruction would authorize **passive append-only research observations and eventual outcomes**,not live/broker/virtual orders,HMM/Ridge refits,new candidate stocks,autonomous strategy trading or performance promotion. It must name exact protocol/model/processing hashes and the allowed first future monthly session. A design approval alone is insufficient. There is intentionally **no working activation command** in B49;do not use the old generic`enable-passive`command.
''')

    save('B4_9_FINAL_READINESS_VERDICT.md',f'''# B4.9 final readiness verdict

**B4_9_READINESS_BLOCKED** — design registration and isolated dry-run safeguards completed;genuine deployment/activation is not declared ready.

| Dimension | Actual result |
| --- | --- |
| Original candidate population |40exact members/identities preserved |
| Initial B48 reference eligibility |33atOctober23;not a permanent count or new current observation |
| Dynamic policy |All qualified original40;minimum15;33/31/36 andunder15 QA passed |
| Secondary cohort |Original16,fixed and secondary only |
| Design |Local immutable revision2,hash`{ph}`;not operator approved |
| Ridge |Unchanged original artifact/preprocessing/source hashes |
| Schedule |First actual exchange session each calendar month;previous completed close |
| Outcome |20exchange sessions from decision day;anchor previous close;no valid-observation extension |
| Primary statistic |Matched monthly Ridge-minus-momentum Spearman IC |
| Comparator |Original20complete-screened-session momentum,no fitting |
| Top10 |Descending score,alphabetical ties,9%each+10%cash;research-only |
| Genuine recorder/predictions/outcomes |OFF /0 /0 |
| Genuine-ledger/account mutation |None |

## Exact unresolved requirements

1. **Official calendar dependency:**November8 Muhurat date is announced but its hours remain unverified. Normal-access primary sources inspected;no invented circular/times. Candidate construction correctly rejects unknown horizon hours. [NSE calendar notice](https://www.nseindia.com/resources/exchange-communication-holidays).
2. **Future decision preflight:**earliest plannedNovember2 needsOctober30 stable completed inputs/new scoped evidence;B48 reviewendsOctober23. Those five intervening sessions have not occurred at this audit date. No provider/token call or new live inference was authorized/performed. Initial33 remain a historical engineering reference,not a promise ofNovember2 eligibility.
3. **Genuine integration/authorization:**B49 validates an isolated dry adapter;it does not connect a new monthly genuine writer or terminal evaluation orchestrator to the application. Legacy B45 genericactivation would use different cadence/action/universe semantics. Separate reviewed integration plus explicit design and activation approvals are still needed. No genericONswitch is treated as approval.

These blockers are not a generic provenance request or a reason to redownload ten already authenticated files. They are a precise future calendar/input and safe integration/approval boundary. Design details are frozen in JSON;the remaining issue is not choosing a favorable statistical interpretation after outcomes. Do not declare full engineering/deployment readiness until all mandatory chain links can execute under the approved real protocol.

## Executed validation

- New targeted:50passed,0failed.
- Complete Python:{passed}passed,{failed}failed in{seconds}s. Only known pre-B0`.gitignore`hash mismatch;secret-ignore rules retained. **Not an all-green suite.**
- Frontend:87passed,0failed;TypeScript/production build passed,existing Framer Motion directive warnings. No frontend/UI/API code changed;this extra check was for preservation confidence.
- C++ Release:5/5passed;no C++or integration changes.
- No new Firefox platform test executed or claimed;UI unchanged. B48's real-source browser evidence remains sealed.
- Full regression exercises existing synthetic numerical/HMM fixtures;no production/research model refit or new historical experiment was run.
- Real B48 input reconstruction:two exact matches to original33-score preview;no new genuine prediction.

Initial regression launch used an invalid build working directory;empty attempt logs are retained and not called passing. Corrected standalone launches produced closed`python_full_v2.log`,`cpp_release_v2.log`,`frontend_tests.log`,`frontend_build.log`. [Machine regression results](regression_results.json).

## Preservation

{files['matched']}/{files['total']}protected prior files and{runtime['matched']}/{runtime['total']}runtime files match. All89B48V3 sealed members match and its nested earlier seals remain preserved. Genuine ledger:{len(events)}existing events,head`{b['ledger_head']}`unchanged. `.env`contents not read/hashed;metadata unchanged. No existing account DB or root original evidence file changed. Model SHA`{p['model']['file_sha256']}`and artifact`{p['model']['artifact_hash']}`unchanged. No historical experiments,HMM/MVO fits,backtests,parameter searches,trading,allocations to accounts or P&L were run. New synthetic QA values are not actual research outcomes.

Workspace has no Git metadata;preservation is checked by source/artifact/runtime hashes rather than an invented Git diff. [Preservation receipt](model_ledger_and_protected_preservation.json). `completion_receipt.json` binds closed files,including all protocol revisions/tests/reports;it does not hash itself or open stdout.

## Reproduction / stopping point

```sh
.venv/bin/python -m pytest tests/test_protocol_b49.py -q
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
(cd paper_trading/frontend && npm test && npm run build -- --config vite.b48.config.ts)
```

Use existing immutable receipts for review;one-shot registry/QA/report writers must not overwrite this output version. Synthetic test ledgers live only under the newoutput or pytesttemporary folders,not paper runtime. Local hash chains detect tampering;they cannot defeat a privilegedadministrator. No external public preregistration,live deployment,real forward accuracy,trade execution or statistical superiority is claimed.

Next user action:review [operator checklist](B4_9_OPERATOR_APPROVAL_CHECKLIST.md). You may approve the exact **design** separately;do not activate now. A later instruction must separately authorize reviewed passive integration/recording after the concrete calendar/data gates pass. No need to supply impossible original download timestamps or new historical datasets for this design stage.

**STOP after B4.9. No recorder activation,no first genuine prediction,no B4.10 or trading.**
''')
    source_files={str(f.relative_to(ROOT)):digest(f) for f in Path(__file__).parent.glob('*.py')}
    f=ROOT/'tests/test_protocol_b49.py';source_files[str(f.relative_to(ROOT))]=digest(f)
    output_files={str(f.relative_to(ROOT)):digest(f) for f in OUT.rglob('*') if f.is_file()}
    json_new(OUT/'completion_receipt.json',dict(schema_version='B49_COMPLETION_V1',recorded_at=clock().isoformat(),
        verdict='B4_9_READINESS_BLOCKED',protocol_hash=ph,processing_hash=processing,regression=regression,
        preservation=preservation,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,
        genuine_ledger_head=b['ledger_head'],sha256=source_files|output_files))
    print('B49 reports/seal complete;readiness BLOCKED;recorder OFF;Python',passed,'passed',failed,'known failure;protected',files['matched'])


if __name__=='__main__': main()
