"""Seal the integrated review package after bounded tests and preservation."""
import inspect
import xml.etree.ElementTree as ET
from common import *
from rank_entrypoint import review,scratch_checkpoint
from collector_cli import demo
from research.safety_control_capture.adapter import SafetyRecorder


def main():
    s=ET.parse(B/'program_tests_complete.xml').find('testsuite')
    assert s is not None and s.get('tests')=='46' and all(s.get(k)=='0' for k in ['errors','failures','skipped'])
    tests=dict(passed=46,failed=0,errors=0,skipped=0,xfail=0,
        xml='outputs/rama_x_prospective_program/v1/program_tests_complete.xml',sha256=digest(B/'program_tests_complete.xml'),
        initial_run=dict(xml='program_tests.xml',passed=11,setup_errors=28,cause='pytest basetemp parent directory absent; created only the new scratch parent; receipt retained'),
        earlier_development_runs=[dict(xml='program_tests_final.xml',passed=39),dict(xml='program_tests_validation_final.xml',passed=41),dict(xml='program_tests_package_final.xml',passed=43),dict(xml='program_tests_registry_final.xml',passed=44)],
        unique_tests_not_sum_of_runs=True,external_independent_acceptance=False,
        command='PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_readiness_program/v1/test_program.py --basetemp=outputs/rama_x_prospective_program/v1/scratch/tests_complete --junitxml=outputs/rama_x_prospective_program/v1/program_tests_complete.xml')
    for out in [A,B]:save(out/'test_receipt.json',tests)
    rank=review(A/'proposed_registration_payload_DRAFT.json');save(A/'mechanical_review_receipt.json',rank)
    save(A/'scratch_entrypoint_receipt.json',scratch_checkpoint(A/'scratch/entrypoint_demo'))
    save(B/'collector_demo_receipt.json',demo(B/'scratch/demo'))
    owner=next(c for c in SafetyRecorder.__mro__ if '_approved' in c.__dict__)
    code,line=inspect.getsourcelines(owner._approved);path=Path(inspect.getsourcefile(owner._approved))
    save(A/'actual_entrypoint_trace.json',dict(accepted_entrypoint='research.safety_control_capture.adapter.SafetyRecorder',
        mro=[c.__module__+'.'+c.__name__ for c in SafetyRecorder.__mro__],genuine_approval_method_owner=owner.__module__+'.'+owner.__name__,
        file=str(path.relative_to(ROOT)),line=line,file_sha256=digest(path),source=''.join(code),
        review_cli_is_production_entrypoint=False,accepted_candidate_modified=False))
    d=read(A/'proposed_registration_payload_DRAFT.json')
    save(A/'external_inactive_registration_record_PROPOSED.json',dict(schema='PROPOSED_EXTERNAL_INACTIVE_PROCESSING_RECORD_V1',do_not_apply=True,
        record_id='CANDIDATE9_ACCEPTED_INACTIVE_PROCESSING_REVIEW',subject_protocol=d['proposed_protocol'],processing_hash=d['proposed_processing_hash'],
        adapter_entrypoint=d['adapter_entrypoint'],model_reference=read(ROOT/d['proposed_protocol']['file'])['model'],
        immutable_subject_code_pins=d['processing_code_pins'],immutable_subject_data_pins=d['processing_data_pins'],
        acceptance=d['independent_acceptance'],evidence_references=d['evidence_references'],OFF_configuration=d['off_configuration'],
        expected_active_registry_sha256=d['expected_current_registry_sha256'],active_registry_must_remain_unchanged=True,
        proposed_status='INACTIVE',registered=False,registration_authority=None,registered_at=None,
        design_approved=False,passive_authorized=False,activated=False,write_permission=False,
        limitation='Reviewable external record only. Cannot be copied over active_registry.json; accepted source pins and genuine guard remain unchanged.'))
    save(A/'registration_constraint.json',dict(classification='IMMUTABLE_DEPENDENCY_CONSTRAINT_NOT_GUARD_DEFECT',
        file='outputs/b4_9_1/v1/active_registry.json',accepted_data_pin=d['processing_data_pins']['outputs/b4_9_1/v1/active_registry.json'],
        validation_error_if_changed='IMMUTABLE_PROCESSING_DATA_CHANGED',
        test='test_active_registry_edit_would_break_an_accepted_immutable_data_pin',
        reproduction='Digest observation substituted in memory only; no actual registry bytes changed',
        current_scope='External inactive registration review; no active registry mutation',
        future_implication='Any different registered runtime binding or changed closure needs new immutable identity and fresh independent acceptance under separate scope; no candidate sequence started'))
    gates=[
        ('Exact accepted processing and evidence','PASS','Mechanical','95 code/13 data pins; accepted canonical protocol and processing hashes; prior acceptance/scientific sections retained','GO for inactive subject review'),
        ('Inactive external registration package','READY_FOR_REVIEW','Human registration authority','Review proposed payload/record, evidence, old registry precondition and inactive status; no active registry edit','Human may authorize only a separately approved registration mechanism'),
        ('Scientific design approval','NOT_GRANTED','Human scientific reviewer','Frozen Rank question/cohort/power/outcomes, source/calendar/action readiness and nontrading scope','Separate approval; engineering PASS cannot supply it'),
        ('Actual registered genuine entrypoint','BLOCKED','Separately authorized engineering scope then independent acceptance','Existing adapter refuses genuine writes; active registry is an immutable data pin','No activation request is technically ready; document without repairing'),
        ('Operator passive authorization','NOT_GRANTED','Human operator','Separate ordered design/passive records bound to exact reviewed identity/model/namespace/destination; expiry/future first signal','No QA approval reuse or inherited authority'),
        ('Live evidence and stop/restart readiness','UNKNOWN','Mechanical preflight plus human operational review','Qualified real versions, clock/calendar/action scope, monitoring, review acknowledgement and safe disable','Non-recording preflight only under an authorized future workflow'),
        ('Final recorder activation','NOT_GRANTED_OFF','Human activation instruction','All prior gates plus revalidation at append/commit; no automatic restart','NO_GO; accepted controls stayOFF')]
    table(A/'operator_gates.csv',[dict(gate=a,status=b,authority=c,required_evidence=e,decision=f) for a,b,c,e,f in gates])
    report(A/'OPERATOR_DECISION_PACKAGE.md','''# RAMA-Rank registration and activation review package

**GO to request review/authorization of an external inactive processing registration and separate scientific design review. NO-GO to request genuine deployment/activation as ready.** No registration, approval, passive authorization, active-registry edit or activation has occurred.

The exact accepted adapter is `research.safety_control_capture.adapter.SafetyRecorder`, protocol canonical hash `02ee3bb29a44dbb4c0b7e7c80872221cb7fa4abed8a3c379a4d2bc8749d674b4`, processing hash `a6c03cde490b5cf0ef9a6d19279d621ca72817c795930cb15539ba9555b979ed`. All95 code/13 data pins and its independent PASS evidence remain exact. The review CLI is a new inactive inspection/test harness, not a registered processing replacement and not covered by candidate9 acceptance.

`proposed_registration_payload_DRAFT.json` contains the exact subject hashes, complete pin sets, OFF configuration, scientific/acceptance references and expected current registry hash. `external_inactive_registration_record_PROPOSED.json` makes the external inactive record explicit, with no authority/date/approval filled in. Neither file is an executable active-registry replacement. A future actual registration timestamp must come from the authorized registration event; the proposal's old `registered_at` field cannot supply it.

The inherited `_approved` at `research/safety_b493/adapter.py:36` performs base checks then intentionally rejects all non-QA use at line40. The current active registry is also one of candidate9's immutable data pins. Repointing that file would cause `IMMUTABLE_PROCESSING_DATA_CHANGED`. The new scratch digest-observation test demonstrates this without altering any file. This is a concrete deployment dependency, not permission to bypass a guard or modify candidate9. The current package therefore supports external inactive review only. No new candidate sequence or safety repair was started.

`actual_entrypoint_trace.json` records the real method-resolution order and guard source. Synthetic scratch checks invoke the accepted inherited `_write`/commit path on a QA fixture using actual base approval parsers, fake settings and a separate bound SQLite store. A restarted object retries the same checkpoint and returns the same hash: one START and one checkpoint remain, all synthetic. A genuine flag is refused before fixture creation. No actual candidate constructor, genuine prediction/outcome or operational store is used. This tests the specified scratch workflow, not a production registration mechanism or repaired genuine path.

The mechanical review checks exact subject/evidence/registry hashes, scientific equality, full pin sets, immutable approvals/OFF state and refusal of fabricated authority or ACTIVE status. New46 tests additionally cover the inactive collector and its restart/correction properties; counts are unique, not summed across development runs. The sealed prior15 independent candidate9 tests are retained, not relabeled as new acceptance.

Human decisions remain separate: (1) authorize an external inactive registration mechanism and subject; (2) approve or reject the unchanged scientific design; (3) if genuine deployment is desired, authorize a distinct registered-entrypoint design. Any changed pinned processing closure needs its own immutable identity, scoped tests and fresh independent acceptance before registration/deployment consideration. Then (4) obtain fresh separate passive operator authorization bound to the reviewed identity and future first signal; (5) pass real evidence/calendar/clock/monitoring preflight; (6) obtain an explicit final activation instruction. These later steps are not authorized or implemented by this package.

See `operator_gates.csv` and `EXACT_COMMANDS_AND_ROLLBACK.md`. **Next practical decision:** whether to authorize external inactive registration/design review of this exact package while retaining the separate genuine-entrypoint blocker. No collection authority should be inferred from that decision.
''')
    report(A/'EXACT_COMMANDS_AND_ROLLBACK.md','''# Exact safe commands and operator checks

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/rank_entrypoint.py review
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/verify.py
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/rank_entrypoint.py scratch --root outputs/rama_rank_entrypoint_review/v1/scratch/operator_review_new
```

Expected review: package identityPASS, GO for inactive registration/design review, NO-GO for genuine deployment/activation, exact accepted hashes, `registry_updated:false`, `approvals_granted:false`, `activated:false`. Verification must show no seal drift and OFF controls. Scratch must use a new directory under this mission's Rank scratch root; it returns one checkpoint hash reused across restart and only synthetic events. Do not rerun producers or tests into a sealed occupied output/basetemp directory.

There is deliberately no register/approve/activate command in this package. Submitting the proposed files to the active registry would violate the current binding. A future mutating command must belong to a separately approved registration/deployment mechanism with its exact new identities and reviewed expected-old-state preconditions; inventing a command now would misstate readiness. These safe commands make the current decision reviewable without executing that future step.

Before authorizing any later stage, independently check the subject code/data/model/protocol hashes, real loaded adapter, accepted scope, external registration event, distinct design/passive evidence and their ordered dates/expiry, destination/namespace, future first signal, source/calendar/action readiness and operator stop/monitoring plan. Missing or changed evidence means deny before ledger creation or append. A new wrapper is not automatically the accepted processing closure.

Rollback/disable for an independently authorized future deployment: retain reviewed prior registry/config/source hashes and OFF templates; stop append capability and apply OFF/paused through the approved operator control path. Preserve every event, approval, outcome/censor record and source revision. Restore only a reviewed inactive routing/reference and leave OFF. Never delete/rewind the ledger, copy approval across identities, silently revert science or automatically reactivate on restart. Current controls remain unchanged; no rollback is executed here.
''')
    timeline=dict(assumed_actual_sessions_per_year=250,assumed_max_monthly_alignment_sessions=21,
        captured_levels=253,d_minus2_spacing=2,first_feature_decision_session_count_min=255,
        training_decision_dates=250,training_additional_session_spacing=249,label_endpoint_spacing=19,proposed_censor_grace_sessions=5,
        training_runway_captured_session_count_min=528,training_runway_captured_session_count_max=549,
        calendar_alignment_years_min=0,calendar_alignment_years_max=1,validation_years=1,calibration_years=1,evaluation_years=3,
        first_evaluation_year_offset_min=528/250+2,first_evaluation_year_offset_max=549/250+3,
        completion_year_offset_min=528/250+5+24/250,completion_year_offset_max=549/250+6+24/250,
        model='Arithmetic planning assumptions, not an invented NSE trading calendar or power guarantee',
        start_authorized=False,start_date=None,calendar_example='If capture began around January2027, a conservative alignment could put first evaluation in2032 and finish after2034 labels mature in2035; not a promised start or result',
        qualification_gaps_can_extend_or_block=True,power_at_delta0_005='UNKNOWN; minimum sample gates do not guarantee power')
    save(B/'forward_runway_assumptions.json',timeline)
    report(B/'PROSPECTIVE_RESEARCH_PROTOCOL.md','''# Prospective skipped-month momentum study — preregistration proposal

**INACTIVE, UNREGISTERED, UNAPPROVED.** The executable specification is `prospective_momentum_protocol_PROPOSED.json`. It is a new forward proposal; no historical protocol/result is replaced. No market-source capture, model fit, future prediction/outcome or recurring job is enabled. The original historical100-name proposal remains blocked,0/14 pilot dates qualify, and volumeV1 remains retired after its negative/null comparison.

One primary hypothesis: on the dated liquid ordinary NSEEQ universe, adding one fixed skipped-month12–2 total-return momentum feature improves mean paired20-session rank IC by at least0.005 over a matched15-feature Ridge. The legacy exposed study may inform this already fixed conceptual hypothesis and software fixtures. Its predictions, coefficients, outcomes and retrospective returns are not prospective evidence and do not enter primary forward training or evaluation. The frozen operational Ridge stays unchanged; M0 would be a new fitted baseline only after separate authorization and all gates.

At the first actual session of each month, use a complete dated ordinary fullypaidEQ master known before09:00 IST, including names that disappear later. Exclude ETFs/funds,REITs/InvITs,SME,partlypaid,preference,warrants and debt. Require252 supported listing sessions,60 exact canonical positive-share observations ending d-2 and median raw INR turnover≥₹20million. Select100 by descending median, tie by stable securityID. No current-survivor filter or zero/gap filling. Known effective daily suspensions/removals reduce admission without midmonth replacement; an exit learned later never erases earlier selection. Score each actual session on the eligible predetermined cohort after runway, with no same-day or d-1 liquidity.

Identity uses an evidence-backed stable security lineage plus versioned symbol,ISIN,series,instrument/status,listing and effective intervals. The latest ISIN cannot be backdated to issuer listing. Splits/bonuses/partlypaid conversions, temporary issuance ISINs and cash/share amendments remain distinct dated facts. Complete action/no-action/status scope needs reviewed source evidence; a source's own completeness flag or absence of notices is insufficient.

Source availability is conservatively the later of actual receiver first-seen time and durable validated manifest commit, strictly before the relevant cutoff. Embedded release/effective dates never replace that clock. Keep raw bytes,URL/headers,SHA256,source identity/version,amendment links and separate effective/availability times. Late/missing/revised sources cannot silently rewrite earlier decisions or fit-time labels. Unknown or ambiguous scopes fail qualification. Fresh source observations alone are not predictions or alpha evidence.

M0 uses the same15 algebraic price-feature definitions on qualified total-return increments. M1 differs only by one momentum term: at s=d-2 compound231 consecutive return intervals s-251 through s-21, skipping the latest21. Require253 compatible captured price levels supporting the necessary252 return intervals; no momentum imputation or future adjustment factors. Both arms use identical past eligibility,cohort,labels,folds and training-only median/missing indicators/scaling. Ridge alpha100 with unpenalized intercept is fixed. No window,feature,alpha,universe-size or architecture search is permitted.

LetY be the earliest calendar evaluation year with full warmup and at least250 distinct training decision dates whose20-session label endpoints,usable versions and proposed maturity assessments precede January1(Y-2). Validation isY-2,calibrationY-1,evaluationY,Y+1,Y+2. Annual folds use training strictly before January1(evalyear-2); purge all overlapping/late label endpoints or revisions. Validation/calibration serve fixed diagnostics only, with no tuning. Bind model/training hashes before each scoring cutoff. Fix this relative start rule before any forward capture; apply source/coverage gates without consulting challenger performance. Do not choose a later favorable start or extend evaluation after seeing results.

Entry is officialOPEN on decisiond after the score cutoff; endpoint is officialCLOSE on d+19 actual sessions. Measure gross shareholder wealth with supported split/bonus shares and dividend cash/entitlements after entry; no fabricated reinvestment or pre-entry dividend entitlement. Rights/mergers/suspensions/delistings require documented conversions/payoff rights and effective implementation. Unknown is missing, never zero or last-price liquidation. Prices are label marks, not certified executable fills.

This new proposal adds an explicit operational rule: after the fifth actual session following the endpoint and its close, unresolved source/terminal entitlements become immutable primary `CENSORED_UNKNOWN`, counting against outcome coverage. Do not represent this5-session choice as a requirement already frozen in the historicalX proposal. Later corrections append new assessments and sensitivity views; the original prediction,maturity/censor and frozen primary decision remain identifiable. Training may use only the version actually usable before its fit. Pending/ambiguous terminal claims never disappear from accounting.

Mandatory gates remain: complete dated pool and source hashes;100 names at monthly selection;≥80 matched outcomes per scored date;≥95% outcome coverage across preselected positions;≤5% entirely unscorable scheduled dates;≥500 scored evaluation dates;≥126 per evaluation year;≥26 prescheduled20-stride observations;≥250 distinct training dates per fold; all231 momentum intervals compatible; complete relevant identity/action/unit/exit scope. Report scheduled/cohort denominators and losses by source/status/exit. Before fitting, enforce qualified past training sources and matured250-date history; before each prediction, enforce its past-only cohort/model/source/authority gates. Future500/126/26-date and outcome-coverage counts are final analysis gates after the three fixed evaluation years, not inputs required before the first fit. Their failure yields insufficient evidence without result-based extension. No threshold or cohort relaxation.

Primary inference is date-mean paired Spearman IC difference. Use2000 moving-block resamples of63 scheduled sessions,seed49,retaining NaN gaps,with two-sidedp and95% interval. Preschedule20-stride offset0 from the first session ofY. Positive requires meanΔ≥0.005,lower interval>0,p<.05 and≥2/3 positive annual deltas, plus all gates. Nonpositive mean or upper interval≤0 is null/negative; other executed cases are inconclusive. An upper interval below0.005 can rule out that practical minimum. One primary comparison; prior volume/feature selection history remains disclosed. No live comparative performance view or interim efficacy stopping. Minimum sample counts do not certify statistical power.

Secondary diagnostics retain long-only top20 versus the same dated100-name equal-weight benchmark,₹1million reference capital,20-session rebalance and1% pastADV20 participation cap. Require dated fees and supported spread/fill/impact for net claims. Otherwise10/25/50bps one-way costs remain illustrative arithmetic. Fixed optional gamma0.1/0.3/0.5 impact scenarios need supported inputs; no fitted test-data calibration. No short-net claim without borrow evidence. Beta120,size/liquidity and dated sectors diagnose exposures without selecting a replacement primary arm.

Stop on absent data permission,scope,identity,unit,action,terminal or sample evidence; preserve exact blockers. A null/negative result retires this momentum candidate. Any changed hypothesis/protocol needs a new preregistration before applicable future data/performance access, with exposure disclosure. A positive retrospective or prospective IC result alone grants no collection, operational or trading permission.

**Timeline:** approximately255–276 captured sessions to first feature decisions,528–549 through250 training dates plus label/grace runway,then calendar alignment,one validation year,one calibration year and three evaluation years. At an assumed250 sessions/year, completion is roughly7.2–8.3 years after a future authorized start,or longer with evidence gaps. No near-term alpha result is promised. `forward_runway_assumptions.json` contains the arithmetic and conditional2032–2035 example. No start date is authorized.
''')
    report(B/'SOURCE_COLLECTION_ARCHITECTURE.md','''# Inactive source archive and proposed forward workflow

Implemented now: `collector.py`, `validation.py` and `collector_cli.py` form a local inactive research pipeline. It accepts only `SYNTHETIC_QA` or `RETROSPECTIVE_EXPOSED` under this mission's scratch directory. Every forward/genuine class, operational path or symlink destination is denied. It imports no network client,broker,scorer or scheduler. `acquire` and `record_prediction` always refuse. The default configuration isOFF. Changing a Python/config mode does not provide a forward path. Production transport/master adapters,full qualification,model fitting and prediction/outcome recording remain unimplemented and separately gated.

```mermaid
flowchart LR
  A[Local synthetic or exposed bytes] --> B[Immutable raw object and prepared intent]
  B --> C[Format and consistency validation]
  C --> D[Append-only manifest plus atomic acknowledgement]
  D --> E[As-of version history; never auto-qualified]
  E -. separately authorized future stages .-> F[Scope and identity qualification]
  F -.-> G[Matched research predictions]
  G -.-> H[Later maturity or censor assessments]
```

SQLite holds content-addressed rawBLOBs, immutable metadata, prepared intents,hash-linked manifest events and commit acknowledgements in a separate store. Preparation atomically persists raw bytes and request intent with a locally measured observation time. Finalization validates that same buffer and atomically commits manifest+ack. A crash before either transaction rolls it back; a crash between them leaves a durable pending intent. Explicit bounded recovery finalizes at most64 pending intents. Lost-ack retry returns the original event. Same requestkey with changed bytes/metadata conflicts. SQLite write transactions serialize concurrent duplicate requests. Tests cover these boundaries; real power-loss/media-failure durability is not certified.

Corrections use new request/version identities and links to an existing same-scope event. Original bytes,values,observed times,validation and hashes remain. Scope-mismatched/unknown links fail; no source value is overwritten. The as-of view returns every durably committed version available strictly before cutoff,not an automatically chosen/qualified truth. Conflicting amendment branches require explicit future qualification/review; the archive does not guess which branch is authoritative. Append-only triggers and hash validation detect ordinary mutation,not an administrator rewriting the entire store and all receipts.

Implemented validation checks the common researchJSON schema,identity checksums,duplicate keys,prices,integer share quantities,INR units,typed status/action/exit records and unsupported payoff claims. An existing official bhavcopyZIP decoder verifies bounded expansion,CRC,single exact dated member,headers,dates,identities andEQ values. Malformed/unsuccessful responses are retained asREJECTED manifest events. ParsingPASS never authenticates full membership,permission,action coverage or vintage. Client-supplied observation clocks and authority flags are rejected; historical samples retain historical embedded dates but actual current local-ingest clocks and exposed classification.

Proposed future transport, only after separate permission/scope approval: allowlisted official or explicitly permitted institutional delivery routes,versioned request plans and response/error receipts. Record receiver clock quality and uncertainty; if its interval crosses a cutoff,deny as-of qualification. Bound attempts per source/window,traffic/storage and retries; stop on403/429. No login/cookie or limit bypass. Proposed attempt windows may be reviewed around pre-open and after-close publication opportunities; they never assert when a release exists. Only actually received and committed bytes qualify for a later cutoff. Recurring scheduling requires another explicit instruction and reviewed job/config hashes; none is installed.

Desired downstream qualification consumes complete master-scope receipts,stable lineage,typed instrument/status/series intervals,actual session calendar and dated action/exit amendments. Never trust a JSON `export_complete` claim by itself. Use pre-cutoff versions/effective states and exact60 d-2 observations before top100 selection. Future model/prediction stores must bind protocol,model,training,data,cohort andcutoff hashes and refuse late commits. Outcomes reference immutable prediction hashes;append pending/matured/censored/revised assessments. These stores must never target RAMA-Rank's genuine ledger.

Three uses are separate by origin and authority: exposed historical data for development/tests; newly captured forward source facts requiring source permission/capture authorization; and actual pre-cutoff research predictions with later outcomes requiring scientific/recording authorization. The current implementation supports only the first and synthetic fixtures. No historical download can be promoted to a newly observed or prospective prediction record. The demo records one permitted old special-session sample with its actual local ingest time and0 qualified forward rows.
''')
    report(B/'DATA_ACCESS_AND_OPERATOR_REVIEW.md','''# Source permissions and operator review

**GO for review of the inactive data/experiment package; NO-GO to start forward collection,fit,record predictions or schedule work.** No authorizations are inferred from this mission.

Current [NSE terms](https://www.nseindia.com/static/nse-terms-of-use) prohibit systematic automated website collection. The [research-data disclaimer](https://www.nseindia.com/static/nse-disclaimer) conditions free access on eligible institutions/organizations and applicable terms,with an aggregate2GB threshold and possibleNDA/reporting requirements. Whether this program's intended use qualifies is unestablished. Public downloadability alone does not establish the required automation,retention or research-use entitlement. Source-specific written permission or an explicitly permitted delivery arrangement remains unresolved. Two current policy pages were saved withURL,SHA256 and actual2026-10-30 retrieval receipts; no market-data request was made.

Before any real source capture, review the exact named data user/institution,purpose,permitted endpoints/delivery,automation/retention/redistribution rights,aggregate traffic quota and any reporting obligations. Retain permission evidence and expiry,not credentials,in the versioned request plan. No paid subscription,purchase,account change or contact is authorized. The proposed2GB total and32MB/session caps are conservative planning limits,not granted entitlement. Count aggregate downloaded bytes including duplicate responses/retries,not merely deduplicated storage. At an illustrative1MB/session over roughly1800 sessions,base data alone uses about1.8GB before notices/amendments; at2MB it exceeds2GB. A free complete multi-year program is not yet demonstrated. Stop at any permission/quota gap rather than quietly broaden access.

Human gates,each separate: (1) source/data-access entitlement for this use; (2) registration/scientific review of the prospective data and momentum protocols,including relative start/split,censor and coverage rules; (3) explicit forward source-capture instruction with named destination,scope,limits and stop conditions; (4) review/test of the future transport and complete qualification adapters; (5) separate permission to fit and record timestamped research predictions/outcomes with model/data binding; (6) separate scheduling instruction for an exact reviewed recurringjob and monitor/disable plan. None grants RAMA-Rank registration/passive activation,broker access or trading.

Mechanical gates include immutable proposal/code/input hashes,correct namespace/destination,actual clocks,raw/version chains,complete master/status/action/exit evidence,budget/request limits,eligible100/past-liquidity rules,past-only fit/labels,sample/maturity gates and recovery/idempotency. Tests can check these mechanisms but cannot create legal entitlement,scientific approval or trustworthy missing source scope. Current local validators do not claim full source qualification.

Exposed retrospective development may explain the fixed hypothesis,check algebra and exercise fixtures. Freeze definitions before future capture. Quarantine any future primary evaluation performance from development decisions;source-quality monitoring must not view paired model metrics. Newly accumulated source facts remain source facts until an approved,hash-bound pre-cutoff prediction exists. Later matured labels cannot be backfilled into fictitious past predictions. Any feature change after applicable forward-data exposure requires a new proposal and untouched future evaluation scope; it does not erase prior results.

**Next practical decision:** review this exact prospective package,including permission feasibility and its multi-year runway,before authorizing any real source capture. The current collector remainsOFF and local-only.
''')
    report(B/'REPRODUCTION_AND_LIMITATIONS.md','''# Reproduction and exact scope

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/collector_cli.py plan
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/verify.py
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/collector_cli.py demo --root outputs/rama_x_prospective_program/v1/scratch/operator_demo_new
mkdir -p outputs/rama_x_prospective_program/v1/scratch
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_readiness_program/v1/test_program.py --basetemp=outputs/rama_x_prospective_program/v1/scratch/operator_tests_new
```

Use fresh scratch directories and do not write newJUnit output into sealed artifact paths. Producer scripts create versioned artifacts exclusively and are not rerun into occupied versions. Demo writes only synthetic and already exposed sample archives,never market requests or future evidence. Plan must showOFF with no transport,prediction API or scheduler. Verify must show current seals and immutable prior evidence match.

Final46 tests pass;earlier runs are retained and not summed. The first run had28 setup errors because the new basetemp parent did not exist;creating that new parent resolved it. Later tests added strict malformed-JSON/ZIP-size checks,exact registration-pin/registry-coupling assertions and read-only verifier checks. The proposal explicitly separates pre-fit gates from future final-sample gates. Only new research code and unsealed draft artifacts changed;no accepted candidate repair or independent acceptance cycle followed.

No models,features or new challenger performance were evaluated. No new historical recovery campaign,live source collection,forward observations,prediction/outcome records,registration,approval,activation,scheduling,trading,account action orpaid subscription occurred. The only network requests were two current policy pages. The archive is an inactive local prototype with synthetic/exposed validation coverage,not production transport or full qualification certification. Remaining source permissions,complete scope,clock/operational controls and future independent deployment acceptance are explicit blockers.
''')
    # Capture implementation/proposal bindings after all code is present; this
    # hash is a review artifact, never a registered processing/collector identity.
    code_root=ROOT/'research/rama_readiness_program/v1'
    save(B/'implementation_and_protocol_bindings.json',dict(recorded_at_utc=now(),
        research_code_sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(code_root.glob('*.py'))},
        prospective_protocol_file_sha256=digest(B/'prospective_momentum_protocol_PROPOSED.json'),
        prospective_protocol_canonical_hash=sha(read(B/'prospective_momentum_protocol_PROPOSED.json')),
        OFF_config_sha256=digest(B/'collector_OFF.json'),registered=False,approved=False,
        candidate9_acceptance_applies_to_new_research_code=False))
    for out in [A,B]:
        save(out/'readiness_decision.json',dict(recorded_at_utc=now(),
            rank_inactive_registration_design_review='GO',rank_genuine_deployment_activation='NO_GO',
            prospective_package_review='GO',forward_collection_fit_prediction_scheduling='NO_GO',
            candidate9_modified=False,collector='INACTIVE_LOCAL_ONLY',tests_passed=46,
            forward_qualified_rows=0,model_fits=0,alpha_claim=False,
            next_rank_decision='Whether to authorize external inactive registration/design review; keep genuine-entrypoint blocker separate',
            next_X_decision='Review prospective protocol/data entitlement and multi-year runway before any real capture authorization'))
    # Final read-only preservation, after all fixture/demo activity.
    baseline=read(B/'preservation_baseline.json')
    bad=[f for f,h in baseline['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
    assert not bad,bad
    state=module('program_final_preservation',ROOT/'research/ax2_official_recovery/integrate.py').preservation()
    assert state['ledger']==baseline['state']['ledger']
    prior=[check_seal(ROOT/p) for p in [
        'outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json',
        'outputs/rama_x_exploratory_b2_v1/v1/completion_receipt.json',
        'outputs/rama_x_next_program/v1/completion_receipt.json',
        'outputs/rama_rank_guard_unblock/v1/completion_receipt.json',
        'outputs/rama_x_20220103_bridge/v1/completion_receipt.json',
        'outputs/rama_rank_operational_readiness/v1/completion_receipt.json',
        'outputs/rama_x_universe_evidence_pilot/v1/completion_receipt.json']]
    preservation=dict(recorded_at_utc=now(),protected_files=len(baseline['sha256']),matched=len(baseline['sha256']),mismatches=[],
        baseline_sha256=digest(B/'preservation_baseline.json'),state=state,prior_seals=prior,
        candidate9_changed=False,registry_changes=0,genuine_configuration_changes=0,registration_submissions=0,approvals=0,activations=0,
        genuine_ledger_appends=0,genuine_predictions=0,genuine_outcomes=0,forward_source_observations=0,model_fits=0,
        scheduled_jobs=0,market_data_network_requests=0,policy_document_requests=2,paid_cost_INR=0,orders=0,account_operations=0)
    for out in [A,B]:
        save(out/'preservation_receipt.json',preservation)
        report(out/'PRESERVATION_RECEIPT.md',f'''# Preservation PASS

All {len(baseline['sha256']):,} protected baseline files match; all seven referenced prior seals pass. The inherited5,917-file protection set and130 runtime files match. Frozen Ridge SHA256 remains `{state['model_sha256']}`. Candidate9,all old scientific protocols/results,active registry,operational/account stores and environment metadata are unchanged;secret contents were not read or hashed.

The genuine ledger remains47 events,head `{state['ledger']['head']}`,OFF mode and zero genuine predictions/outcomes. Candidate controls remainOFF/paused with null approvals/start/review. No registration,approval,passive authorization,activation,real-source capture,fit,scheduler,trading,account action orpaid subscription occurred. New writes are confined to this mission's additive research/output namespaces and synthetic/exposed scratch stores.

Forty-six unique tests pass. Two current policy-document requests are retained;no market-data requests or historical recovery occurred. The new prototype/proposals carry no candidate9 independent acceptance or production authority. Detailed receipts and completion seals bind this handoff.
''')
    for out in [A,B]:
        files=sorted(p for folder in [out,code_root] for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json')
        save(out/'completion_receipt.json',dict(sealed_at_utc=now(),sha256={str(p.relative_to(ROOT)):digest(p) for p in files},
            scope='Integrated inactive entrypoint/prospective research review package; no operational or scientific execution authority'))
    print(json.dumps(dict(tests=46,protected_files=len(baseline['sha256']),rank='GO_FOR_INACTIVE_REVIEW_ONLY',forward='NO_GO_START',
        seals=[check_seal(out/'completion_receipt.json') for out in [A,B]]),indent=2))


if __name__=='__main__':main()
