"""Read-only operational gate analysis. Accepted code remains untouched."""
import inspect
from common import *
from research.safety_control_capture.adapter import SafetyRecorder
from research.safety_control_capture import binding
from research.prospective_b45.ledger import sha


def main():
    acceptance=verify_seal(ROOT/'outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json')
    p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,sha(p))
    verdict=read(ROOT/'outputs/rama_rank_candidate9_acceptance/v1/candidate9_acceptance_verdict.json')
    draft=read(ROOT/'outputs/rama_rank_candidate9_acceptance/v1/proposed_registration_record_DRAFT.json')
    c=read(binding.OUT/'candidate_recorder_OFF.json');registry=read(ROOT/'outputs/b4_9_1/v1/active_registry.json')
    assert verdict['verdict']=='PASS' and verdict['protocol_hash']==sha(p)==c['protocol_hash']==draft['proposed_protocol']['canonical_hash']
    assert verdict['processing_hash']==sha(p['processing'])==c['processing_hash']==draft['proposed_processing_hash']
    assert digest(ROOT/draft['proposed_protocol']['file'])==draft['proposed_protocol']['file_sha256']
    assert digest(ROOT/'outputs/b4_9_1/v1/active_registry.json')==draft['expected_current_registry_sha256']
    assert c['mode']=='OFF' and c['paused'] is True and all(c[k] is None for k in ['design_approval','passive_approval','first_signal','review_ack'])
    registered=read(registry['protocol']['file']);parent=read(binding.PARENT)
    assert all(p[k]==registered[k] for k in binding.SCIENCE) and p['recorder']==registered['recorder']
    parentpins=parent['processing']['code_hashes'];pins=p['processing']['code_hashes']
    assert all(pins[n]==h for n,h in parentpins.items())
    owner=next(cls for cls in SafetyRecorder.__mro__ if '_approved' in cls.__dict__)
    source,line=inspect.getsourcelines(owner._approved);filename=Path(inspect.getsourcefile(owner._approved))
    method=dict(class_owner=owner.__module__+'.'+owner.__name__,file=str(filename.relative_to(ROOT)),first_line=line,
        exact_source=''.join(source),sha256=digest(filename),nonmutating_inspection=True)
    gates=[
        dict(gate='Engineering safety acceptance',status='PASS',decision='GO_FOR_SCOPED_REVIEW',evidence='candidate9 acceptance seal:15 passed;95 code/13 data pins; same processing/science',missing='None within accepted inactive scope',remedy='Preserve exact identity; any code change must be new bound reviewed identity',operator_decision='Acknowledge scope; does not approve science or collection'),
        dict(gate='Operator package identity',status='PASS',decision='GO_FOR_REVIEW',evidence='Protocol/config/draft/verdict canonical hashes agree; old registry expected hash matches',missing='No identity discrepancy found',remedy='Use exact draft and existing OFF config as review inputs',operator_decision='Separate authorization before any registry mutation'),
        dict(gate='Protocol registration',status='FAIL',decision='NO_GO',evidence='active_registry.json still points to revision4; approval/activation false; candidate9 remains unregistered',missing='Authorized versioned registration record and executing-entrypoint binding',remedy='New external registration record with old-registry precondition; no rewriting candidate9 proposal flags',operator_decision='Explicit registration authorization, separate from approvals'),
        dict(gate='Scientific design approval',status='FAIL',decision='NO_GO',evidence='candidate9 design_approval is null; frozen scientific sections preserved but not approved',missing='Operator scientific/design review and exact identity-bound design approval',remedy='Review question,cohort,power,exposure,cutoffs,outcome/censor rules and data readiness without changing frozen protocol',operator_decision='Approve or reject scientific design separately'),
        dict(gate='Registered genuine-write authorization path',status='FAIL',decision='NO_GO',evidence='safety_b493/adapter.py:40 unconditionally rejects non-QA writes; candidate9 binding.py:40 rejects self-authorization flags',missing='Reviewed registration-aware deployment path with immutable processing identity',remedy='Narrow separately authorized overlay/authorization primitive; preserve accepted code and fail-closed default',operator_decision='Authorize a bounded implementation only if collection is still intended'),
        dict(gate='Operator passive-collection authorization',status='FAIL',decision='NO_GO',evidence='passive_approval and first_signal null; MonthlyRecorder._approved requires distinct scoped approvals',missing='Dated activation proof after design approval,scope,expiry,future first signal',remedy='Hash-pinned separate approval artifacts; no QA approval reuse or backdating',operator_decision='Explicit passive-only non-trading authorization'),
        dict(gate='Live calendar/source/action readiness',status='UNKNOWN',decision='NO_GO',evidence='Synthetic safety acceptance does not certify actual future source versions or live reviewed calendar',missing='Decision-specific qualified receipts,identity/unit/action scope and reviewed calendar',remedy='Non-recording evidence preflight for an intended future slot only after authorization design; no fabricated bars',operator_decision='Review real evidence readiness independently'),
        dict(gate='Recorder activation',status='FAIL',decision='NO_GO',evidence='Recorder OFF/paused; no approved start or enabled deployment route',missing='All prior gates plus explicit activation instruction',remedy='Only after separate approvals; recheck at commit and keep safe-disable available',operator_decision='Separate explicit activation decision; absent here'),
        dict(gate='Preservation and no-trading boundary',status='PASS',decision='REMAIN_OFF',evidence='Initial47-event ledger; no genuine observations; final receipt required',missing='No permitted trading or account authority in this mission',remedy='Keep all mutations confined to additive evidence/scratch',operator_decision='None; no trading is part of this handoff'),
    ]
    table(A/'GO_NO_GO_GATES.csv',gates)
    save(A/'binding_and_guard_trace.json',dict(checked_at_utc=now(),acceptance_seal=acceptance,
        candidate_protocol_hash=sha(p),candidate_processing_hash=sha(p['processing']),candidate_protocol_file_sha256=digest(binding.OUT/'candidate_protocol_revision9.json'),
        code_pins=95,data_pins=13,parent_code_pins_unchanged=len(parentpins),new_modules=sorted(set(pins)-set(parentpins)),
        scientific_sections_equal={k:p[k]==registered[k] for k in binding.SCIENCE},recorder_definition_equal=True,
        mro=[c.__module__+'.'+c.__name__ for c in SafetyRecorder.__mro__],approval_method=method,
        registry_sha256=digest(ROOT/'outputs/b4_9_1/v1/active_registry.json'),current_registered_protocol_hash=sha(registered),
        mode=c['mode'],paused=c['paused'],registration_performed=False,recording_performed=False))
    report(A/'GUARD_ANALYSIS_AND_MINIMAL_PLAN.md','''# Genuine-write guard and narrow resolution plan

The actual candidate9 method-resolution order reaches `research/safety_b493/adapter.py:36` for `_approved`. Its base `research/monthly_b491/adapter.py:47` re-reads controls, requires PASSIVE/unpaused, separate design/passive records, matching protocol/model/processing/namespace/ledger, ordered approval times, future start, expiry and non-trading activation. The candidate layer then checks start-scope equality at line39 and unconditionally raises `UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN` for non-QA at line40.

Candidate9 `capture_settings` validates actual bytes and its own namespace/destination (`research/safety_control_capture/adapter.py:27`). Candidate9 binding rejects any proposal `registered/approved/activation` flags at `research/safety_control_capture/binding.py:40`. Thus flipping those flags or changing a JSON registry pointer cannot safely enable this code. The accepted proposal's historical `registered_at` is a proposal timestamp, not a registration event. The genuine guard is an intentional inactive-state safety boundary, not a newly discovered safety defect and not a reason to withdraw its scoped PASS.

Minimal future implementation, only under separate authorization:

1. Preserve every accepted candidate7/8/9 source and proposal file. Introduce a small versioned registered-entrypoint/authorization overlay with an exact external registration proof. Do not remove the inherited guard globally, monkeypatch it at runtime or turn QA into genuine authority.
2. Factor the authorization decision into a pure proof-checking primitive that requires an approved immutable registry binding for the executing processing/model/protocol and exact non-trading namespace/destination. Reuse all ordered design/passive approval, expiry/start and commit-time revalidation logic. Default failure, missing proof, drift or unknown state denies before database/schema work.
3. Resolve inherited method routing explicitly: an approved overlay must intentionally replace the inactive-candidate authorization boundary while retaining both base approval checks and start matching. A new entrypoint adds to the processing closure and therefore needs a new immutable processing identity; do not label it the already accepted candidate9 hash. The external registration record must bind that identity. No such overlay is implemented in this mission.
4. Run one bounded scratch-only test specification below and review the exact diff/identity before any deployment decision. This is a conditional plan, not an automatic next acceptance campaign or candidate10 implementation.

Scratch-only tests for a future implementation: pure proof matrices for absent/wrong/stale registry, two distinct correctly ordered approvals, wrong namespace/model/processing/destination, equal/late/expired approvals, missing/future start and non-trading mode; denied paths must attempt no ledger creation. Exercise the genuine-authorization boolean only on in-memory fixture objects with no constructor/ledger. All integration append tests use explicitly synthetic QA stores outside runtime, frozen scorer, deterministic clock and no account/broker imports. Verify atomic control/approval replacement between proof and commit, source drift, lost acknowledgement/retry, duplicate idempotency, preserved terminal/censor/calendar rules and unchanged genuine ledger. No test may connect a synthetic approval to a real runtime database.

The current mission executes only non-mutating guard tests on uninitialized in-memory fixture objects, with base approval and activation-file loading stubbed. It never invokes `record`, `_write`, constructors targeting real stores, registry mutation or genuine append. These tests demonstrate the inherited barrier; they do not establish a repaired operational path.
''')
    report(A/'OPERATOR_READINESS_DECISION.md','''# Operator readiness — NO-GO for prospective collection

**PASS:** the accepted candidate9 operator package identifies the correct immutable candidate, its four added modules over unchanged candidate8 pins, the accepted processing hash,95/13 pins and unchanged registered scientific/recorder definitions. The prior15 independent tests remain sealed and were not rerun or relabeled. Package review readiness remains intact.

**FAIL/not met:** candidate9 registration, scientific design approval, registration-aware genuine-write deployment, passive operator authorization and recorder activation. **UNKNOWN:** live decision-specific data/calendar/action/identity readiness. These gates are distinct; passing engineering acceptance cannot satisfy another one. `GO_NO_GO_GATES.csv` names each evidence location, minimal remedy and required operator decision.

The current registry remains revision4 with approval/activation false. Candidate9 OFF controls retain null design/passive/start/review references. Its inherited non-QA guard remains enabled. The package can support a registration/design review, but it is not a deployable recorder and no current prospective GO is defensible.

Required sequence is an explicitly authorized, versioned registration/deployment binding; separate scientific design review; separately scoped operator passive-collection authorization; live non-recording source/calendar readiness; and a final explicit activation instruction. No stage is performed here. Any necessary pinned code change is a new identity needing affected-scope review; old approval records cannot authorize it.

Stopping point: retain OFF/paused and the sealed handoff. The next concrete operational step is an operator decision on whether to authorize the narrow registered-entrypoint plan, with its scratch test specification, while treating design review as a separate gate. No broad audit or automatic acceptance cycle follows.
''')
    report(A/'REGISTRATION_PACKAGE_AND_ROLLBACK.md','''# Reproducible registration review and safe-disable package

Inputs remain the exact accepted `outputs/rama_rank_candidate9_acceptance/v1/proposed_registration_record_DRAFT.json`, independent verdict/seal, candidate9 protocol/OFF config and current registry. `binding_and_guard_trace.json` supplies current hash checks, source-method owner and line references. The draft's expected current registry hash must match before a future authorized change; operator review must bind the actually loaded entrypoint, not only a JSON path. No active registry or approval artifact is written by this package.

Reproduce read-only binding analysis using `.venv/bin/python -B research/rama_integrated_readiness/v1/rank_readiness.py` only in a new additive output version; occupied outputs intentionally reject. Re-run the non-mutating tests separately with a new `/tmp` basetemp. Final source/data identities and commands are retained in the receipts. The old independent acceptance remains authoritative only for its unchanged inactive identity.

NO-GO conditions include any missing approval, unregistered/different processing identity, unresolved real-write guard, wrong entrypoint, source/calendar/clock uncertainty, namespace/start/ledger mismatch, drift at commit, missing monitoring or inability to disable. Approval documents must state their exact independent purpose, subject hashes, namespace/destination, ordered timestamps, expiry, future first signal and non-trading scope; none is inferred from a task message, QA fixture or engineering PASS.

Rollback/disable plan for a separately authorized future deployment: keep the reviewed prior registry/config/source hashes and current OFF templates; stop append capability and apply OFF/paused through the operator-controlled configuration path; preserve all events, outcomes, terminal evidence and approval history. Restore only a reviewed inactive routing/registry reference, validate its own identity and leave it OFF. Never delete/rewind/migrate the genuine ledger to hide a failure, transplant newer approvals to older code or automatically reactivate on restart. Require explicit review before resumption. This mission does not execute a rollback or configuration change.
''')
    save(A/'readiness_result.json',dict(checked_at_utc=now(),package_identity='PASS',engineering_acceptance='PASS_RETAINED_SCOPED',
        operational_decision='NO_GO',registration='FAIL_NOT_REGISTERED',design_approval='FAIL_ABSENT',genuine_write_path='FAIL_INACTIVE_GUARD',
        operator_authorization='FAIL_ABSENT',activation='FAIL_OFF',live_data_readiness='UNKNOWN',accepted_code_changed=False,
        minimal_repair_plan_only=True,no_implementation_or_acceptance_cycle_started=True))
    print('Candidate9 package identity PASS; prospective collection NO-GO; guard plan only.')


if __name__=='__main__':main()
