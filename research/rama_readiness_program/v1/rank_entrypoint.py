"""Review-only entrypoint. No registration/approval/activation operation exists."""
import argparse
import json
from pathlib import Path
from common import *
from research.safety_control_capture import binding
from research.safety_control_capture.adapter import SafetyRecorder


def review(proposal):
    d=read(proposal)
    if d.get('do_not_apply') is not True or d.get('registration_authorized') is not False:raise PermissionError('PROPOSAL_IS_REVIEW_ONLY')
    if d.get('mode')!='OFF' or d.get('paused') is not True or d.get('write_authorization') is not False:raise PermissionError('REVIEW_MUST_REMAIN_OFF')
    if d.get('proposed_registered_record_status')!='INACTIVE' or d.get('submission_performed') is not False or d.get('review_harness_is_accepted_processing') is not False:raise PermissionError('INACTIVE_SUBJECT_ONLY')
    if any(d.get(k) is not None for k in ['design_approval','passive_activation_approval','first_signal']):raise PermissionError('THIS_PACKAGE_CANNOT_GRANT_APPROVAL')
    for key in ['proposed_protocol','off_configuration','independent_acceptance']:
        r=d[key];expected=r.get('sha256',r.get('file_sha256'))
        if digest(ROOT/r['file'])!=expected:raise ValueError('REVIEW_INPUT_CHANGED:'+key)
    if digest(ROOT/d['expected_current_registry_file'])!=d['expected_current_registry_sha256']:raise ValueError('CURRENT_REGISTRY_PRECONDITION_CHANGED')
    p=read(ROOT/d['proposed_protocol']['file']);binding.validate(p,sha(p))
    if sha(p)!=d['proposed_protocol']['canonical_hash'] or sha(p['processing'])!=d['proposed_processing_hash']:raise ValueError('PROCESSING_BINDING_MISMATCH')
    if d['processing_code_pins']!=p['processing']['code_hashes'] or d['processing_data_pins']!=p['processing']['data_hashes']:raise ValueError('REGISTRATION_PIN_SET_MISMATCH')
    verdict=read(ROOT/d['independent_acceptance']['file'])
    if verdict['verdict']!='PASS' or verdict['protocol_hash']!=sha(p) or verdict['processing_hash']!=sha(p['processing']):raise ValueError('ACCEPTANCE_SUBJECT_MISMATCH')
    science=d['frozen_scientific_protocol_reference']
    if digest(ROOT/science['file'])!=science['sha256']:raise ValueError('FROZEN_SCIENCE_REFERENCE_CHANGED')
    registered=read(ROOT/science['file'])
    if any(p[k]!=registered[k] for k in binding.SCIENCE) or p['recorder']!=registered['recorder']:raise ValueError('FROZEN_DEFINITION_CHANGED')
    for r in d['evidence_references']:
        if digest(ROOT/r['file'])!=r['sha256']:raise ValueError('REVIEW_EVIDENCE_CHANGED')
    if d['adapter_entrypoint']!='research.safety_control_capture.adapter.SafetyRecorder':raise ValueError('WRONG_EXECUTING_ADAPTER')
    c=read(ROOT/d['off_configuration']['file'])
    if c['mode']!='OFF' or c['paused'] is not True:raise PermissionError('CURRENT_CANDIDATE_CONTROLS_NOT_OFF')
    return dict(package_identity='PASS',readiness_to_request_inactive_registration_and_design_review='GO',
        readiness_to_request_genuine_deployment_or_activation='NO_GO',
        accepted_entrypoint=d['adapter_entrypoint'],protocol_hash=sha(p),processing_hash=sha(p['processing']),
        genuine_path='DELIBERATE_GUARD_STILL_DENIES',registry_updated=False,approvals_granted=False,activated=False)


def scratch_checkpoint(root,*,genuine=False):
    if genuine:raise PermissionError('GENUINE_ENTRYPOINT_DISABLED')
    p=Path(root).absolute()
    if p.is_symlink() or any(q.is_symlink() for q in p.parents) or not p.resolve().is_relative_to(A/'scratch') or p.resolve()==A/'scratch':raise PermissionError('RANK_SCRATCH_ONLY')
    # Invoke the actual candidate9 inherited _write, with synthetic settings and
    # actual base approval parsing. No constructor or real config is used.
    helper=module('rank_review_synthetic_fixture',ROOT/'research/rama_unblock/v1/guard_fixtures.py')
    obj,c,protocol=helper.fixture(p,qa=True)
    first=obj._write('B493_CHECKPOINT','ENTRYPOINT_RETRY_PROBE',dict(reason='SYNTHETIC_ENTRYPOINT_CHECKPOINT'))
    # New object, same identity and proof bytes: restart/retry must reuse event.
    restarted,c,_=helper.fixture(p,qa=True)
    again=restarted._write('B493_CHECKPOINT','ENTRYPOINT_RETRY_PROBE',dict(reason='SYNTHETIC_ENTRYPOINT_CHECKPOINT'))
    events=restarted._events()
    assert first['record_hash']==again['record_hash']
    assert len([r for r in events if r['kind']=='B493_CHECKPOINT'])==1
    assert all(r['payload'].get('genuine') is False for r in events)
    return dict(qa_checkpoint_hash=first['record_hash'],retry_hash=again['record_hash'],events=len(events),
        checkpoint_count=1,all_events_synthetic=True,genuine_predictions=0,genuine_outcomes=0,
        settings_only_synthetic=True,accepted_candidate_constructor_called=False,
        limitation='Exercises accepted inherited write/commit path under synthetic scope, not a registered genuine entrypoint')


def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='command',required=True)
    r=sub.add_parser('review');r.add_argument('--proposal',default=str(A/'proposed_registration_payload_DRAFT.json'))
    s=sub.add_parser('scratch');s.add_argument('--root',required=True)
    args=ap.parse_args()
    print(json.dumps(review(args.proposal) if args.command=='review' else scratch_checkpoint(args.root),indent=2))


if __name__=='__main__':main()
