"""Bind existing admitted artifacts. No inference, quote capture or account write."""
import json
from .preserve import ROOT,OUT,read,sha
def main():
    rankdir=ROOT/'outputs/rama_live_cutoff_extension/v1'
    s2dir=ROOT/'outputs/rama_live_s2_final_qualification/v1'
    hmmdir=ROOT/'outputs/rama_live_hmm_qualification/v1'
    rank=read(rankdir/'current_ridge_result.json');top=read(rankdir/'top10_shadow_target.json')
    s2=read(s2dir/'CURRENT_S2_CALCULATION.json');hmm=read(hmmdir/'qualification_payload.json')
    assert rank['status']==s2['status']=='SHADOW_READY'
    assert rank['cutoff']==s2['cutoff']=='2026-10-30'
    assert rank['signal_session']==s2['signal_session']=='2026-11-02'
    assert rank['model_hash']==s2['rank_model_hash']
    assert top['weights']==s2['comparison']['rank_target_weights']
    chosen=sorted(rank['scores'],key=lambda s:(-rank['scores'][s],s))[:10]
    assert {s for s,w in top['weights'].items() if s!='CASH' and w>0}==set(chosen)
    identity={r['symbol']:{k:r[k] for k in ['isin','instrument_key']} for r in rank['rows'] if r['data_qualified']}
    assert set(identity)==set(s2['weights'])==set(rank['eligible_symbols'])
    strategies={}
    for sid,weights,stamp,version in [('S1',{s:top['weights'][s] for s in identity},rank['evaluated_at'],rank['processing_version']),
                                     ('S2',s2['weights'],s2['actual_computation_start'],'FROZEN_S2_FINAL_V1')]:
        assert abs(sum(weights.values())-.9)<1e-9 and all(0<=w<=.100000001 for w in weights.values())
        strategies[sid]=dict(status='QUALIFIED_SAVED_SHADOW_TARGET',version=version,weights=weights,cash=.1,
            computed_at=stamp,cutoff=rank['cutoff'],signal_session=rank['signal_session'],identities=identity,
            model_hash=rank['model_hash'],source_available_at=s2['source_available_at'] if sid=='S2' else rank['evaluated_at'])
    strategies['S3']=dict(status='BLOCKED',weights=None,reasons=hmm['hmm']['admission']['reasons'])
    strategies['S4']=dict(status='BLOCKED',weights=None,reasons=['RAMA_X_PUBLICATION_CORRECTION_IDENTITY_VOLUME_UNIT_GATES','SOURCE_PERMISSION_AND_SCIENTIFIC_DESIGN_UNQUALIFIED'])
    paths=[rankdir/'current_ridge_result.json',rankdir/'top10_shadow_target.json',rankdir/'completion_receipt.json',
        s2dir/'CURRENT_S2_CALCULATION.json',s2dir/'CURRENT_S2_PORTFOLIO.csv',s2dir/'S2_CALCULATION_RECEIPT.json',
        s2dir/'completion_receipt.json',s2dir/'final_admission.json',s2dir/'frozen_calibration_admission.json',
        s2dir/'input_manifest.json',hmmdir/'completion_receipt.json',hmmdir/'qualification_payload.json',
        hmmdir/'stock_scope_inventory.json',hmmdir/'THIRTY_STOCK_DATE_COVERAGE.csv']
    result=dict(schema='QUALIFIED_PAPER_BRIDGE_V1',strategies=strategies,comparison=s2['comparison'],
        evidence_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},execution_enabled=False,
        mode='PREVIEW_ONLY',account_id='AUTHORIZED_LIVE',automatic_collection=False)
    with (OUT/'target_bindings.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(sha(OUT/'target_bindings.json'))
if __name__=='__main__':main()
