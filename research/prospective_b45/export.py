"""Versioned local evidence projections; originals and account DBs are untouched."""
import json,hashlib,gzip
from datetime import datetime
from .operator import OUT,DB,freeze,ROOT
from .ledger import Ledger,clock,sha
from .readiness import readiness
from .service import ResearchService
from .evaluation import evaluation
from research.nse_data_recovery.controls import json_new,digest

def normalized_actions(event,sources):
    p=event['payload'];receipt=next(e['payload'] for e in sources if e['payload'].get('payload_hash')==p['payload_hash']);result=[]
    for a in p['events']:
        fields={d['name'].lower():d['value'] for d in a.get('event_details',[])}
        def date(name):
            value=fields.get(name)
            try:return datetime.strptime(value,'%d %b %Y').date().isoformat() if value else None
            except ValueError:return None
        result.append(dict(isin=p['instrument_key'].split('|')[1],instrument_key=p['instrument_key'],event_type=a.get('name'),
            announcement_date=date('announcement date'),ex_date=date('ex dividend date') or date('ex date'),record_date=date('record date'),effective_date=None,
            amount=a.get('amount'),ratio=a.get('ratio'),original_source=p['source'],payload_hash=p['payload_hash'],retrieved_at=receipt['retrieved_at'],
            earliest_independently_established_availability=None,observed_availability_at=event['created_at'],adjustment_policy='EXCLUDE_CROSSING_INTERVAL_UNTIL_SUPPORTED',
            establishes_absence=False,coverage_complete=False,evidence='BROKER_RETURNED_EVENT_NOT_EXCHANGE_ENTITLEMENT_CERTIFICATION'))
    return result

def main(run=None):
    target=OUT if run is None else OUT/'snapshots'/run
    if run is not None and not __import__('re').fullmatch(r'final-v[0-9]+',run):raise ValueError('versioned snapshot required')
    store=Ledger(DB);e=freeze(store);json_new(target/'frozen_experiment_manifest_v2.json',dict(reason='Final implementation/code hashes; earlier development freezes retained OFF, no observations issued',**e))
    s=ResearchService(store);r=readiness(store)
    store.append('ABSTAIN','READINESS:'+sha(r),dict(signal_session=r['signal_session'],reason=r['feature_check'],eligible_stocks=r['eligible_stocks'],minimum_stocks=15,mode='OFF',prediction_recorded=False))
    events=store.events();sources=[e for e in events if e['kind']=='SOURCE'];bars=[e for e in events if e['kind']=='BAR'];latest={}
    for b in bars:latest[(b['payload']['instrument_key'],b['payload']['session_date'])]=b
    json_new(target/'source_availability.json',dict(schema_version='B45_SOURCES_V1',sources=sources,failures=[e for e in events if e['kind']=='SOURCE_FAILURE'],
        request_count=len(sources),authorized_daily_requests=4,provider_publication_time_known=False,
        storage='Private0600 authorized local research payloads only; no redistribution permission inferred',
        originals=[dict(path=str(p.relative_to(ROOT)),sha256=digest(p),bytes=p.stat().st_size) for p in sorted((OUT/'private').glob('*'))]))
    json_new(target/'identity_map.json',dict(schema_version='B45_IDENTITY_V1',pilot_events=[e for e in events if e['kind']=='IDENTITY'],
        unresolved_chains=['BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'],historical_source='outputs/b4_3/v2/observed_identity_mapping.json',historical_source_hash=digest(ROOT/'outputs/b4_3/v2/observed_identity_mapping.json'),
        no_symbol_only_splice=True,current_master_is_not_historical_effective_evidence=True))
    json_new(target/'corporate_action_register.json',dict(schema_version='B45_ACTIONS_V1',events=[a for e in events if e['kind']=='ACTIONS' for a in normalized_actions(e,sources)],coverage_complete=False,no_adjustments_applied=True))
    json_new(target/'completed_candles.json',dict(schema_version='B45_CANDLES_V1',observations=bars,distinct_latest=list(latest.values())))
    json_new(target/'validation_results.json',dict(schema_version='B45_VALIDATION_V1',bar_observations=len(bars),distinct_observations=len(latest),completion_qualified=sum(e['payload']['completion_status']=='STABLE_COMPLETED' for e in latest.values()),
        model_eligible=0,source_published_at=None,expected_but_not_returned=[dict(symbol=x,session='2026-10-23',status='MISSING_NO_SUBSTITUTION') for x in ('ICICIBANK','INFY')]))
    json_new(target/'eligibility_decisions.json',r);json_new(target/'feature_provenance.json',dict(status=r['feature_check'],point_in_time_features=[],why='No qualified cross-sectional input; never manufactured',minimum_history=126))
    json_new(target/'ledger_projection.json',dict(schema_version='B45_LEDGER_EXPORT_V1',events=[e for e in events if e['kind'] in ('PREDICTION','SCORE','REVISION','INVALIDATION','ABSTAIN')],hashchain_head=events[-1]['record_hash'],namespace='REAL_OBSERVATION'))
    json_new(target/'scoring_configuration.json',e['payload']['statistics']);json_new(target/'model_hashes.json',dict(artifact_hash=e['payload']['artifact_hash'],original_artifact_sha256=e['payload']['original_artifact_sha256'],processing=e['payload']['code_hashes']))
    json_new(target/'status.json',s.status()|dict(readiness=r,evaluation=evaluation(store)))
    print('Exported real authorized evidence. Recorder OFF;0 genuine predictions;0 genuine outcomes.')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--run');main(p.parse_args().run)
