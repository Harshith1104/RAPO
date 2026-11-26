"""Read-only sealed artifact/cache verification; no network or recorder calls."""
from common import *


def main():
    from research.safety_control_capture import binding
    from research.prospective_b45.ledger import sha
    seals=[check_seal(out/'completion_receipt.json') for out in [A,B]]
    source=read(B/'complete_raw_evidence_manifest.json')['artifacts']
    for r in source:
        if digest(ROOT/r['file'])!=r['sha256']:raise ValueError('RAW_SOURCE_CHANGED:'+r['file'])
    for r in read(B/'adjacent_reconciliation_scope_receipt.json')['rows']:
        for kind in ['official','provider']:
            if digest(ROOT/r[kind+'_file'])!=r[kind+'_sha256']:raise ValueError('RECONCILIATION_INPUT_CHANGED')
    p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,sha(p))
    c=read(binding.OUT/'candidate_recorder_OFF.json')
    assert c['mode']=='OFF' and c['paused'] is True
    assert all(c[k] is None for k in ['design_approval','passive_approval','first_signal','review_ack'])
    rank=read(A/'decision.json');bridge=read(B/'single_date_decision.json')
    assert rank['decision']=='DELIBERATELY_BLOCKED_BY_AUTHORIZATION'
    assert bridge['decision']=='FAIL' and bridge['fully_qualified_securities']==0 and not bridge['selected100_verified']
    print(json.dumps(dict(verified_at_utc=now(),seals=seals,sources_matched=len(source),candidate9='EXACT_UNCHANGED',
        recorder='OFF',rank=rank['decision'],bridge=bridge['decision'],fully_qualified=0,network_requests=0,writes=0),indent=2))


if __name__=='__main__':main()
