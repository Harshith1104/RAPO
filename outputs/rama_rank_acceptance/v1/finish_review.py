"""Publish this bounded decision and AX2 evidence reports, then additive seals.

No execution paths, estimation, network or old artifact writes. One-shot output.
"""
import difflib
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
AX=ROOT/'outputs/rama_x_ax2_evidence/v1'
STAGE=ROOT/'research_data/rama_x_ax2_evidence/v1'
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('_INDEPENDENT_PRESERVATION',HERE/'preservation.py')
preserve=importlib.util.module_from_spec(spec)
spec.loader.exec_module(preserve)
read,digest,canonical=preserve.read,preserve.digest,preserve.canonical


def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def report(path,text):
    with path.open('x') as f:f.write(text.strip()+'\n')


def result(path):
    counts=Counter(passed=0,failed=0,errors=0,skipped=0,xfail=0);cases=[]
    for c in ET.parse(path).iter('testcase'):
        s=c.find('skipped');failure=c.find('failure');error=c.find('error')
        status='failed' if failure is not None else 'errors' if error is not None else 'xfail' if s is not None and s.get('type')=='pytest.xfail' else 'skipped' if s is not None else 'passed'
        counts[status]+=1
        props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        cases.append(dict(id=c.get('classname')+'::'+c.get('name'),status=status,
                          witness=json.loads(props['independent_witness']) if 'independent_witness' in props else None,
                          failure_message=failure.get('message') if failure is not None else None))
    return dict(counts=dict(counts),cases=cases,sha256=digest(path))


def seal(folder,extra=()):
    paths=[p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json']+list(extra)
    mapping={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(paths))}
    save(folder/'completion_receipt.json',dict(schema_version='RAMA_BOUNDED_REVIEW_ADDITIVE_SEAL_V1',
         recorded_at=datetime.now(timezone.utc).isoformat(),sha256=mapping,manifest_hash=canonical(mapping),
         integrity_seal_not_operational_approval=True,prior_seals_untouched=True))


def main():
    tests=result(HERE/'independent.xml');repeat=result(HERE/'counterexample_repeat.xml')
    ack=result(HERE/'ack_contract.xml');harness=result(HERE/'harness_original.xml');data=result(AX/'evidence.xml')
    assert tests['counts']==dict(passed=14,failed=2,errors=0,skipped=0,xfail=0)
    assert repeat['counts']==dict(passed=0,failed=1,errors=0,skipped=0,xfail=0)
    assert ack['counts']==dict(passed=1,failed=0,errors=0,skipped=0,xfail=0)
    assert harness['counts']==dict(passed=0,failed=1,errors=0,skipped=0,xfail=0)
    assert data['counts']==dict(passed=6,failed=0,errors=0,skipped=0,xfail=0)
    old63=result(ROOT/'outputs/b4_9_stabilization/v1/focused_final.xml')
    old37=result(ROOT/'outputs/rama_x_ax2/v1/targeted_peer_verified.xml')
    assert old63['counts']['passed']==63 and old37['counts']['passed']==37
    exact=[c for c in tests['cases'] if '::test_original_' in c['id'] and not c['id'].endswith('test_original_action_gap[4]')]
    assert len(exact)==6 and all(c['status']=='passed' for c in exact)
    race=next(c for c in tests['cases'] if '::test_independent_correction_committed_' in c['id'])
    race2=repeat['cases'][0]
    for c in [race,race2]:
        w=c['witness'];assert w['invalidation_committed'] and w['returned_mean_delta_ic'] is not None and w['returned_as_of_head'] is None and w['next_read_mean_delta_ic'] is None
    state=preserve.verify()
    from research.safety_stabilization import binding
    candidate=read('outputs/b4_9_stabilization/v1/candidate_protocol_revision7.json')
    binding.validate(candidate,canonical(candidate))
    older=read('outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    science={k:candidate[k]==older[k] for k in binding.SCIENCE}
    assert all(science.values())
    graph=dict(protocol_hash=canonical(candidate),processing_hash=canonical(candidate['processing']),
        protocol_file_sha256=digest(binding.OUT/'candidate_protocol_revision7.json'),
        code_pins=len(candidate['processing']['code_hashes']),data_pins=len(candidate['processing']['data_hashes']),
        pins_verified=True,library_versions=candidate['processing']['library_versions'],
        frozen_scientific_sections_equal=science,recorder_definition_equal=candidate['recorder']==older['recorder'],
        frozen_model_sha256=state['state']['frozen_model_sha256'],frozen_model_artifact_hash=state['state']['frozen_model_artifact_hash'],
        registered_protocol_revision=4,candidate7_registered=False,approved=False,activated=False,
        registration_readiness='HOLD_SAFETY_ACCEPTANCE_FAIL',
        distinct_future_requirements=['Resolve and validate versioned evaluation read semantics in a separately authorized change','Independent acceptance of exact resulting code/processing binding','Separate protocol registration','Distinct design and passive approvals','Separately authorized start; never backfill'],
        no_registration_approval_or_activation_performed=True)
    save(HERE/'processing_binding_review.json',graph)
    finding=dict(id='C7-ACCEPT-01',severity='MEDIUM',decision='MATERIAL_ACCEPTANCE_FAILURE',
        title='Late durable correction can leave direct evaluation metrics unmarked as an older ledger snapshot',
        code=['research/safety_stabilization/adapter.py:SafetyRecorder.evaluate','research/safety_b495/evaluation.py:evaluate','research/safety_b493/evaluation.py:evaluate'],
        mechanism='evaluate reads events once, then computes from that list. A second authorized scratch recorder can append a semantic invalidation before computation. The returned metrics have neither as_of_ledger_head nor a historical-view marker.',
        scope='Unversioned evaluation presentation; no second outcome, ledger corruption or authorized real operation demonstrated. The old metrics are correct for the earlier snapshot. The safety failure is their unmarked stale presentation.',
        acceptance_criterion='A pre-return correction must suppress current metrics, or the read must explicitly identify its immutable earlier ledger snapshot. This matches the already adopted batch view boundary.',
        witnesses=[race['witness'],race2['witness']],reproductions=2,
        smallest_remedy='Bind every direct evaluate response to the ledger head actually read and document snapshot semantics. If promising current-head semantics, recheck the head and suppress/retry on change before returning. Add the exact interleaving regression. No implementation changed here.')
    ack_analysis=dict(id='C7-ACK-OBSERVATION',acceptance_defect=False,
        initial_stricter_probe='Failed: immediate AuditRejection with exact durable receipt was required by the new test',
        actual='PersistenceUnresolved(intent_persisted=True, business_success_claimed=False), followed by exact durable rejection receipt on explicit retry',
        conclusion='Immediate read recovery is not guaranteed. Explicit uncertainty is permitted by the no-false-success/no-false-absence contract. The original red probe is retained, not xfailed or rewritten.',
        contract_test=ack)
    save(HERE/'findings.json',dict(material_findings=[finding],acknowledgement_observation=ack_analysis))
    categories=[
        ('Historical finality / late history','Independent original prediction and outcome cases pass','test_original_late_history'),
        ('Known action/identity/basis propagation','Original mixed-action/gap case passes; direct evaluation presentation fails under a later committed identity correction','test_original_action_gap; test_independent_correction_committed_during_evaluation_is_not_unmarked_current'),
        ('Batch invalidation/cache reads','Original invalidation and new read interleaving pass with explicit as-of head','test_original_batch_invalidation; test_independent_batch_read_interleaving_has_explicit_snapshot_boundary'),
        ('Intent/rejection persistence','Original intent ACK case passes. Stricter immediate rejection-ACK expectation fails; permitted unknown state and exact retry recovery pass','test_original_intent_ack; ack_contract.xml'),
        ('Atomic initialization / append','Original deterministic window and new three-appender first access pass','test_original_namespace_window; test_independent_three_first_access_appenders'),
        ('Complete calendar including deadline','Retained sealed 63-case coverage; not broadly rerun','test_F03_calendar in retained focused_final.xml'),
        ('Inclusive 180 scheduled slots','Retained slots 179/180/181 and missed/invalid opportunity coverage','test_F05_F06_cap in retained focused_final.xml'),
        ('Terminal snapshot / corrections','New terminal/correction interaction passes; no reopening or extra outcome','test_independent_terminal_snapshot_then_correction_and_censoring_do_not_reopen'),
        ('Pending to censored','Distinct unchanged regression independently passes','test_pending_to_censored_deadline_regression'),
        ('Dependency integrity / OFF approvals','Exact code/data/version pins and model verify; immutable controls and ledger match; retained copied-tampering and OFF rejection regressions','processing_binding_review.json; preservation_final.json; retained 63-case evidence'),
    ]
    save(HERE/'acceptance_test_matrix.json',dict(areas=[dict(area=a,evidence=b,cases=c) for a,b,c in categories],
         original_counterexamples=exact,original_positive_contrast=1,independent_run=tests,repeat=repeat,
         corrected_ack_contract=ack,original_harness_reproduction=harness,
         retained_engineering=old63['counts'],retained_AX2=old37['counts'],
         no_broad_suite_rerun=True,no_production_code_edits=True))
    save(HERE/'harness_conflict_investigation.json',dict(classification='B_DEFECTIVE_OR_INCOMPATIBLE_NEW_AUDIT_HARNESS',candidate7_defect=False,
         reproductions=dict(original=harness['counts'],corrected_original_assertions='PASSED in independent.xml',corrected_write_guard='PASSED in independent.xml'),
         trigger="AX1 write_json opens occupied protected research_protocol.json in exclusive 'x' mode; original audit hook raises PermissionError before OS raises FileExistsError",
         minimal_correction='A new additive runner raises the matching occupied-exclusive-create FileExistsError itself; protected writes remain prohibited. w, a and r+ explicitly remain PermissionError.',
         original_runner_unchanged=True,production_and_original_tests_unchanged=True,original_trace='harness_original.log',diff='harness_correction.diff',
         no_hypothetical_environment_excuse=True,unresolved=False))
    table='\n'.join('| '+a+' | '+b+' | '+c+' |' for a,b,c in categories)
    report(HERE/'ACCEPTANCE_TEST_MATRIX.md',f'''# Candidate7 independent acceptance matrix

| Area | Independent or retained evidence | Case references |
| --- | --- | --- |
{table}

New bounded run: **14 passed, 2 failed, 0 errors, 0 skipped, 0 xfail** (16 cases).
Six original B4.9.6 failing cases pass through candidate7; the seventh imported
case is the other-symbol-gap positive contrast. Original function objects and
parameter marks are unchanged, loaded under private module aliases that select
candidate7 and its sealed protocol. Routing is independently asserted as revision7
and research.safety_stabilization.adapter. All original files remain hash-identical.

Five newly authored interaction probes: three pass; the direct evaluation race
fails; the stricter immediate rejection-ACK recovery expectation fails. Its allowed
uncertainty/retry contract is separately observed passing in one additive case.
One additional routing case, two corrected-harness cases and the unchanged censor
deadline regression also pass. The race-only repeat is **0 passed, 1 failed,
15 deselected**. The independent ACK contract test is **1 passed**. The original
harness reproduction is **0 passed, 1 failed, 53 deselected**. No failures were
marked xfail or removed. Original and repeat results are not pooled as unique tests.

The sealed earlier 63-pass engineering and 37-pass AX2 results remain verified
and are not relabeled as new independent test execution. No broad suite or account/
order suite was run. Python write guards, temporary fixtures and subprocess scratch
connection restrictions isolate all mutations from runtime and protected inputs.
''')
    report(HERE/'FINDINGS_AND_COUNTEREXAMPLES.md',f'''# Independent findings and original counterexamples

**C7-ACCEPT-01, MEDIUM, reproduced twice.** A direct evaluation obtains an event
snapshot. Before its calculation, another authorized QA recorder commits an
identity correction and durable invalidation. Evaluation still returns mean delta
IC **{race['witness']['returned_mean_delta_ic']}**, with neither ledger-head binding
nor view marker. A subsequent read suppresses it (null IC). The two pairs of exact
ledger heads and emitted observations are in findings.json and both XML files.

The old metrics are valid for the earlier ledger snapshot. The defect is their
unversioned presentation after a correction completed before calculation, analogous
to the stale batch-view defect that candidate7 explicitly repaired. This finding
does not claim an altered label, corrupt ledger, unsafe live activation or an
impossible guarantee about corrections arriving after a result is returned.

Smallest correction: bind direct evaluate results to the event-chain head actually
read, state that snapshot boundary, and make consumers treat later heads separately.
If the API promises latest-head metrics, recheck the head and suppress/retry when
it changes. Validate the unchanged deterministic interleaving case. No repair or
next numbered review was launched here; candidate7 implementation is untouched.

All six original B4.9.6 counterexamples now pass unchanged against candidate7:
late history at prediction and outcome; same-symbol mixed-action gap; stale batch
response after invalidation; lost intent ACK attribution; and initialization window
classification. Correct batch views retain their explicit as-of ledger head even
when a later correction commits during the read. A fresh read rejects those metrics.

The second red new probe expected an immediate durable rejection receipt after
its ACK was lost. Actual behavior is explicit PersistenceUnresolved with durable
intent known present and no claimed business success. An independently observed
retry returns the same durable rejection, with exactly one rejection and no outcome.
This is a stricter-test expectation/availability observation, not a second material
safety failure under the explicit-uncertainty contract. The initial failing assertion
and exact stack are retained. Neither unknown persistence nor this red probe is
silently called a passing immediate-recovery result.
''')
    report(HERE/'ISOLATION_HARNESS_CONFLICT.md', '''# Isolation harness conflict: classification B

**B — defective/incompatible audit harness exception semantics; resolved in a new
audit runner.** It is not a candidate7 defect or an unexplained environment issue.

Exact original AX1 assertion and original sealed runner were executed again:
**1 ordinary failure, 53 deselected**. The trace ends with PermissionError:
MISSION_FORBIDS_PROTECTED_WRITE at safe_suite.py line 72. The application writer
uses exclusive create of an already occupied immutable research protocol, and
its unchanged test expects FileExistsError. The audit hook preempts that ordinary
occupied-file error before the OS checks it. The write is rejected in both cases.

The old runner and failing log/XML are preserved. The additive safe_suite_corrected.py
rejects occupied O_CREAT|O_EXCL opens with FileExistsError itself. It permits no
protected write and leaves all other protected opens/mutations blocked. Its new
baseline also protects earlier completion artifacts. The exact correction is in
harness_correction.diff. No production module or original assertion changed.

Corrected-harness regressions: the original AX1 test **passes** and a distinct
protected-file probe **passes**, confirming 'x' raises FileExistsError while 'w',
'a' and 'r+' remain PermissionError and the original bytes remain unchanged.
The broader 1,053/16/7/186 receipt remains historically red and was not rewritten.
''')
    report(HERE/'PROCESSING_BINDING_AND_REGISTRATION_READINESS.md',f'''# Processing binding and registration readiness

Protocol canonical hash: `{graph['protocol_hash']}`.
Processing canonical hash: `{graph['processing_hash']}`.
Frozen Ridge file SHA-256: `{graph['frozen_model_sha256']}`.
Model artifact hash: `{graph['frozen_model_artifact_hash']}`.

All **{graph['code_pins']} code pins**, **{graph['data_pins']} data pins** and
library versions validate. All ten scientific sections match revision4: question,
population, robustness cohort, model, eligibility, schedule, outcome, ranking,
analysis and top10. Recorder definitions match. No weights, universe, 20+5 horizon,
126/180 rule, matched comparison or frozen allocation methodology changed.

**Registration readiness: HOLD, safety acceptance FAIL.** Revision4 remains the
registered local protocol; its active registry still has approval and activation
false. Candidate7 remains unregistered, unapproved and inactive. No registration
package was executed and no old approval was reused. The exact candidate7 binding
above is recorded for reproducibility, not endorsed for prospective use.

After a separately authorized minimal correction, the resulting immutable code/
processing binding would need independent acceptance, separate protocol registration,
distinct design and passive approvals, and a separately authorized start without
backfill. This review performs none of those actions and starts no automatic phase.
Real power-loss durability, privileged compromise and migration of genuine stores
are outside the reviewed scratch/fault-injection scope.
''')
    verdict=dict(schema_version='RAMA_RANK_CANDIDATE7_INDEPENDENT_ACCEPTANCE_V1',decision='FAIL',
        candidate=7,material_finding_ids=[finding['id']],scope='Version-bound evaluation/read safety, five repair areas and retained closed invariants; isolated QA only',
        original_six=dict(passed=6,failed=0),independent_tests=tests['counts'],repeat=repeat['counts'],
        ack_contract=ack['counts'],harness_classification='B_RESOLVED_AUDIT_HARNESS',
        no_candidate_implementation_edits=True,protocol_hash=graph['protocol_hash'],processing_hash=graph['processing_hash'],
        registration='NOT_PERFORMED_NOT_READY',approval='NOT_GRANTED',recorder='OFF_PAUSED',
        reason=finding['title'],smallest_corrective_action=finding['smallest_remedy'],
        no_new_numbered_audit_or_rewrite_launched=True)
    save(HERE/'final_safety_verdict.json',verdict)
    report(HERE/'FINAL_SAFETY_VERDICT.md', '''# RAMA-Rank candidate7 — FAIL

**FAIL — reproducible material evaluation-view defect (C7-ACCEPT-01).** Independent
challenge and repeat both return unmarked old metrics after a durable correction
commits before calculation. The six original B4.9.6 counterexamples are repaired,
and the cache/deadline, concurrent initialization, terminal and binding evidence
does not close this distinct direct-evaluation presentation gap.

The initial bounded challenge is 14 passed / 2 failed. One failure is the material
race; the other is a stricter immediate ACK-recovery expectation whose permitted
uncertainty and exact explicit retry recovery are separately verified (1 passed).
The race repeat fails again. The original isolation-harness failure is independently
reproduced and resolved in an additive audit runner, with two passing regressions.
No failing evidence is suppressed, converted to xfail or reported as passing.

Candidate7 implementation, frozen science and earlier seals remain unchanged.
Registration/approval/activation were not performed and are not recommended on
this failed binding. Recorder remains OFF/paused. The bounded recommendation is
explicit evaluation snapshot/head semantics with a targeted regression, only in
a separately authorized change. No automatic audit/rewrite phase begins here.
''')

    q=read('outputs/rama_x_ax2_evidence/v1/qualification_result.json')
    assert q['remaining_missing_gap_rows']==110 and q['total_recovered_gap_rows']==18
    import csv
    with (AX/'pilot16_qualification.csv').open() as f:stocks=list(csv.DictReader(f))
    with (AX/'eight_session_diagnosis.csv').open() as f:dates=list(csv.DictReader(f))
    stocktable='\n'.join('| '+r['symbol']+' | '+r['gap_content_recovered']+' | '+r['gap_payloads_missing']+' | '+r['source_identity_transitions']+' | '+r['retrospective_actions']+' | 0 |' for r in stocks)
    datetable='\n'.join('| '+r['session']+' | '+r['session_kind']+' | '+r['authoritative_source_id']+' | '+r['recovered_content']+' | '+r['remaining_content_missing']+' |' for r in dates)
    report(AX/'PILOT16_HISTORICAL_QUALIFICATION.md',f'''# Updated fixed 16-stock qualification

| Symbol | Recovered gap content | Still missing payloads | Observed ISIN transitions | Retrospective action records | Qualified rows |
| --- | ---: | ---: | ---: | ---: | ---: |
{stocktable}

Each stock has 1,733 scheduled positions and 1,725 original raw records. The exact
27,728 symbol/date qualification records are in per_stock_per_date_qualification.csv;
all 128 gap requests are in pilot_gap_qualification_128.csv. The 110 remaining
payload positions are separately enumerated. No stock or period was chosen after
viewing outcomes. These are fixed surviving names, not a delisting-complete or
historically investible full-NSE universe.

Six HDFCBANK records were overlooked by the earlier narrow recovery manifest:
outputs/b4/v1/acquisition.json authenticates its successful daily response. All
six actual OHLCV values, source hashes and 2026 observation times are exported
without editing the old AX2 panel. Together with INFY/ICICIBANK, that gives 18
unique gap contents, 6 per stock on the six dates from 2019 onward. All available
versions agree. The old sealed 12/116 result is retained as its narrower search
result; this additive manifest now establishes 18/110.

The original 27,600 raw rows remain untouched. Four existing local NSE-format
archives corroborate 64/64 sampled pilot OHLC/volume/ISIN rows, without assigning
historical availability from today's bytes. The 150 retrospective action records
and five source-observed ISIN transitions are explicitly scope-unqualified in
separate registers. They can support conservative retrospective exclusion, not
future-known predictor facts or complete action absence.

Every row retains explicit missing version/availability, effective identity,
price/share-volume unit continuity, complete action scope and completion-availability
reasons. Additional row reasons distinguish insufficient 190-close warmup, missing
21-slot volume content, observed transitions, known action dates, missing outcome
content and endpoints outside the panel. Content-window diagnostics do not imply
that all 190 returns must be nonmissing: the frozen baseline retains its 126-valid
history rule. No qualification rule was tightened or loosened to claim execution.
''')
    report(AX/'EIGHT_SESSION_CALENDAR_AND_SOURCE_DIAGNOSIS.md',f'''# Eight disputed sessions: genuine sessions, missing annual-source coverage

| Session | Kind | Source record | Pilot content recovered | Payloads still missing |
| --- | --- | --- | ---: | ---: |
{datetable}

All eight are genuine special sessions; **none is a verified exchange non-session**.
The complete annual source is empty across all symbols/series on each date, so
local EQ filtering or pilot symbol mapping cannot explain that whole-day absence.
Individual stock trading/existence is asserted only where actual observations are
available; the 128 requested positions are not fabricated evidence that every
stock necessarily traded. Historical identity/unit questions remain separate.

NSE notices: [2017](https://nsearchives.nseindia.com/content/circulars/CMTR33746.pdf),
[2019](https://nsearchives.nseindia.com/content/circulars/CMTR39612.pdf),
[2020 Muhurat](https://nsearchives.nseindia.com/content/circulars/CMTR46230.pdf),
[2021](https://archives.nseindia.com/content/circulars/CMTR50050.pdf),
[2022](https://archives.nseindia.com/content/circulars/CMTR54023.pdf),
[2023](https://nsearchives.nseindia.com/content/circulars/CMTR59124.pdf).
These distinguish normal holiday closure from live special-session exceptions.

For 2018, the original NSE circular remains inaccessible. The authenticated
[CSE notice](https://www.cse-india.com/upload/cse_notice/Muhurat_Trading_Session_on_account_of_Diwali1.htm)
specifies NSE cash settlement 2018211 for November 7 and the session schedule.
For budget Saturday 2020-02-01, CMTR43290 also remains inaccessible; the
[NSE-hosted issuer announcement](https://nsearchives.nseindia.com/corporate/SUPPETRO_16032020140431_Supreme.pdf)
section 9.2 reports actual NSE trading on that date. This corroborates the session,
not pilot prices, a general archive publication time or corporate-action completeness.

The publisher's XBOM calendar filter is a plausible upstream explanation; its
installed-library reproduction is retained. Original ETL logs and runtime vintage
are unavailable, so no exact fetch/deletion-stage causal proof is claimed. No live
day is relabeled a holiday and no prior calendar or sealed protocol is modified.
''')
    report(AX/'ACQUISITION_AND_PROVENANCE.md', '''# Verified routes, actual recovery and bounded access results

The concrete acquisition result is **six additional local HDFCBANK gap rows**,
authenticated by the original success receipt, response hash and exact candle
contents. The staging directory stores all 18 unique recovered gap rows and every
available response version, while preserving actual 2026 observation times.
No newly retrieved market payload and no point-in-time qualification is claimed.

source_provenance_manifest.json binds 15 structured source observations with
verified URLs, access times, method, scope and SHA-256 of each local capture.
These are paraphrased inspection records, **not original PDF/HTML byte captures**;
original-file hashes are explicitly null. This distinction avoids inventing byte
authentication from a remote text view. Calendar notices are separate from OHLCV.

The direct HTTPS download probe failed DNS resolution in this restricted local
environment. The web tool could inspect official notices and documentation, but
the single targeted November 2023 ZIP and CSV attempts supplied no usable payload.
Those failures are not labeled HTTP 404, missing exchange data or source denial of
rights, because the tool provided no reliable HTTP status. No bypass, repeated
scraping, unrelated bulk archive download or authentication material was used.

Verified routes:

- [NSE historical reports](https://www.nseindia.com/all-reports): select historical
  CM legacy bhavcopy for the eight exact identifiers in the prepared request.
- [NSE historical data service](https://www.nseindia.com/static/market-data/eod-historical-data-subscription):
  authoritative product/specification and requirements contact. Delivery/version
  guarantees must be confirmed; no subscription, payment or contact was made.
- [NSE data dictionary](https://archives.nseindia.com/content/press/Data_details_CM.pdf):
  defines official close and share quantity, plus symbol/series masters. General
  field semantics do not prove provider-panel adjustment or source vintage.
- [Listed-company actions](https://www.nseindia.com/companies-listing/corporate-filings-actions)
  and [announcements](https://www.nseindia.com/companies-listing/corporate-filings-announcements):
  request dated action exports and original dissemination/revision records.
- [Security/symbol changes](https://www.nseindia.com/static/market-data/securities-available-for-trading):
  current files need historical effective scope before use as continuity evidence.
- [Upstox V3 historical candles](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/):
  documented content/schema alternative matching archived receipts, without a
  historical release-vintage or unadjusted-unit guarantee. No API call was made.

The manifest never labels generated archive-path guesses as verified successful
download links. It provides verified UI/service routes and exact report identifiers.
Existing private-use and source-term limits are retained; no rights are inferred
from an accessible URL.
''')
    report(AX/'EXACT_MISSING_INPUTS_AND_NEXT_ACTION.md', '''# Exact remaining inputs and one next action

Remaining OHLCV payload positions: **110**, listed by symbol/date and legacy report
identifier in still_missing_payloads_110.csv. There are 16 each on 2017-10-19 and
2018-11-07, and 13 each on the six later special sessions. Eighteen positions have
actual later content. All 128 still lack complete historical availability and
identity/unit/action qualification; finding a payload does not close those gates.

Across the unchanged 27,728-position pilot grid, no accepted original-release or
historical observation/publication bound ties the supplied price/volume version
to decision cutoffs. Dated identity and share/price units, complete action scope
and completion/availability evidence remain incomplete. Five observed ISIN changes
are listed separately. No original personal download timestamp is intrinsically
required: an independently supported conservative bound tied to the historical
source version/revision policy can qualify.

**One highest-priority next action:** use the prepared ACQUISITION_REQUEST.txt with
NSE's verified historical-data requirements contact. Ask first whether original
release versions or source-specific historical release/revision certification can
be supplied for the exact frozen 16-stock 2017–2023 panel, including the eight
report identifiers and dated security/unit/action annex. Another current snapshot
without that certification would not unblock the experiment. The request is
complete and has not been sent; no contact or purchase is performed by this mission.

The 110-row payload attachment and 27,728-row qualification attachment make the
request measurable. Stop if the provider cannot supply release/version and scope
evidence; do not infer historical availability from the request response date.
''')
    report(AX/'FINAL_SCIENTIFIC_VERDICT.md', '''# RAMA-X AX2 — BLOCKED BY EXACT DATA REQUIREMENTS

Historical pilot qualification remains **0/16 stocks, 0 historical observations**.
B2/V1 historical model fits **0/0**, matched out-of-sample predictions **0**,
incremental Spearman IC **unavailable**, dependence-aware uncertainty **unavailable**,
net cost/turnover alpha evidence **unavailable**. The frozen specification and
registry predate any historical fit and remain byte-identical, with input_gate_passed
false. No estimator was constructed or historical fit attempted in this mission.

Concrete evidence progress: eight special sessions independently supported;
six overlooked HDFCBANK contents recovered locally; total recovered gap contents
**18**, remaining missing contents **110**; 64/64 sampled local archive rows match
OHLC/volume/ISIN. The exact 16-stock/date qualification, action/identity scope,
source provenance and ready acquisition request are delivered. New evidence checks:
**6 passed, 0 failed/skipped/xfail**. Prior AX2 **37 passed** is retained without
repetition; its 12/116 accounting is superseded only by this additive broader
local-source search, not by rewriting its sealed records.

All essential historical availability/version, effective identity, raw-price/share-
volume, complete action and completion-availability gates still need accepted
evidence. No later source timestamp was backdated, no missing volume invented and
no artificial outcome-selected subset introduced. The 16 surviving names and
previously exposed periods remain limitations. General calendar/unit documentation
and content corroboration are not a full source-vintage certificate. No new alpha,
net tradability or challenger-promotion claim is justified. The concrete next action
is the bounded original-release/revision and scope request described in the packet.
''')
    save(AX/'scientific_verdict.json',dict(q,new_evidence_tests=data['counts'],
        shared_preservation_receipt='outputs/rama_rank_acceptance/v1/preservation_final.json',
        source_provenance='source_provenance_manifest.json',next_request='ACQUISITION_REQUEST.txt'))
    save(HERE/'regression_reconciliation.json',dict(new_independent=tests['counts'],repeat=repeat['counts'],ack_contract=ack['counts'],
        original_harness=harness['counts'],original_harness_deselected=53,repeat_deselected=15,new_data_evidence=data['counts'],
        retained_engineering=old63['counts'],retained_AX2=old37['counts'],
        retained_broad=dict(passed=1053,failed=16,xfail=7,deselected=186,
            ordinary_old_candidate_counterexamples=11,historical_account_baseline_mismatches=4,audit_harness_conflicts=1),
        original_harness_conflict_independently_reproduced_and_resolved=True,
        distinct_material_candidate7_findings=1,stricter_ack_test_expectation_failure_retained=True,
        counts_are_per_run_not_pooled=True,no_broad_suite_repeated=True))

    final=preserve.verify()
    save(HERE/'preservation_final.json',final)
    save(AX/'preservation_final.json',final)
    report(HERE/'PRESERVATION_AND_OFF_STATE.md',f'''# Independent preservation and OFF state

**{final['protected']['matched']}/{final['protected']['total']} protected files match**,
including all 5,610 original protected files and previously completed mission
artifacts. **130/130 runtime files** match, and the runtime file set is unchanged.
Every old completion receipt and source binding included at the independent
baseline remains unchanged. Candidate7 production code was not rewritten.

Genuine ledger chain independently recomputed: **47 events**, **0 predictions**,
**0 outcomes**, head `{final['state']['ledger']['head']}`. No WAL/SHM/journal sidecar
is present. SQLite inspection uses read-only immutable mode and query_only.
All active account database hashes, including the previously app-modified b0
database, match this mission's unchanged baseline; exact hashes are in the JSON.
No historical account hash was restored or a prior baseline rebased.

Registered protocol, Ridge file/artifact hashes, registry references, design/passive
approval references and first-signal references are unchanged. All relevant recorder
configs are OFF/paused with null approvals/start references. Candidate7 remains
unregistered/unapproved/inactive. The non-QA write prohibition is unchanged.
Environment-file metadata matches; secret contents were not read or hashed.

The original broad suite remains 1,053 passed, 16 ordinary failures, 7 legacy xfails,
186 deselected. Eleven failures target preserved older candidates, four compare
historical account baselines, and one is the now-reproduced audit-runner exception
conflict. New independent failures are reported separately and not called legacy.
No broad account/order or trading path was executed.
''')
    seal(STAGE)
    seal(AX,[STAGE/'completion_receipt.json'])
    seal(HERE,[AX/'completion_receipt.json'])
    for folder in [STAGE,AX,HERE]:
        receipt=json.loads((folder/'completion_receipt.json').read_text())
        assert not preserve.compare(receipt['sha256'])['mismatches']
    print(json.dumps(dict(rank_verdict='FAIL',rank_tests=tests['counts'],race_repeat=repeat['counts'],ack_contract=ack['counts'],
        ax2_verdict=q['scientific_verdict'],new_evidence_tests=data['counts'],recovered=18,missing=110,
        protected=final['protected'],runtime=final['runtime'],ledger=final['state']['ledger'],seals_verified=True),indent=2))


if __name__=='__main__':main()
