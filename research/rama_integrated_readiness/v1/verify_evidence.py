"""Read-only replay of bounded cache and package checks; never downloads/writes.

No automatic expansion, 404 fallback, or 429 retry. Missing or changed bytes
fail verification and require a new additive evidence version.
"""
import json
import zipfile
from common import *


def verify():
    manifest=read(B/'retrieved_source_manifest.json')['files']
    for r in manifest:
        p=ROOT/r['file']
        if digest(p)!=r['sha256']:raise ValueError('CACHED_SOURCE_CHANGED:'+r['file'])
        if p.suffix=='.zip':
            with zipfile.ZipFile(p) as z:
                if z.testzip():raise ValueError('ARCHIVE_CRC:'+r['file'])
    specials=read(B/'special_session_reuse_manifest.json')['archives']
    for r in specials:
        if digest(ROOT/r['file'])!=r['sha256']:raise ValueError('REUSED_SPECIAL_SOURCE_CHANGED')
    members=0
    for p in sorted((B/'extracted').glob('*/member_manifest.json')):
        m=read(p)
        if digest(ROOT/m['archive'])!=m['archive_sha256']:raise ValueError('PR_ARCHIVE_CHANGED')
        with zipfile.ZipFile(ROOT/m['archive']) as z:
            for r in m['members']:
                import hashlib
                if hashlib.sha256(z.read(r['member'])).hexdigest()!=r['sha256']:raise ValueError('PR_MEMBER_CHANGED')
                members+=1
    from research.safety_control_capture import binding
    from research.prospective_b45.ledger import sha
    protocol=read(binding.OUT/'candidate_protocol_revision9.json')
    binding.validate(protocol,sha(protocol))
    trace=read(A/'binding_and_guard_trace.json')
    assert sha(protocol)==trace['candidate_protocol_hash']
    assert sha(protocol['processing'])==trace['candidate_processing_hash']
    assert digest(ROOT/'outputs/b4_9_1/v1/active_registry.json')==trace['registry_sha256']
    controls=read(binding.OUT/'candidate_recorder_OFF.json')
    assert controls['mode']=='OFF' and controls['paused']
    assert all(controls[k] is None for k in ['design_approval','passive_approval','first_signal','review_ack'])
    result=read(B/'pilot_result.json');assert dates()==result['pilot_dates'] and result['qualified_dates']==0
    prior=[verify_seal(ROOT/p) for p in [
        'outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json',
        'outputs/rama_x_next_program/v1/completion_receipt.json',
        'outputs/rama_x_exploratory_b2_v1/v1/completion_receipt.json']]
    return dict(verified_at_utc=now(),cached_source_files=len(manifest),reused_official_special_archives=len(specials),PR_members_verified=members,
        candidate9_identity='PASS',prior_seals=prior,pilot_dates_unchanged=True,network_requests=0,
        writes=0,full_expansion_authorized=False,qualification='FAIL',operational_readiness='NO_GO')


if __name__=='__main__':print(json.dumps(verify(),indent=2))
