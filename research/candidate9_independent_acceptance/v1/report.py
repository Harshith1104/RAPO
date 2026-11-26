"""Close scoped independent acceptance; prepare draft handoff only."""
import hashlib
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/rama_rank_candidate9_acceptance/v1'
sys.path.insert(0,str(ROOT))
from research.safety_control_capture import binding
from research.prospective_b45.ledger import sha


def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()


def read(p):return json.loads(Path(p).read_text())
def save(name,x):
    with (OUT/name).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')


def cases(name):
    rows=[]
    for c in ET.parse(OUT/(name+'.xml')).iter('testcase'):
        state='failed' if c.find('failure') is not None else 'error' if c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed'
        props=[json.loads(p.get('value')) for p in c.findall('./properties/property') if 'witness' in p.get('name','')]
        rows.append(dict(name=c.get('name'),state=state,witnesses=props))
    return rows


def main():
    p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,sha(p))
    seven=cases('candidate7_original');eight=cases('candidate8_original_and_repair');nine=cases('candidate9_independent')
    assert len(seven)==1 and seven[0]['state']=='failed'
    assert {r['name']:r['state'] for r in eight}=={'test_original_C7_race':'passed','test_handoff_original_C8_case':'failed'}
    assert len(nine)==15 and all(r['state']=='passed' for r in nine)
    # Old negative controls must demonstrate the intended defect, not a harness error.
    w7=seven[0]['witnesses'][0];w8=next(r for r in eight if r['state']=='failed')['witnesses'][0]
    assert w7['invalidation_committed'] and w7['returned_mean_delta_ic'] is not None and w7['returned_as_of_head'] is None
    assert w8['calculation_first_signal']!=w8['hashed_file_first_signal'] and w8['receipt_control_hash']==w8['new_control_hash'] and not w8['retry_required']
    w9=next(r for r in nine if r['name']=='test_handoff_original_C8_case')['witnesses'][0]
    assert w9['receipt_control_hash']==w9['old_control_hash'] and w9['retry_required'] and w9['IC'] is None
    # Verify sealed retained coverage and all unchanged parent processing pins.
    retained=read(ROOT/'outputs/rama_rank_snapshot_repair/v1/completion_receipt.json')
    wrong=[name for name,h in retained['sha256'].items() if digest(ROOT/name)!=h];assert not wrong
    parent=read(binding.PARENT)
    assert all(p['processing']['code_hashes'][name]==h for name,h in parent['processing']['code_hashes'].items())
    oldtests=list(ET.parse(ROOT/'outputs/rama_rank_snapshot_repair/v1/focused_final.xml').iter('testcase'))
    assert len(oldtests)==82 and all(c.find('failure') is None and c.find('error') is None and c.find('skipped') is None for c in oldtests)
    registry=read(ROOT/'outputs/b4_9_1/v1/active_registry.json');registered=read(registry['protocol']['file'])
    science={k:p[k]==registered[k] for k in binding.SCIENCE};assert all(science.values()) and p['recorder']==registered['recorder']
    diff=dict(added_code=sorted(set(p['processing']['code_hashes'])-set(registered['processing']['code_hashes'])),
        changed_shared_code=[n for n,h in registered['processing']['code_hashes'].items() if p['processing']['code_hashes'].get(n)!=h],
        removed_code=sorted(set(registered['processing']['code_hashes'])-set(p['processing']['code_hashes'])),
        old_processing_version=registered['processing']['version'],new_processing_version=p['processing']['version'],
        registered_processing_hash=sha(registered['processing']),proposed_processing_hash=sha(p['processing']))
    save('source_binding_and_reuse.json',dict(candidate=9,protocol_hash=sha(p),processing_hash=sha(p['processing']),
        source_sha256={n:digest(ROOT/n) for n in p['processing']['code_hashes']},
        data_sha256={n:digest(ROOT/n) for n in p['processing']['data_hashes']},
        code_pins_verified=len(p['processing']['code_hashes']),data_pins_verified=len(p['processing']['data_hashes']),
        scientific_sections_equal=science,recorder_definition_equal=True,library_versions=p['processing']['library_versions'],
        retained82=dict(seal_sha256=digest(ROOT/'outputs/rama_rank_snapshot_repair/v1/completion_receipt.json'),all_sealed_files_match=True,
            xml_sha256=digest(ROOT/'outputs/rama_rank_snapshot_repair/v1/focused_final.xml'),cases=82,rerun=False,
            limits='Unchanged scientific/writer/calendar/cap/censor arithmetic reused; affected evaluation/control/terminal paths independently replayed.'),
        registered_processing_diff=diff))
    save('test_evidence.json',dict(candidate7_original=seven,candidate8_original_and_repair=eight,candidate9_independent=nine,
        handoff_cases=8,additional_targeted_cases=7,new_candidate9_passed=15,new_candidate9_failed=0,
        historical_negative_controls_reproduced=2,developer15_not_counted_as_independent=True,
        original_assertion_files=['outputs/rama_rank_acceptance/v1/test_independent_acceptance.py','outputs/rama_rank_candidate8_acceptance/v1/test_independent.py'],
        independent_source_sha256=digest(Path(__file__).with_name('test_acceptance.py')),
        old_assertion_source_sha256={n:digest(ROOT/n) for n in ['outputs/rama_rank_acceptance/v1/test_independent_acceptance.py','outputs/rama_rank_candidate8_acceptance/v1/test_independent.py']},
        no_xfail_or_test_rewrite=True,old_82_tests_reused_not_pooled=True))
    save('candidate9_acceptance_verdict.json',dict(verdict='PASS',recorded_at_utc=datetime.now(timezone.utc).isoformat(),
        candidate=9,protocol_hash=sha(p),processing_hash=sha(p['processing']),
        scope='Inactive candidate9 configuration capture, snapshot receipt consistency and tested return validation/affected regressions',
        tested_mandatory_cases_passed=15,findings=[],retained_regressions=82,
        registration_readiness='READY_FOR_SEPARATE_REGISTRATION_AND_DESIGN_REVIEW',collection_readiness=False,
        real_write_guard='Inherited safety_b493.adapter.SafetyRecorder._approved still forbids non-QA writes',
        registered=False,approved=False,activated=False,recorder='OFF_PAUSED',
        limitation='Receipts are unsigned content integrity evidence, not origin signatures. No guarantee of changes after the final observation. No operational authorization or unrestricted security claim.'))
    draft=dict(schema='DRAFT_ONLY_CANDIDATE9_REGISTRATION_REVIEW',do_not_apply=True,
        expected_current_registry_file='outputs/b4_9_1/v1/active_registry.json',expected_current_registry_sha256=digest(ROOT/'outputs/b4_9_1/v1/active_registry.json'),
        proposed_protocol=dict(file=str((binding.OUT/'candidate_protocol_revision9.json').relative_to(ROOT)),file_sha256=digest(binding.OUT/'candidate_protocol_revision9.json'),canonical_hash=sha(p)),
        proposed_processing_hash=sha(p['processing']),adapter_entrypoint='research.safety_control_capture.adapter.SafetyRecorder',
        off_configuration=dict(file=str((binding.OUT/'candidate_recorder_OFF.json').relative_to(ROOT)),sha256=digest(binding.OUT/'candidate_recorder_OFF.json')),
        independent_acceptance=dict(file=str((OUT/'candidate9_acceptance_verdict.json').relative_to(ROOT)),sha256=digest(OUT/'candidate9_acceptance_verdict.json')),
        frozen_scientific_protocol_reference=registry['protocol'],scientific_sections_equal=science,
        registration_authorized=False,design_approval=None,passive_activation_approval=None,first_signal=None,
        mode='OFF',paused=True,write_authorization=False,
        prerequisites=['Separate explicit registration authorization','Approved registration mechanism and entrypoint binding for exact immutable identities',
            'Resolve inherited unregistered-candidate genuine-write guard through separately authorized reviewed deployment path; any pinned-code change needs a new identity and appropriate validation',
            'Distinct operator design approval after scientific/data readiness review','Distinct passive-activation approval, future start session and namespace binding','Verified live calendar, source provenance, action/unit scope and operational monitoring'],
        note='This is a review payload, not a drop-in executable registry replacement. Acceptance PASS does not mutate proposal status or grant recording rights.')
    save('proposed_registration_record_DRAFT.json',draft)
    report('INDEPENDENT_ACCEPTANCE.md',f'''# Candidate 9 — PASS within the verified inactive scope

The exact original C7 snapshot race fails on candidate7, passes on candidate8 and passes on candidate9. The unchanged C8-ACCEPT-01 assertion fails on candidate8 and passes on candidate9. Failures in the two old releases are ordinary negative-control failures, not xfails or weakened assertions. XML witnesses show the intended race actually fired.

New candidate9 execution: **15 passed, zero failures/errors/skips/xfails**. Eight are the focused handoff: unchanged C8 case; one-buffer/effective-controls proof; atomic operator/protocol replacements; equal-size/equal-mtime replacement; three resealed inconsistent-proof cases. Seven additional cases cover the original C7 race, source-check correction, terminal immutability, three return-validation/dependency failures and receipt/prefix cross-fields. The earlier developer15 are not relabeled as independent acceptance.

Only the independently generated synthetic source fixture was reused. The new acceptance module imports the real candidate classes directly. It does not import candidate9 developer aliases. Original assertion objects and source hashes are retained. A Python audit hook forbids repository writes outside this new acceptance output; ledger connections additionally require scratch paths. No real account, broker, registry or ledger operation is invoked.

Inspection of `research/safety_control_capture/adapter.py` confirms each operator/protocol JSON is captured once into bytes, and parse/hash share those bytes. Its evaluation override reuses captured document hashes for initial identity, binds effective parsed controls and the immutable prefix, and separately observes live dependencies plus final ledger head. Changed or unavailable evidence suppresses current summaries and per-date metrics and requires explicit retry. Restoration/restart is idempotent. The verifier checks exact captured bytes, digests, effective controls, protocol/processing/namespace/ledger identity and prefix cross-fields. Original terminal samples are preserved.

All **95 code pins and13 data pins** and library identities validate. Ten scientific sections and the recorder definition equal registered revision4. Parent candidate8 pins remain unchanged; its sealed82-case regression evidence is verified and reused for unaffected arithmetic/calendar/cap/censor/writer paths. Affected evaluation paths are newly tested, not inferred solely from those old results.

Protocol `{sha(p)}`; processing `{sha(p['processing'])}`. PASS means all tested mandatory invariants held in this bounded inactive context. It is not a digital signature, protection against fully replaced/recomputed unsigned evidence, a latest-head promise after the last observation, scientific approval or recording permission. No new material finding remains in the tested scope.

Candidate9 is ready for a **separate registration/design review**. It is not ready to collect: registration, design/passive approvals, start binding and live data readiness remain absent, and the inherited non-QA write guard intentionally remains in force. No guard was removed and no new candidate was implemented.
''')
    report('COUNTEREXAMPLES_AND_FIX_VERIFICATION.md',f'''# Unchanged counterexamples and observed fixes

| Test / release | Candidate7 | Candidate8 | Candidate9 |
|---|---|---|---|
| Original correction-during-evaluation race | FAIL, reproduced | PASS, newly replayed | PASS, newly replayed |
| C8-ACCEPT-01 control parse/hash race | Not applicable | FAIL, reproduced | PASS, newly replayed |

Candidate7 returned accepted delta IC `{w7['returned_mean_delta_ic']}` without the necessary snapshot marking after a committed correction. Candidate8 fixed that race but its control reader parsed first-signal `{w8['calculation_first_signal']}` while binding replacement first-signal `{w8['hashed_file_first_signal']}`. The new receipt hash equalled the replacement hash; retry was false and IC remained `{w8['IC']}`. Candidate9's unchanged test witnesses old parsed controls and their old captured digest, different live bytes, null current IC and explicit retry. Both old defects are reproduced, not assumed from prior reports.

Additional independent atomic replacements occur at `Path.read_bytes`, after byte capture and **before JSON parsing**. Same-length and restored-mtime control changes are detected without ledger advancement. Source-byte change, source deletion and a return-observer exception all suppress current metrics; restored dependencies reproduce stable snapshots without appending events. Truncated prefixes and resealed inconsistent head/control proofs are rejected.

All stores and deliberate replacements are synthetic scratch fixtures under `/tmp/rama_candidate9_independent_*`. No genuine observation is created. Exact witnesses are in `test_evidence.json` and the three XML files.
''')
    report('REGISTRATION_AND_OPERATOR_REVIEW.md','''# Candidate9 registration-readiness and operator handoff — draft only

Independent scope verdict is PASS. `proposed_registration_record_DRAFT.json` identifies exact protocol, processing, source, OFF-config and acceptance identities and the expected old-registry hash. `source_binding_and_reuse.json` enumerates every code/data pin and the exact difference from registered revision4. Registered scientific sections, frozen Ridge/model weights, population, eligibility, calendar rules, outcome horizon, ranking, analysis, top10 and recorder definitions are unchanged.

Candidate9 adds the cumulative reviewed processing repairs since revision4: finality, correction preservation, truthful durable intent/recovery, namespace/batch lifecycle, bounded event-prefix evaluation, and same-buffer control capture/receipt verification. Candidate9's own delta from candidate8 is four additive modules; none of the parent91 code pins changes. Existing revision4 controls or approvals cannot authorize the different processing/protocol identity.

Operator review sequence:

1. Check independent PASS scope, negative-control witnesses, all95/13 pins, library versions, model/scientific equality and latest preservation receipt.
2. Review the exact draft registration record and expected current registry hash. Obtain separate explicit registration authorization. Keep OFF/paused and preserve the existing registry/approvals; use a new versioned registration artifact only through an approved mechanism.
3. Resolve deployment routing explicitly: selecting a JSON pointer alone does not change the executing adapter. Verify the intended entrypoint and processing closure. The inherited `safety_b493.adapter._approved` deliberately refuses genuine writes for inactive candidates. This mission did not authorize removing it. Any pinned code change needs a new content identity and validation; do not silently treat changed code as accepted candidate9.
4. Separately review/approve the frozen scientific design, including the real data/calendar/action/identity readiness that this synthetic safety acceptance does not certify. Candidate9 safety PASS does not prove alpha, power or data qualification.
5. Only after separate passive-activation authorization, bind fresh dated approval records to exact protocol, processing, model, ledger/namespace, future first signal, expiry and non-trading scope. Never reuse QA approvals or backdate a start. Review acknowledgement and stop conditions must be operationally supported.
6. GO only with all identities/data/calendar/approvals/start/guard/routing checks satisfied and independently reviewable. Otherwise NO-GO; OFF/paused and no genuine appends. No registration, approval or activation was performed here.

Safe-disable and rollback plan: keep current immutable OFF configurations and registry identities recorded. If an authorized future deployment becomes inconsistent, stop prospective append capability and set the authorized configuration OFF/paused through the operator-controlled process; preserve all evidence and ledger events. Restore only a reviewed previous inactive routing/configuration reference. Never rewrite/delete the ledger, terminal sample or historical approvals, and never automatically reactivate an older candidate. A restored binary does not inherit a newer approval. Revalidate hashes and require explicit review before any restart.

The next operational milestone is one separate registration-and-design review of this exact package. Collection readiness is intentionally NO-GO today; a new broad audit campaign is not recommended.
''')
    report('EXACT_COMMANDS.md','''# Bounded independent commands

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
RAMA_ACCEPT_VERSION=7 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B research/candidate9_independent_acceptance/v1/run.py candidate7_original -k test_original_C7_race
RAMA_ACCEPT_VERSION=8 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B research/candidate9_independent_acceptance/v1/run.py candidate8_original_and_repair -k 'test_original_C7_race or test_handoff_original_C8_case'
RAMA_ACCEPT_VERSION=9 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B research/candidate9_independent_acceptance/v1/run.py candidate9_independent
```

Expected statuses are1,1,0 respectively: original candidate7 fails one ordinary assertion; candidate8 passes the C7 case and fails its control-race assertion; candidate9 passes all15. There are no xfails. Outputs and scratch directories are exclusive versioned receipts; do not overwrite them on replay. A new explicit run label yields new receipts. The independent source binds the actual class/protocol revision and preserves the original assertion bodies. No candidate9 developer wrapper is imported. The final report verifies rather than reruns the sealed unaffected82 cases.
''')
    print(json.dumps(dict(verdict='PASS',candidate9_passed=15,retained_verified=82,registration_performed=False,collection_ready=False),indent=2))


if __name__=='__main__':main()
