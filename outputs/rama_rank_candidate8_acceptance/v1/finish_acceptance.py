"""Exclusive independent reports and seal. No repair, registration or activation."""
import hashlib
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


def read(path):return json.loads((ROOT/path).read_text())
def digest(path):
    h=hashlib.sha256()
    with (ROOT/path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def sha(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def compare(files):
    wrong=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(p)!=h]
    return dict(total=len(files),matched=len(files)-len(wrong),mismatches=wrong)


def cases(path):
    counts=Counter(passed=0,failed=0,errors=0,xfail=0,skipped=0);rows=[]
    for c in ET.parse(ROOT/path).iter('testcase'):
        skip=c.find('skipped');failure=c.find('failure');error=c.find('error')
        state='failed' if failure is not None else 'errors' if error is not None else 'xfail' if skip is not None and skip.get('type')=='pytest.xfail' else 'skipped' if skip is not None else 'passed'
        counts[state]+=1;props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        witness=props.get('acceptance_witness',props.get('independent_witness'))
        rows.append(dict(id=c.get('classname')+'::'+c.get('name'),state=state,witness=json.loads(witness) if witness else None))
    return dict(path=str(path),sha256=digest(path),counts=dict(counts),cases=rows)


def preservation(before):
    files=compare(before['files']);runtime=compare(before['runtime'])
    assert not files['mismatches'] and not runtime['mismatches']
    assert set(before['runtime'])=={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()}
    p=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    assert not any(Path(str(p)+s).exists() for s in ['-wal','-shm','-journal'])
    with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON')
        rows=[dict(r) for r in c.execute('SELECT * FROM events ORDER BY seq')]
    head='0'*64;types={};mode=None
    for i,r in enumerate(rows,1):
        payload=json.loads(r['payload']);body={k:r[k] for k in ['seq','event_key','kind','created_at']};body.update(payload=payload,previous_hash=head)
        assert r['seq']==i and r['previous_hash']==head and sha(body)==r['record_hash']
        head=r['record_hash'];types[r['kind']]=types.get(r['kind'],0)+1
        if r['kind']=='MODE':mode=payload
    ledger=dict(events=len(rows),head=head,types=types,mode=mode,predictions=0,outcomes=0)
    assert not any('PREDICTION' in k or 'OUTCOME' in k for k in types)
    assert ledger==before['ledger'] and len(rows)==47 and mode['mode']=='OFF'
    controls={p:read(p) for p in before['controls']};assert controls==before['controls']
    for c in controls.values():
        assert c['mode']=='OFF' and c['paused'] and all(c.get(k) is None for k in ['design_approval','passive_approval','first_signal','review_ack'])
        assert digest(c['protocol_file'])==c['protocol_sha256']
    registry=read('outputs/b4_9_1/v1/active_registry.json');assert registry==before['active_registry'] and registry['approval'] is registry['activation'] is False
    for ref in [registry['protocol'],registry['config'],registry['calendar']]:assert digest(ref['file'])==ref['sha256']
    model=before['model'];assert digest(model['file'])==model['file_sha256']
    e=(ROOT/'.env').stat();meta=dict(mode=e.st_mode,size=e.st_size,mtime_ns=e.st_mtime_ns,inode=e.st_ino);assert meta==before['env_metadata']
    return dict(recorded_at=datetime.now(timezone.utc).isoformat(),protected=files,runtime=runtime,ledger=ledger,
        account_database_hashes={p:h for p,h in before['runtime'].items() if p.endswith(('.db','.sqlite3','.sqlite'))},
        controls=controls,active_registry_unchanged=True,model_sha256=model['file_sha256'],
        runtime_file_set_unchanged=True,all_prior_seals_and_production_sources_unchanged=True,
        environment_metadata_unchanged=True,secret_contents_not_read_or_hashed=True)


def main():
    b=read(OUT/'before.json')
    run=cases(OUT/'independent.xml');repeat=cases(OUT/'torn_control_repeat.xml');old=cases(OUT/'original7.xml')
    assert run['counts']==dict(passed=8,failed=1,errors=0,xfail=0,skipped=0)
    assert repeat['counts']==dict(passed=0,failed=1,errors=0,xfail=0,skipped=0)
    assert old['counts']==dict(passed=0,failed=1,errors=0,xfail=0,skipped=0)
    race8=next(c for c in run['cases'] if c['id'].endswith('::test_original_race_unchanged'))
    assert race8['state']=='passed' and race8['witness']['returned_mean_delta_ic'] is None
    assert race8['witness']['returned_as_of_head']==race8['witness']['snapshot_head']
    defect=next(c for c in run['cases'] if c['state']=='failed')
    assert 'configuration_read_and_digest' in defect['id']
    witnesses=[defect['witness'],repeat['cases'][0]['witness']]
    for w in witnesses:
        assert w['calculation_first_signal']=='2026-11-02' and w['hashed_file_first_signal']=='2026-12-01'
        assert w['receipt_control_hash']==w['new_control_hash']!=w['old_control_hash']
        assert not w['retry_required'] and w['receipt_verifier_accepted'] and w['view']=='HISTORICAL_AS_OF_LEDGER_HEAD'
        assert w['ledger_head_unchanged'] and w['reasons']==[]
    diagnostic=read(OUT/'fresh_reader_diagnostic.json');assert diagnostic['fresh_reader_rejected']
    retained=cases('outputs/rama_rank_snapshot_repair/v1/focused_final.xml')
    assert retained['counts']==dict(passed=82,failed=0,errors=0,xfail=0,skipped=0)
    routing=read('outputs/rama_rank_snapshot_repair/v1/regression_routing.json')
    transformed=(ROOT/routing['source']).read_text()
    for a,c in routing['adaptations']:transformed=transformed.replace(a,c)
    assert transformed==(ROOT/routing['destination']).read_text()
    original_ids=['test_A1_late_history[prediction]','test_A1_late_history[outcome]','test_A2_mixed_action_gap[0]',
        'test_A3_batch_invalidation','test_A4_intent_ack','test_A5_namespace_race']
    for name in original_ids:assert any(c['id'].endswith('::'+name) and c['state']=='passed' for c in retained['cases'])
    closed={}
    for area,names in dict(calendar=['test_F03_calendar'],slot180=['test_F05_F06_cap'],terminal=['test_F06_freeze_retry','test_F06_correction','test_F06_prefix'],
        dependencies=['test_F07_pins','test_F07_actual_new_and_transitive_code_tampering','test_new_candidate_code_pins_detect_copy_tampering'],
        censoring=['test_A3_pending_batch_cache_expires_at_frozen_censor_deadline']).items():
        found=[c for c in retained['cases'] if any(('::'+name) in c['id'] for name in names)]
        assert found and all(c['state']=='passed' for c in found)
        closed[area]=dict(disposition='VERIFIED_RETAINED_EXECUTION_AND_UNCHANGED_BOUND_SOURCE',cases=[c['id'] for c in found])
    from research.safety_snapshot import binding
    proposal=read('outputs/rama_rank_snapshot_repair/v1/candidate_protocol_revision8.json');binding.validate(proposal,sha(proposal))
    registered=read('outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    equal={k:proposal[k]==registered[k] for k in binding.SCIENCE}
    assert all(equal.values()) and proposal['recorder']==registered['recorder']
    assert not any(proposal['safety_candidate'][k] for k in ['registered','approved','activation'])
    binding_review=dict(protocol_hash=sha(proposal),processing_hash=sha(proposal['processing']),
        registered_revision4_protocol_hash=sha(registered),scientific_sections_equal=equal,recorder_definition_equal=True,
        code_pin_check=compare(proposal['processing']['code_hashes']),data_pin_check=compare(proposal['processing']['data_hashes']),
        library_versions_match=True,frozen_model=proposal['model'],registered=False,approved=False,activated=False,
        registration_readiness='HOLD_CANDIDATE8_INDEPENDENT_ACCEPTANCE_FAIL',
        approval_boundary='Existing revision4 registry/approvals cannot authorize a different candidate8 processing hash; separate registration and distinct approvals required only after a satisfactory independent decision')
    save('binding_and_scientific_conformance.json',binding_review)
    finding=dict(id='C8-ACCEPT-01',severity='MEDIUM',decision='MATERIAL_SNAPSHOT_BINDING_DEFECT',
        title='Parsed controls and configuration hash can identify different file versions',
        code_references=['research/safety_snapshot/adapter.py:13','research/safety_snapshot/evaluation.py:66','research/safety_snapshot/evaluation.py:79','research/safety_snapshot/evaluation.py:91','research/safety_snapshot/evaluation.py:120'],
        trigger='Control file is replaced after read() parsed it but before digest() separately reads it. Both later observations see the replacement bytes, while calculation and namespace verification use the old parsed controls.',
        observed='Old first_signal 2026-11-02 used for calculation and ledger binding; new conflicting first_signal 2026-12-01 hash recorded. Receipt reports CONSISTENT_IDENTIFIED_SNAPSHOT/no retry, with accepted IC and a verifier-accepted prefix. Fresh reader of those same replacement controls correctly rejects binding.',
        reproductions=2,witnesses=witnesses,fresh_reader_diagnostic=diagnostic,
        scope='Control/evidence version attribution. Original metric values remain valid for the OLD control/ledger snapshot; no incorrect label, genuine event, terminal mutation or authorized live operation demonstrated.',
        minimum_correction='Read configuration once as bytes; parse and hash the same buffer. Bind effective controls and namespace/start scope to that captured version. Compare post-calculation control bytes against that same hash and reject/retry on mismatch. Apply the same single-buffer rule to other parsed-and-hashed documents used as snapshot dependencies. Preserve the frozen model/protocol and exact interleaving regression.',
        implementation_modified=False)
    save('findings.json',dict(material_findings=[finding],original_candidate7_race_closed=True))
    save('original_race_verification.json',dict(candidate7=old,candidate8=race8,
        same_original_function_body=True,fixture_and_binding_only_routed_to8=True,
        source='outputs/rama_rank_acceptance/v1/test_independent_acceptance.py',source_sha256=digest('outputs/rama_rank_acceptance/v1/test_independent_acceptance.py')))
    save('test_receipt.json',dict(independent=run,repeat=repeat,original7=old,
        original7_deselected=15,repeat_deselected=8,independent_deselected=0,
        new_authored_adversaries=dict(total=6,passed=5,failed=1),
        original8_race_passed=1,harness_regressions_passed=2,
        retained_developer_receipt=dict(xml=retained['path'],sha256=retained['sha256'],counts=retained['counts']),
        original_six_verified=dict(passed=6,failed=0,source='Verified sealed candidate8 execution; not rerun unnecessarily',case_names=original_ids),
        closed_invariants=closed,regression_routing_reconstructed_exactly=True,no_broad_suite_rerun=True,duplicate_repeats_not_pooled=True))
    save('harness_conflict_assessment.json',dict(classification='B_AUDIT_RUNNER_EXCEPTION_SEMANTICS',
        source='outputs/rama_rank_snapshot_repair/v1/harness_original.log',source_sha256=digest('outputs/rama_rank_snapshot_repair/v1/harness_original.log'),
        original_error='PermissionError from old hook before occupied-file exclusive create raises FileExistsError',
        candidate8_defect=False,current_original_AX1_assertion_passed=True,current_protected_write_denials_passed=True,
        runner_byte_identical=digest(OUT/'safe_suite.py')==digest('outputs/rama_rank_snapshot_repair/v1/safe_suite.py'),
        original_sealed_evidence_preserved=True,conflict_unresolved=False))
    state=preservation(b);save('preservation_final.json',state)
    scope='Candidate8 direct evaluation snapshot/read semantics, selected independent interleavings, bound frozen methodology and verified retained regression evidence; no live deployment, power-loss durability or source-authenticity certification'
    verdict=dict(schema_version='RAMA_RANK_CANDIDATE8_INDEPENDENT_ACCEPTANCE_V1',decision='FAIL',scope=scope,
        finding_ids=[finding['id']],independent_tests=run['counts'],repeat=repeat['counts'],original7_race=old['counts'],
        original8_race='PASS_UNCHANGED_ASSERTIONS',six_original_B496_counterexamples='VERIFIED_6_PASS_FROM_SEALED_BOUND_EXECUTION',
        protocol_hash=sha(proposal),processing_hash=sha(proposal['processing']),
        registered=False,approved=False,activated=False,recorder='OFF_PAUSED',genuine_predictions=0,genuine_outcomes=0,
        production_implementation_unchanged=True,no_fix_implemented=True,no_new_review_or_remediation_cycle_launched=True,
        minimum_correction=finding['minimum_correction'])
    save('final_safety_verdict.json',verdict)
    rows=[('Original candidate7 evaluation race','Reproduced failing on7; unchanged assertions pass on8'),
        ('Calculation-time correction / ordinary dependency change','New independent probes suppress current metrics and require retry'),
        ('Control read/hash version consistency','FAIL: old parsed start scope bound to new conflicting file hash; reproduced twice'),
        ('Failed validation / restart / retry','New independent probe passes; no old cached metric or appended evaluation event'),
        ('Terminal sample / receipt tampering','New independent probes pass within stated integrity scope'),
        ('Six B4.9.6 cases / closed calendar-cap-freeze-pins','Verified sealed execution against unchanged bound candidate8 code; no broad rerun'),
        ('Isolation harness','Explained B conflict; both fresh corrected-harness regressions pass'),
        ('Science / binding / OFF preservation','Verified unchanged; separate processing registration still required; none performed')]
    table='\n'.join('| '+a+' | '+c+' |' for a,c in rows)
    report('METHOD_AND_RESULTS.md',f'''# Candidate8 bounded independent methodology and results

Scope: {scope}.

| Finding or invariant | Evidence and disposition |
| --- | --- |
{table}

Fresh candidate7 original-race run: **0 passed, 1 failed, 15 deselected**.
Fresh candidate8 independent run: **8 passed, 1 failed, 0 deselected**. This is
the same original race (1 pass), six newly authored adversaries (5 pass/1 fail),
and two unchanged harness regressions (2 pass). Exact torn-control repeat:
**0 passed, 1 failed, 8 deselected**. All runs have **0 errors, skips or xfails**.
Repeats are not added into a fictional unique test total. Every result, ordinary
failure, emitted witness and stack is retained. No assertion was weakened, marked
xfail or edited after a failure.

The 82-case developer XML is parsed independently and its code/test/output hashes
are checked against the sealed manifest. It contains 82 passes, including the
six original B4.9.6 cases and closed invariants listed in test_receipt.json.
The 63-case rerouting is reconstructed exactly from the original source and six
documented substitutions: imports/fixture paths, revision assertion and subprocess
adapter. No scientific assertion change is present. This is reused verified
execution evidence, not a claim of 82 new independent test executions.

Each mutable test uses the independent /tmp basetemp and the original scratch-only
Ledger.connect fixture. A byte-identical copy of the corrected audit runner fuses
all old protected files/runtime against Python writes and disables test network
connections. No genuine recorder, broker, order or account path is exercised.
Production code and all earlier reports remain unchanged.
''')
    report('ORIGINAL_RACE_VERIFICATION.md', '''# Original race: independently reproduced on7 and closed on8

The exact function in outputs/rama_rank_acceptance/v1/test_independent_acceptance.py
is re-executed unchanged against candidate7 (original7.xml/log): it fails with
accepted delta IC 0.9390243902439026 and no as-of marker after a committed correction.
The same function object, using only private fixture/class/binding routing, passes
against candidate8 in independent.xml. Candidate8 returns null current IC, the
captured ledger head, and STALE_OR_INVALID_REQUIRES_RETRY. Its calculation boundary
really is intercepted by the original adversary; the test is not merely asserting
that an unrelated wrapper exists. Source/binding pins ensure the candidate8 path.

This closes C7-ACCEPT-01 in its demonstrated scope. It does not close the new
pre-capture control-version mismatch found by this bounded review. Full witnesses,
exact heads and the original test file hash are in original_race_verification.json.
''')
    report('SNAPSHOT_CONSISTENCY_AND_FINDING.md',f'''# C8-ACCEPT-01 — MEDIUM: torn control version in snapshot identity

Root cause: research/safety_snapshot/adapter.py:13 parses controls with read(self.path)
and then hashes the path in a separate read. A legitimate file replacement between
those reads yields old parsed settings and the new file's digest. snapshot_evaluate
copies that pair at evaluation.py:66–69 and uses it for identity/dependency binding
at lines 72–81. Both pre/post observations then match the new hash, so lines 91–102
do not require retry. The calculation and ledger binding still use old parsed controls.

Independent scratch repro replaces only the QA control file between parse and
digest. Used first signal: **2026-11-02**; hashed file first signal:
**2026-12-01**, which conflicts with the existing bound namespace/start. The ledger
head never changes. Returned view is **HISTORICAL_AS_OF_LEDGER_HEAD**;
retry_required is **false**; current mean delta IC is **0.9390243902439026**;
validation reasons are empty. The public receipt verifier accepts that same prefix
and receipt. The recorded configuration hash is the replacement hash, not the hash
of the controls actually used. Two runs independently reproduce the mismatch.

First-run old hash: `{witnesses[0]['old_control_hash']}`.
First-run new/receipt hash: `{witnesses[0]['new_control_hash']}`.
The read-only fresh-reader diagnostic on that exact replacement control file
correctly raises EVALUATION_SNAPSHOT_UNAVAILABLE_RETRY with
INITIAL_PROCESSING_BINDING_CONFLICT. Thus the allegedly consistent receipt does
not describe a replayable control/ledger combination. Its metrics are valid for the
OLD context; this finding does not claim an incorrect label, mutated terminal
sample, genuine event or authorized live operation.

Minimum correction only: parse and hash one captured byte buffer, bind effective
controls/start scope to that same version, and compare post-calculation bytes
against the captured hash so a replacement requires retry. Apply that consistency
rule to other parsed-and-hashed snapshot documents. Preserve the scientific model,
protocol and exact test. **No fix was implemented and no remediation phase begun.**

Otherwise, candidate8 correctly detaches a chain-verified event prefix, hashes its
head/count/content, fingerprints bound dependencies and suppresses current metrics
for detected calculation-time changes or failed validation. Stable responses never
promise unqualified CURRENT. Independent probes confirm ordinary control changes,
calculation-time corrections, restart/retry and terminal separation. Receipt/prefix
hashes reject the tested tampering and cross-field inconsistencies. They are not
origin signatures, and this review does not claim resistance to fully recomputed
forgeries by an actor able to replace all unsigned evidence.
''')
    report('CLOSED_INVARIANTS_AND_HARNESS.md', '''# Previously closed invariants and harness reconciliation

The sealed 82-pass candidate8 result is verified against the current 91-code-file,
12-data-file and library-version binding. Exact case IDs appear in test_receipt.json.
The original six cases are late history at prediction/outcome, mixed action plus
same-symbol gap, batch invalidation, intent ACK truthfulness and initialization
window classification. All six are passing in that verified execution.

Inspected inheritance and retained cases cover: complete 20-session outcome plus
five-session censor deadline; missing January/special-session/deadline damage;
inclusive slots 179/180/181 with missed/invalid opportunities; atomic terminal retry,
post-freeze correction and the original first-126 prefix; old/new/transitive code
tampering, incomplete pins and version changes; and pending-to-censored transition.
The current fresh terminal-correction adversary also retains exactly one immutable
terminal event and suppresses current formal inference. These findings apply to
the checked cases and stable bound inputs, not every possible control interleaving.

The historical isolation conflict remains **B, incompatible audit-hook exception
semantics**. The old hook raises PermissionError before the OS can raise occupied-
exclusive-create FileExistsError, as preserved in the original failing trace.
The corrected hook still rejects every protected write; it emits the occupied-file
error itself. The unchanged AX1 assertion and distinct x/w/a/r+ protected-file
probe both pass freshly here. Original code/logs/harness are untouched and no
production defect is hidden by that correction. The new control-version failure
is an ordinary candidate8 failure and is not classified as harness or legacy.
''')
    report('BINDING_AND_SCIENTIFIC_CONFORMANCE.md',f'''# Binding and frozen scientific conformance

Reviewed candidate8 protocol: `{sha(proposal)}`.
Reviewed processing hash: `{sha(proposal['processing'])}`.
Frozen Ridge SHA-256: `{proposal['model']['file_sha256']}`.
All 91 local code pins, 12 data pins and declared library versions match.

All ten frozen scientific sections and recorder definitions equal registered
revision4. The model, primary/secondary populations, eligibility, schedule, outcome,
ranking, analysis and top10 allocation methodology remain unchanged. Snapshot
processing changes do not constitute alpha evidence or alter the scientific sample.

The registered local protocol remains revision4; approval and activation are false.
Candidate8 remains inactive/unregistered/unapproved. Its proposal timestamp does
not constitute registration. A new processing hash cannot reuse old registration
or design/passive approvals. The inherited non-QA writer categorically refuses
the unregistered candidate, independent of fabricated QA permissions.

**Readiness: HOLD, independent acceptance FAIL.** No PASS registration checklist is
issued. Any future satisfactory decision would still require a separate exact
binding registration and distinct design/passive approvals; none is performed or
authorized by this review. No next audit or repair cycle is launched.
''')
    report('PRESERVATION_AND_OFF.md',f'''# Independent preservation and recorder OFF

**{state['protected']['matched']}/{state['protected']['total']} protected files**
and **130/130 runtime files** match. This includes the original 5,610 protected
files, candidate7/8 production code, earlier reports/seals, RAMA-X evidence and
the complete prior snapshot-repair package. Runtime file membership is unchanged.
All active account database hashes are retained in preservation_final.json.

The genuine ledger chain is recomputed in immutable read-only SQLite mode:
**47 events, 0 predictions, 0 outcomes**, head
`{state['ledger']['head']}`. No WAL/SHM/journal sidecars are present.
Frozen Ridge SHA-256: `{state['model_sha256']}`.

Registered registry references and approval references match the before snapshot.
All relevant recorder controls, including candidate8, remain **OFF/paused**, with
null design/passive approvals and null start references. Environment-file metadata
matches; secret contents were not read or hashed. No genuine recording, account
mutation, registration, approval, activation, backfill or execution path ran.
Only new review artifacts and isolated temporary QA fixtures were written.
''')
    report('FINAL_SAFETY_VERDICT.md',f'''# Candidate8 independent safety acceptance — FAIL

**FAIL — C8-ACCEPT-01, reproducible snapshot/control-version attribution defect.**
The control parser and separate file digest can identify different versions. The
receipt calls that pair consistent and binds metrics to the replacement hash,
despite using old parsed start controls. Exact repro succeeds twice without a
ledger-head change; a fresh reader of the hashed controls rejects the namespace
binding. Candidate8 production code and all earlier evidence remain unchanged.

| Review item | Finding |
| --- | --- |
| Candidate7 original race | Reproduced failure; candidate8 unchanged assertion passes |
| New independent challenge | 8 passed / 1 failed; six new adversaries include the material failure |
| Exact new-defect repeat | 1 failed / 8 deselected |
| Closed invariants | Verified retained scoped execution and unchanged bound sources |
| Harness | Explained B conflict; two fresh regressions pass |
| Scientific model / protocol | Preserved; changed processing still needs separate registration |
| Preservation / OFF | {state['protected']['matched']} protected and 130 runtime files match; 47-event ledger unchanged |

Original candidate7 verification: 1 failed / 15 deselected. All fresh runs have
zero errors, skips and xfails. The retained 82-pass result is verified, not rerun
or pooled. No material check is claimed beyond the reviewed scope.

Minimum correction: parse/hash the same captured configuration bytes and bind
effective scope to that version, requiring retry when later bytes change. No fix
or further phase is implemented. Candidate8 is left inactive, unregistered and
unapproved; recorder OFF/paused; genuine predictions/outcomes 0/0. This review
grants no operational permission and starts no automatic continuation.
''')
    # Post-report check, then seal only new additive files.
    assert not compare(b['files'])['mismatches'] and not compare(b['runtime'])['mismatches']
    mapping={str(p.relative_to(ROOT)):digest(p) for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json'}
    save('completion_receipt.json',dict(schema_version='RAMA_C8_BOUNDED_ACCEPTANCE_SEAL_V1',decision='FAIL',
         sha256=mapping,manifest_hash=sha(mapping),recorded_at=datetime.now(timezone.utc).isoformat(),operational_approval=False))
    assert not compare(mapping)['mismatches']
    print(json.dumps(dict(verdict='FAIL',finding='C8-ACCEPT-01',tests=run['counts'],repeat=repeat['counts'],
        protected=state['protected'],runtime=state['runtime'],ledger=state['ledger'],seal_bindings=len(mapping)),indent=2))


if __name__=='__main__':main()
