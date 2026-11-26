"""One-shot additive engineering reports/seal; never registers or activates."""
import importlib.util
import json
import sqlite3
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('_SNAPSHOT_PRESERVATION',ROOT/'outputs/rama_rank_acceptance/v1/preservation.py')
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
read,digest,sha=checks.read,checks.digest,checks.canonical


def save(name,value):
    path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')


def results(path):
    counts=Counter(passed=0,failed=0,errors=0,xfail=0,skipped=0);cases=[]
    for c in ET.parse(path).iter('testcase'):
        skipped=c.find('skipped');failure=c.find('failure');error=c.find('error')
        status='failed' if failure is not None else 'errors' if error is not None else 'xfail' if skipped is not None and skipped.get('type')=='pytest.xfail' else 'skipped' if skipped is not None else 'passed'
        counts[status]+=1;props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        cases.append(dict(id=c.get('classname')+'::'+c.get('name'),status=status,
                          witness=json.loads(props['independent_witness']) if 'independent_witness' in props else None,
                          snapshot=json.loads(props['snapshot_witness']) if 'snapshot_witness' in props else None))
    return dict(counts=dict(counts),cases=cases,xml_sha256=digest(path))


def preservation():
    before=read('outputs/rama_rank_snapshot_repair/v1/before.json')
    files=checks.compare(before['files']);runtime=checks.compare(before['runtime']);state=checks.state()
    assert not files['mismatches'] and not runtime['mismatches'] and state==before['state']
    assert set(before['runtime'])=={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()}
    return dict(recorded_at=datetime.now(timezone.utc).isoformat(),protected=files,runtime=runtime,
        original_protected_count=before['original_protected_count'],state=state,prior_seals_unchanged=True,
        account_database_hashes={p:h for p,h in before['runtime'].items() if p.endswith(('.sqlite3','.db','.sqlite'))},
        runtime_file_set_unchanged=True,RAMA_X_sources_rules_and_sealed_evidence_unchanged=True,
        candidate7_implementation_unchanged=True,environment_contents_not_read_or_hashed=True,
        protected_manifest_sha256=digest(OUT/'before.json'))


def example(name,value):
    from research.safety_snapshot.evaluation import verify_receipt
    path=Path(value['evaluation_snapshot']['ledger_file']).resolve()
    assert path.is_relative_to(Path('/tmp/rama_c8_final_focused').resolve())
    count=value['evaluation_snapshot']['ledger_events']
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as conn:
        conn.row_factory=sqlite3.Row;conn.execute('PRAGMA query_only=ON')
        rows=[dict(r) for r in conn.execute('SELECT * FROM events ORDER BY seq LIMIT ?', (count,))]
    for r in rows:r['payload']=json.loads(r['payload'])
    assert verify_receipt(value,rows)
    save('examples/'+name+'_receipt.json',value)
    save('examples/'+name+'_event_prefix_SYNTHETIC_ONLY.json',rows)
    return dict(receipt='examples/'+name+'_receipt.json',prefix='examples/'+name+'_event_prefix_SYNTHETIC_ONLY.json',
        snapshot_id=value['evaluation_snapshot_id'],as_of_head=value['as_of_ledger_head'],
        result_sha256=value['evaluation_result_sha256'],view=value['view'],retry_required=value['retry_required'])


def main():
    old=results(OUT/'before_race.xml');after=results(OUT/'focused_final.xml')
    harness=results(OUT/'harness_original.xml');smoke=results(OUT/'smoke.xml')
    assert old['counts']==dict(passed=0,failed=1,errors=0,xfail=0,skipped=0)
    assert harness['counts']==dict(passed=0,failed=1,errors=0,xfail=0,skipped=0)
    assert after['counts']==dict(passed=82,failed=0,errors=0,xfail=0,skipped=0),after['counts']
    regressions=[c for c in after['cases'] if 'test_candidate8_regressions::' in c['id']]
    targeted=[c for c in after['cases'] if 'test_snapshot_repair::' in c['id']]
    assert len(regressions)==63 and len(targeted)==19
    originals=['test_A1_late_history[prediction]','test_A1_late_history[outcome]','test_A2_mixed_action_gap[0]',
        'test_A3_batch_invalidation','test_A4_intent_ack','test_A5_namespace_race']
    assert all(any(c['id'].endswith('::'+n) and c['status']=='passed' for c in regressions) for n in originals)
    before_witness=old['cases'][0]['witness']
    after_case=next(c for c in targeted if c['id'].endswith('::test_exact_independent_race'))
    after_witness=after_case['witness']
    assert before_witness['returned_mean_delta_ic'] is not None and before_witness['returned_as_of_head'] is None
    assert after_witness['returned_mean_delta_ic'] is None and after_witness['returned_as_of_head']==after_witness['snapshot_head']
    assert after_witness['returned_view']=='STALE_OR_INVALID_REQUIRES_RETRY'
    stable=next(c['snapshot'] for c in targeted if c['id'].endswith('::test_receipt_repeat_restart_and_no_evaluation_writes'))
    concurrent=next(c['snapshot'] for c in targeted if c['id'].endswith('::test_threaded_correction_during_calculation_requires_retry'))
    examples=dict(stable=example('stable',stable),concurrent_correction=example('concurrent_correction',concurrent))
    from research.safety_snapshot import binding
    proposal=read(OUT/'candidate_protocol_revision8.json');binding.validate(proposal,sha(proposal))
    parent=read(binding.PARENT);registered=read('outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    science={k:proposal[k]==parent[k]==registered[k] for k in binding.SCIENCE}
    assert all(science.values()) and proposal['recorder']==parent['recorder']==registered['recorder']
    c=read(OUT/'candidate_recorder_OFF.json')
    assert c['mode']=='OFF' and c['paused'] and all(c.get(k) is None for k in ['design_approval','passive_approval','review_ack','first_signal'])
    assert digest(c['protocol_file'])==c['protocol_sha256'] and c['protocol_hash']==sha(proposal)
    assert c['processing_hash']==sha(proposal['processing'])
    assert not any(proposal['safety_candidate'][k] for k in ['registered','approved','activation'])
    pins=dict(protocol_hash=sha(proposal),processing_hash=sha(proposal['processing']),parent7_hash=sha(parent),
        protocol_file_sha256=digest(OUT/'candidate_protocol_revision8.json'),
        code_pins=checks.compare(proposal['processing']['code_hashes']),data_pins=checks.compare(proposal['processing']['data_hashes']),
        scientific_sections_equal=science,recorder_definition_equal=True,model=proposal['model'],
        versions=proposal['processing']['library_versions'],registered=False,approved=False,activated=False,
        registration_assessment='INACTIVE_PROCESSING_PROPOSAL_PENDING_ONE_BOUNDED_INDEPENDENT_ACCEPTANCE_CHECK',
        local_proposal_timestamp_is_not_production_registration=True)
    save('binding_assessment.json',pins)
    trace=dict(schema_version='RAMA_EVALUATION_RACE_REPAIR_TRACE_V1',before=before_witness,after=after_witness,
        original_test_file='outputs/rama_rank_acceptance/v1/test_independent_acceptance.py',
        original_test_sha256=digest(ROOT/'outputs/rama_rank_acceptance/v1/test_independent_acceptance.py'),
        body_unchanged=True,after_routing='Same function object and calculation hook; only private fixture class/binding route to candidate8',
        before_xml='before_race.xml',before_log='before_race_completed.log',after_xml='focused_final.xml',
        trace=['Read chain-verified event prefix/head','Capture expected and observed dependencies, time/calendar/control bindings',
               'Second isolated recorder commits correction/invalidation','Unchanged scientific function calculates using detached old prefix',
               'Post-calculation evidence and ledger-head checks detect advance','Return hashed snapshot receipt, suppressed metrics and explicit retry'],
        examples=examples)
    save('race_before_after.json',trace)
    # Large full example receipts are separate verifiable artifacts; the compact
    # test receipt retains case IDs and ordinary witnesses without pooling runs.
    save('test_receipt.json',dict(final=after['counts'],candidate7_regressions_replayed_on8=63,targeted=19,
        six_prior_counterexamples=dict(passed=6,failed=0,cases=originals),
        cases=[{k:v for k,v in case.items() if k!='snapshot'} for case in after['cases']],
        original_race=old['counts'],original_race_deselected=15,smoke=smoke['counts'],smoke_deselected=17,
        original_harness=harness['counts'],original_harness_deselected=53,
        harness_corrected_cases=['test_harness_occupied_file','test_harness_original_assertions'],
        no_broad_suite_rerun=True,duplicate_probe_runs_not_pooled=True,
        startup_error_log='before_race.log: runner creation had not completed; no tests executed; actual result is before_race_completed.log'))
    save('harness_reconciliation.json',dict(classification='B_AUDIT_HARNESS_EXCEPTION_CONFLICT',
        original_failure_reproduced=True,original_failure_trace='harness_original.log',
        exact_trigger="Exclusive 'x' create of occupied immutable AX1 protocol expects FileExistsError; old hook preempts with PermissionError",
        candidate_defect=False,corrected_runner_source='outputs/rama_rank_acceptance/v1/safe_suite_corrected.py',
        corrected_runner_sha256=digest(ROOT/'outputs/rama_rank_acceptance/v1/safe_suite_corrected.py'),
        used_runner_sha256=digest(OUT/'safe_suite.py'),runner_bytes_identical=True,
        corrected_original_test_and_protected_write_guard_passed=True,
        earlier_original_logs_and_reports_retained=True,no_AX1_or_AX2_rule_or_source_changes=True))
    assert digest(OUT/'safe_suite.py')==digest(ROOT/'outputs/rama_rank_acceptance/v1/safe_suite_corrected.py')
    preservation_result=preservation();save('preservation_final.json',preservation_result)
    report('CHANGELOG.md', '''# Targeted evaluation snapshot repair

Candidate8 adds only research/safety_snapshot/ and this additive output namespace.
It subclasses the sealed candidate7 recorder, overrides revision binding/preflight
version metadata, and wraps direct evaluate. The prior writer, atomic storage,
calendar, lifecycle, correction propagation and scientific functions are reused
without edits. Candidate7 and all RAMA-X code/data/reports/rules remain unchanged.

Each direct evaluation identifies a chain-verified event prefix/head, protocol and
processing hashes, evaluation time, calendar/configuration binding, expected input
dependency fingerprint and actual pre-calculation byte observations. It returns a
snapshot ID and a content hash over the result. The optional receipt verifier also
checks a supplied ledger prefix against its recorded head/count/hash.

After calculation, source/control/code/data observations and the ledger head are
checked again. Changed or unavailable validation suppresses top-level and per-date
current metrics and formal inference and requires explicit retry. Initial read or
calculation failure raises a typed retry exception with no claimed business success.
There is no evaluation cache. Successful reads are always explicitly historical
as of their identified snapshot, even on a quiet ledger; there is no latest-head
CURRENT promise and no claim that nothing changes after the final observation.

Frozen terminal primary content remains byte-for-byte historical data, separately
labeled. Correction or unavailable validation cannot mutate/reopen that sample or
promote its archived statistics into current inference. No new evaluation event
is appended to either scratch or genuine ledgers.
''')
    report('RACE_BEFORE_AFTER.md',f'''# Exact independent race: before and after

Before: the unchanged independent acceptance test fails against sealed candidate7.
A second scratch recorder commits an identity correction between event capture and
calculation. Returned mean delta IC is **{before_witness['returned_mean_delta_ic']}**,
with no as-of head or view marker; the next read returns null. Exact chain heads,
the stack and witnesses are retained in before_race.xml/before_race_completed.log.

After: the **same unchanged function object** passes through the new candidate8
fixture/binding. The wrapper still uses the exact inherited calculation boundary
that the adversary intercepts. It detects the ledger advance and returns **null
current IC**, view **STALE_OR_INVALID_REQUIRES_RETRY**, and the exact original
snapshot head. This is an engineering repair result, not an independent safety PASS.

The real-thread variant also passes. Repeat/restart and missing-source restoration
checks pass without appending evaluation events or returning a cached old metric.
Verifiable stable/stale example receipts and their synthetic ledger prefixes are
in examples/. Snapshot and result hashes detect content changes; they are not
digital signatures or independent source-authenticity certificates.

Processing hash: `{pins['processing_hash']}`.
Protocol canonical hash: `{pins['protocol_hash']}`.
Exact compact before/after evidence: race_before_after.json.
''')
    report('TEST_AND_HARNESS_RECEIPT.md', '''# Focused regression and harness evidence

Final developer run: **82 passed, 0 failed, 0 errors, 0 skipped, 0 xfail**.
It comprises **63 previously passing candidate7 focused regressions replayed on
candidate8**, including all six original B4.9.6 counterexamples, and **19 targeted
snapshot/acceptance/harness checks**. Calendar/deadline, 180-slot inclusion,
correction invalidation, source pins, terminal freeze and lost-ACK contracts remain
covered. Thread/process mutations use isolated stores and source fixtures only.

The candidate7 regression copy changes only fixture/import/subprocess routing,
the candidate filename/revision assertion and the copied-runtime parent filename.
All scientific/safety assertions remain. The exact diff and transformation list
are retained. The original independent evaluation-race body is not changed at all.
The known overly strict immediate rejection-ACK expectation was not silently added
as a passing contract: its old red evidence is retained; the accepted explicit-
uncertainty/explicit-retry contract is replayed unchanged instead.

Before repair: **1 ordinary race failure, 15 deselected**. Smoke: **2 passed,
17 deselected**, overlapping final cases and not pooled. A startup log records a
runner-creation timing error before any tests ran; it is not an application failure
or a completed result. The subsequent completed before-race run is authoritative.

The earlier harness conflict independently reproduces: **1 ordinary failure,
53 deselected**, PermissionError from the old protected-write hook before the OS
occupied-exclusive-create FileExistsError. Classification remains B, audit harness
exception incompatibility. The prior corrected runner is copied byte-identically;
it rejects occupied exclusive create with FileExistsError while all other protected
writes remain denied. Both exact original AX1 assertion and distinct protected-
write regression pass in the final run. Earlier logs, runner and reports are sealed
and unchanged. No RAMA-X research or qualification rule was modified.

No broad suite, account/order path or market research run was executed. The older
broad-suite failures and expected legacy failures remain in their original receipts.
This task makes no new claim that those preserved historical suites are green.
''')
    report('PRESERVATION_AND_BINDING.md',f'''# Preserved state and inactive binding assessment

**{preservation_result['protected']['matched']}/{preservation_result['protected']['total']}
protected files match**, including all original 5,610 plus prior completed
acceptance/evidence artifacts. **130/130 runtime files** and the complete runtime
file set match. All old seals, account database hashes, registered protocol,
approval references and candidate7 implementation bytes match the new before-manifest.
RAMA-X source, frozen AX2 specification, data and scientific gates are unchanged.

Genuine ledger: **47 events, 0 predictions, 0 outcomes**, verified chain head
`{preservation_result['state']['ledger']['head']}`. Recorder remains **OFF/paused**.
No genuine writer, broker order, account modification or prospective backfill ran.
Environment-file metadata matches; secret contents were not read or hashed.

Frozen Ridge file SHA-256:
`{preservation_result['state']['frozen_model_sha256']}`.
Candidate8 canonical protocol hash: `{pins['protocol_hash']}`.
Candidate8 processing hash: `{pins['processing_hash']}`.
Model, ten scientific sections and recorder definitions match candidate7 and
registered revision4. Exact code/data/library pins validate. The new proposal's
local timestamp does not mean registration.

Candidate8 is **inactive, unregistered, unapproved, not independently accepted**.
Its example config is OFF/paused, null design/passive approvals and null start.
The inherited non-QA write prohibition remains in force. All new tests are developer
verification; independent safety acceptance is explicitly pending. No earlier
approval can authorize this new processing hash and none was reused.
''')
    report('ONE_BOUNDED_ACCEPTANCE_HANDOFF.md', f'''# One bounded independent acceptance check — handoff only

Review only the C7-ACCEPT-01 direct-evaluation snapshot repair at protocol
`{pins['protocol_hash']}` / processing `{pins['processing_hash']}`.
Verify the sealed unchanged candidate7 failure and the new source/binding diff.
Confirm the original race function actually uses candidate8 fixtures and the
inherited calculation hook. Challenge head advance, source/control dependency
change, unavailable final validation, initial read/calculation failure, repeated
reads and restart. Check that receipt IDs/fingerprints/result hashes and an actual
ledger prefix verify, and tampering is detected.

Confirm that quiet results are explicitly historical as of the recorded head,
never unqualified CURRENT. Changed/unavailable cases must suppress current metrics
and require retry. Check the distinction between immutable frozen terminal content
and current formal inference, and that corrections never reopen collection.
Inspect the 63-case rerouting diff and six original counterexample results. Reuse
completed unrelated regression receipts; do not start a broad new audit or data phase.

Reproduction (new output names and a fresh /tmp basetemp are required):

```sh
PYTHONDONTWRITEBYTECODE=1 RAMA_SAFE_PATHS='outputs/rama_rank_snapshot_repair/v1/test_candidate8_regressions.py outputs/rama_rank_snapshot_repair/v1/test_snapshot_repair.py' RAMA_SAFE_BASETEMP=/tmp/rama_c8_independent_acceptance RAMA_SAFE_RECEIPT=independent_selection.json RAMA_SAFE_XML=independent.xml .venv/bin/python outputs/rama_rank_snapshot_repair/v1/safe_suite.py -vv -p no:cacheprovider
```

Keep all stores/fixtures in scratch space. Preserve all existing outputs and seals.
The runner uses an exclusive selection receipt, so a repeated invocation must use
new names. This command is a handoff and was **not** launched as another phase.
An independent decision must state scope and limitations; developer tests do not
constitute independent PASS. No registration, approval, activation, broker path or
RAMA-X work is included. If accepted later, operational steps still require their
separate exact binding and approvals; no automatic continuation follows.
''')
    save('engineering_completion.json',dict(status='TARGETED_REPAIR_VERIFIED_DEVELOPER_TESTS_ONLY',candidate=8,
        independent_acceptance='PENDING_ONE_BOUNDED_CHECK_NOT_CLAIMED',test_counts=after['counts'],
        regressions=63,targeted=19,original_six_passed=6,original_race_reproduced=old['counts'],
        race_after='PASSED_UNCHANGED_ASSERTIONS_NULL_CURRENT_METRICS_EXPLICIT_SNAPSHOT_AND_RETRY',
        protocol_hash=pins['protocol_hash'],processing_hash=pins['processing_hash'],
        registered=False,approved=False,activated=False,recorder='OFF_PAUSED',
        preserved=preservation_result,one_acceptance_handoff='ONE_BOUNDED_ACCEPTANCE_HANDOFF.md',
        work_stopped_after_specific_repair=True))
    # Additive seal includes new implementation, never overwrites an old receipt.
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json']
    paths+=list((ROOT/'research/safety_snapshot').glob('*.py'))
    mapping={str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)}
    save('completion_receipt.json',dict(schema_version='RAMA_SNAPSHOT_REPAIR_ADDITIVE_SEAL_V1',
        sha256=mapping,manifest_hash=sha(mapping),independent_safety_PASS=False,
        recorded_at=datetime.now(timezone.utc).isoformat(),no_registration_or_approval=True))
    assert not checks.compare(mapping)['mismatches']
    print(json.dumps(dict(tests=after['counts'],candidate=8,protocol_hash=pins['protocol_hash'],processing_hash=pins['processing_hash'],
        protected=preservation_result['protected'],runtime=preservation_result['runtime'],ledger=preservation_result['state']['ledger'],
        independent_acceptance='PENDING_NOT_CLAIMED',seal_bindings=len(mapping)),indent=2))


if __name__=='__main__':main()
