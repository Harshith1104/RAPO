"""Supplement reused raw provenance and positive actions without clock inference."""
import pandas as pd
from common import *


def main():
    manifest=read(B/'raw_evidence_manifest.json');sources=manifest['artifacts'];byfile={r['file']:r for r in sources}
    prior_receipts=[]
    for n in ['initial_fetch_receipts.json','master_archive_exit_fetch_receipts.json','confirmed_pr_and_archival_index_receipts.json','archived_master_replay_receipts.json']:
        for r in read(PRIOR/n):
            if r.get('file'):prior_receipts.append(dict(r,original_receipt=str((PRIOR/n).relative_to(ROOT))))
    for r in prior_receipts:
        if r['file'] in byfile:byfile[r['file']].update({k:r[k] for k in ['url','retrieved_at_utc','original_receipt'] if k in r})
    p=ROOT/'outputs/rama_x_exploratory_b2_v1/v1/primary_source_retrieval_receipt.json'
    for r in read(p):
        if r.get('http_status')==200 and r.get('saved_as'):
            sources.append(dict(file=r['saved_as'],sha256=r['sha256'],url=r['url'],retrieved_at_utc=r['retrieved_at_utc'],
                embedded_document_date=r.get('document_date'),source_kind='REUSED_DATED_SPLIT_IDENTITY_PRIMARY_BYTES',
                original_receipt=str(p.relative_to(ROOT)),historical_publication_at=None,historical_availability_by_cutoff='UNKNOWN'))
    for year in [2020,2021,2022]:
        f=ROOT/f'research_data/free_sources/v1/raw/tejhq/actions/nse_{year}.parquet'
        sources.append(dict(file=str(f.relative_to(ROOT)),sha256=digest(f),
            source_kind='REUSED_RAW_PROVIDER_ACTIONS_SNAPSHOT',url=f'https://huggingface.co/datasets/tejhq/indian-markets/resolve/main/actions/nse_{year}.parquet',
            original_retrieved_at_utc=None,retrieval_clock_status='UNKNOWN; local mtime is not a retrieval receipt',
            precise_local_provenance='Protected raw TejHQ snapshot; normalized action rows bind raw SHA256',historical_availability_by_cutoff='UNKNOWN'))
    normalized=ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet'
    d=pd.read_parquet(normalized)
    start=pd.Timestamp('2020-12-23');end=pd.Timestamp('2022-01-31')
    selected=d[pd.to_datetime(d.ex_date).between(start,end)].copy()
    # Pandas missing fields remain empty in CSV; no cash/ratio is fabricated.
    selected['normalized_source_file']=str(normalized.relative_to(ROOT));selected['normalized_source_sha256']=digest(normalized)
    selected['historical_version_qualified']=False;selected['action_scope_complete']=False
    selected['event_at_or_before_decision']=pd.to_datetime(selected.ex_date).le(pd.Timestamp(DAY))
    with safe_path(B/'positive_actions_warmup_and_outcome_NOT_QUALIFIED.csv').open('x') as f:selected.to_csv(f,index=False)
    sources_unique={r['file']:r for r in sources};rows=[]
    for f,r in sources_unique.items():
        assert digest(ROOT/f)==r['sha256']
        exact='capture_availability_upper_bound' in r
        row=dict(r,inspected_this_mission_at_utc=now(),historical_publication_at=r.get('historical_publication_at'),
            original_retrieved_at_utc=r.get('retrieved_at_utc',r.get('actual_retrieved_at_utc')),
            exact_availability_upper_bound=r.get('capture_availability_upper_bound'),
            historically_available_exact_version='PASS_CAPTURE_BOUND_ONLY' if exact else 'UNKNOWN',
            complete_cutoff_pool_qualified=False)
        if not row['original_retrieved_at_utc']:row['retrieval_clock_status']='UNKNOWN; retained precise local provenance, no timestamp inferred'
        rows.append(row)
    save(B/'complete_raw_evidence_manifest.json',dict(recorded_at_utc=now(),artifacts=rows,new_network_requests=20,
        raw_sources_sha256_verified=len(rows),modern_retrieval_not_historical_publication=True,
        original_raw_bytes_reused_without_modification=True,positive_action_rows=len(selected),complete_scope_qualified=False))
    table(B/'artifact_availability_matrix.csv',[dict(file=r['file'],sha256=r['sha256'],
        source_url=r.get('url','Precise local provenance: '+r['file']),actual_original_retrieval_at_utc=r['original_retrieved_at_utc'],
        embedded_source_date=r.get('embedded_document_date',r.get('document_date',r.get('session',r.get('date')))),
        availability_bound=r['exact_availability_upper_bound'],availability_status=r['historically_available_exact_version'],
        full_master_bridge_supported=False) for r in rows])
    save(B/'manual_document_annotations.json',dict(method='Visual review of rendered original PDF pages; annotations are derived, not original source bytes',
        ocr_limitation='tesseract installed but English traineddata absent; stderr retained; no language/package installation',
        dates_visually_verified={'CML50827':'2021-12-30','CML50803':'2021-12-29','CML50811':'2021-12-29','CML50806':'2021-12-29','SURV50843':'2021-12-30','SURV50857':'2021-12-31'},
        raw_date_typo_preserved=dict(source='CML50827',document_date='2021-12-30',raw_effective_text='January 03, 2021',normalized_effective_date=None),
        all_annotation_source_hashes_in='complete_raw_evidence_manifest.json',
        render_hashes={str(p.relative_to(ROOT)):digest(p) for p in sorted((B/'ocr').glob('*.png'))},
        artifact_dates_do_not_establish_historical_version_availability=True))
    print(json.dumps(dict(bound_sources=len(rows),positive_action_rows=len(selected),new_network_requests=20)))


if __name__=='__main__':main()
