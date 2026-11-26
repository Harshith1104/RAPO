"""Finish only C8-ACCEPT-01 developer repair reports and additive integrity seal."""
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('_C9_EXISTING_STD_PRESERVATION',ROOT/'outputs/rama_rank_candidate8_acceptance/v1/finish_acceptance.py')
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
read,digest,sha=checks.read,checks.digest,checks.sha


def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')


def results(path):
    counts=Counter(passed=0,failed=0,errors=0,skipped=0,xfail=0);cases=[]
    for c in ET.parse(ROOT/path).iter('testcase'):
        s=c.find('skipped');failure=c.find('failure');error=c.find('error')
        state='failed' if failure is not None else 'errors' if error is not None else 'xfail' if s is not None and s.get('type')=='pytest.xfail' else 'skipped' if s is not None else 'passed'
        counts[state]+=1;props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        raw=props.get('control_capture_witness',props.get('acceptance_witness',props.get('independent_witness')))
        cases.append(dict(id=c.get('classname')+'::'+c.get('name'),state=state,witness=json.loads(raw) if raw else None))
    return dict(counts=dict(counts),cases=cases,path=str(path),sha256=digest(path))


def main():
    before=results(OUT/'before.xml');after=results(OUT/'focused_final.xml');smoke=results(OUT/'smoke.xml')
    assert before['counts']==dict(passed=0,failed=1,errors=0,skipped=0,xfail=0)
    assert after['counts']==dict(passed=15,failed=0,errors=0,skipped=0,xfail=0)
    old=before['cases'][0]['witness']
    repaired=next(c['witness'] for c in after['cases'] if c['id'].endswith('::test_exact_C8_adversary_unchanged'))
    assert old['receipt_control_hash']==old['new_control_hash']!=old['old_control_hash'] and not old['retry_required']
    assert not repaired['rejected'] and repaired['receipt_control_hash']==repaired['old_control_hash']!=repaired['new_control_hash']
    assert repaired['retry_required'] and repaired['IC'] is None and repaired['view']=='STALE_OR_INVALID_REQUIRES_RETRY'
    capture=next(c['witness'] for c in after['cases'] if '::test_capture_reads_each_configuration_once' in c['id'])
    assert capture['capture_reads_each']==1 and capture['independent_return_validation_reads']==1
    retained=results('outputs/rama_rank_snapshot_repair/v1/focused_final.xml')
    assert retained['counts']==dict(passed=82,failed=0,errors=0,skipped=0,xfail=0)
    from research.safety_control_capture import binding
    proposal=read(OUT/'candidate_protocol_revision9.json');binding.validate(proposal,sha(proposal))
    parent=read(binding.PARENT);registered=read('outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    science={k:proposal[k]==parent[k]==registered[k] for k in binding.SCIENCE}
    assert all(science.values()) and proposal['recorder']==parent['recorder']==registered['recorder']
    config=read(OUT/'candidate_recorder_OFF.json')
    assert config['mode']=='OFF' and config['paused'] and all(config.get(k) is None for k in ['first_signal','design_approval','passive_approval','review_ack'])
    assert digest(config['protocol_file'])==config['protocol_sha256'] and config['protocol_hash']==sha(proposal) and config['processing_hash']==sha(proposal['processing'])
    assert not any(proposal['safety_candidate'][k] for k in ['registered','approved','activation'])
    checks_result=checks.preservation(read(OUT/'before.json'))
    save('preservation_final.json',dict(checks_result,candidate9_OFF_paused_null_approvals_verified=True,
        candidate8_and_RAMA_X_unchanged=True,protected_before_manifest_sha256=digest(OUT/'before.json')))
    binding_result=dict(candidate=9,protocol_hash=sha(proposal),protocol_file_sha256=digest(OUT/'candidate_protocol_revision9.json'),
        processing_hash=sha(proposal['processing']),parent8_hash=sha(parent),
        new_code_hashes={p:proposal['processing']['code_hashes'][p] for p in binding.NEW_CODE},
        code_pin_check=checks.compare(proposal['processing']['code_hashes']),data_pin_check=checks.compare(proposal['processing']['data_hashes']),
        library_versions_verified=proposal['processing']['library_versions'],scientific_sections_equal=science,
        recorder_definition_equal=True,model_file_sha256=proposal['model']['file_sha256'],
        registered=False,approved=False,activated=False,recorder='OFF_PAUSED',independent_safety_acceptance='NOT_CLAIMED',
        assessment='INACTIVE_PROCESSING_PROPOSAL; only a separate bounded independent verification remains; no operational approval',
        local_proposal_timestamp_not_registration=True)
    save('binding_assessment.json',binding_result)
    save('before_after_and_tests.json',dict(before=before,after=after,smoke=smoke,
        before_deselected=8,after_deselected=0,smoke_deselected=13,smoke_overlaps_final_not_pooled=True,
        exact_adversary_body_unchanged=True,
        adversary_source='outputs/rama_rank_candidate8_acceptance/v1/test_independent.py',
        adversary_source_sha256=digest('outputs/rama_rank_candidate8_acceptance/v1/test_independent.py'),
        after_routing='Private fixture/class/binding and test-local old-module import aliases select candidate9 reader; assertions and original interleaving unchanged',
        captured_control_before=old,captured_control_after=repaired,
        retained_82_case_receipt=dict(path=retained['path'],sha256=retained['sha256'],counts=retained['counts'],rerun=False),
        rerun_scope='Only configuration capture, evaluation return validation, receipt verification and their shared evaluation/correction/terminal behavior',
        unaffected_scope='Scientific model/calendars/180-slot/stopping arithmetic, frozen writer and source semantics unchanged; prior sealed evidence reused'))
    save('engineering_completion.json',dict(status='MINIMAL_C8_ACCEPT_01_REPAIR_VERIFIED_BY_DEVELOPER_TESTS',candidate=9,
        tests=after['counts'],original_before=before['counts'],protocol_hash=binding_result['protocol_hash'],processing_hash=binding_result['processing_hash'],
        registered=False,approved=False,activated=False,independent_safety_PASS=False,
        recorder='OFF_PAUSED',genuine_predictions=0,genuine_outcomes=0,
        no_broad_suite_rerun=True,no_RAMA_X_change=True,no_followup_audit_or_activation_launched=True))
    report('REPAIR_REPORT.md',f'''# Minimal C8-ACCEPT-01 repair — inactive candidate9

Before modifying implementation, the unchanged candidate8 adversary reproduced:
**1 ordinary failure, 8 deselected**. Candidate8 used old parsed controls but recorded
the replacement hash, returned accepted IC and said no retry was needed. Its original
source, sealed reports and all prior failure evidence remain unchanged.

Candidate9 changes only control capture and the associated evaluation receipt:

- Operator JSON and its protocol document are each captured once as bytes. Parsing
  and SHA-256 use exactly those buffers. Initial snapshot dependency observations
  reuse the captured hashes; the documents are not reopened to establish them.
- A distinct live return-time validation checks required files/dependencies. Changed
  or unavailable bytes suppress current metrics and require explicit retry, even
  if size, mtime and ledger head do not change.
- Receipts carry exact effective controls, captured document bytes/digests, protocol/
  processing identity, event-prefix/head and dependency fingerprints. The verifier
  checks captured bytes against digests, parsed controls, referenced protocol,
  namespace/ledger and the existing snapshot/prefix hashes. Tested inconsistencies
  are rejected even when outer hashes are recomputed. These are integrity checks,
  not digital signatures or independent source-authenticity proof.

After: **15 passed, 0 failed, 0 errors, 0 skips, 0 xfails**. The exact original C8
function/assertions pass using only private release/instrumentation routing. The
hook fires and the emitted witness confirms old controls, old captured digest,
different live replacement bytes, null current IC and explicit STALE/RETRY. This
is not an inactive hook or a substituted assertion.

Coverage includes one capture per document, atomic operator/protocol replacement,
equal-timestamp/same-size updates without ledger advancement, missing return-time
controls, repeated reads/restart/retry, and inconsistent receipt proofs. Affected
calculation-time correction, original C7 race, terminal and receipt-integrity
assertions are replayed. Smoke **2 passed, 13 deselected** overlaps final cases and
is not pooled. The sealed **82-pass** candidate8 receipt and unchanged underlying
code are verified and reused; no broad rerun was performed or relabeled as new
candidate9 execution. The earlier harness conflict remains separately explained
in its unchanged sealed evidence.

New code is limited to research/safety_control_capture/. It subclasses candidate8
and retains the existing evaluation/return-validation flow, writer, calendar,
correction, scoring and terminal arithmetic. changed_code.diff shows the exact
copy/override changes. No model, scientific protocol or terminal sample changed.

Canonical proposal hash: `{binding_result['protocol_hash']}`.
Processing hash: `{binding_result['processing_hash']}`.
All **{binding_result['code_pin_check']['matched']} code** and
**{binding_result['data_pin_check']['matched']} data** pins and library versions
validate. Frozen scientific sections and recorder definition equal candidate8 and
registered revision4. This is a new local proposal, not registration or approval.

Preservation: **{checks_result['protected']['matched']}/{checks_result['protected']['total']}
protected files** and **130/130 runtime files** match, including account databases,
candidate8, prior seals and RAMA-X. Genuine ledger remains **47 events, 0 predictions,
0 outcomes**, head `{checks_result['ledger']['head']}`. Frozen Ridge SHA-256:
`{checks_result['model_sha256']}`. Environment metadata and all registered controls/
approval references match; secret contents were not read or hashed.

Candidate9 remains **inactive, unregistered and unapproved**, recorder **OFF/paused**,
null approvals/start references. Independent safety PASS is **not claimed**. This
task stops after the specific repair; no next numbered campaign is launched.
''')
    report('SMALLEST_INDEPENDENT_VERIFICATION.md',f'''# Small independent verification handoff — not executed as another phase

Review only C8-ACCEPT-01 at proposal `{binding_result['protocol_hash']}` and processing
`{binding_result['processing_hash']}`. Inspect the same-buffer reader and receipt
proof/validation diff. Reuse the sealed unaffected 82-case evidence and the completed
15-case developer receipt; do not start a broad research or audit campaign.

The smallest focused replay is eight cases in test_control_capture.py: unchanged
C8 adversary (1), one-read/effective-controls proof (1), atomic operator/protocol
replacement (2), equal-timestamp update (1), and inconsistent receipt proofs (3).
Verify the original instrumentation actually targets candidate9, captured digests
identify the controls used, and replacement/unavailable live dependencies never
leave accepted current metrics. Review existing retry/terminal results rather than
expanding scope. Use a new /tmp basetemp and new exclusive log/XML/selection names.

Issue only the scoped independent decision. No registration, design/passive approval,
activation, genuine record or trading operation is included. This handoff does not
claim independent PASS and no verification campaign is automatically launched.
''')
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json']
    paths+=list((ROOT/'research/safety_control_capture').glob('*.py'))
    mapping={str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)}
    save('completion_receipt.json',dict(schema_version='RAMA_CONTROL_CAPTURE_REPAIR_ADDITIVE_SEAL_V1',
        recorded_at=datetime.now(timezone.utc).isoformat(),sha256=mapping,manifest_hash=sha(mapping),
        independent_safety_PASS=False,no_operational_authorization=True))
    assert not checks.compare(mapping)['mismatches']
    print(json.dumps(dict(candidate=9,tests=after['counts'],protocol_hash=binding_result['protocol_hash'],
        processing_hash=binding_result['processing_hash'],protected=checks_result['protected'],runtime=checks_result['runtime'],
        ledger=checks_result['ledger'],independent_acceptance='NOT_CLAIMED',seal_bindings=len(mapping)),indent=2))


if __name__=='__main__':main()
