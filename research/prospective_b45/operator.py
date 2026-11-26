"""Explicit local commands; no scheduler or collection on app startup."""
import argparse,gzip,json,hashlib,time,io
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from paper_trading.research_adapter import ResearchAdapter
from paper_trading.b3_universe import resolve
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.rama_rank.core import FEATURES
from .ledger import Ledger,clock,sha
from .data import DataChain
from .service import ResearchService
from .provider import HistoricalCandleSource,SourceFailure

OUT=ROOT/'outputs/b4_5/v1'
DB=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'

def freeze(store):
    old=ROOT/'outputs/b4_3/v2';a=json.loads((old/'models/ridge_2023.json').read_text());p=pd.read_parquet(old/'feature_label_panel.parquet')
    train=p[p.eligible_feature&p.target_rank.notna()&p.target_end.lt('2021-01-01')]
    a['indicator_indices']=np.flatnonzero(train[FEATURES].isna().any().to_numpy()).tolist()
    original=json.loads((old/'preregistration.json').read_text());symbols=list(pd.read_parquet(old/'screened_returns.parquet').columns)
    instruments=ResearchAdapter().instruments
    spec=dict(version='B45_RIDGE_2023_FROZEN_V1',hypothesis='Frozen Ridge ranks versus fixed20-session momentum; no claim of alpha',
        artifact=a,artifact_hash=sha(a),original_artifact_sha256=digest(old/'models/ridge_2023.json'),feature_names=FEATURES,
        code_hashes={str(p):digest(p) for p in [Path(__file__).with_name(n) for n in ['ledger.py','data.py','service.py','evaluation.py','operator.py']]+[ROOT/'research/rama_rank/core.py']},
        universe={s:'NSE_EQ|'+instruments[s]['isin'] for s in symbols},training_start='2017-07-21',training_cutoff='2020-11-13',
        horizon=20,minimum_stocks=15,minimum_history=126,price_basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',
        missing_policy='abstain current nonfinite features; no new imputation fitting',cadence='operator after stable completed close, before next session opens',
        primary_metric='paired date-level Ridge-minus-momentum Spearman IC',minimum_scored_dates=126,
        statistics=dict(hac_lags=40,bootstrap_block=40,bootstrap_repeats=1000,seed=45,holm_family=['ridge_vs_momentum'],alpha=.05,nonoverlap_stride=20,interim='counts and descriptive metrics only; no early promotion',criteria='126 matched scored dates; paired mean>0, lower95%block>0 and Holm p<.05; per-quarter and nonoverlap stability for manual review, never automatic promotion'),
        adjustment_policy='exclude any action-crossing required interval; no total-return or execution claims',
        selection_history='B4.3 Ridge alpha100 selected on prior validation; B4.4 retrospective exploratory selection; exposed2024-2025 not fresh validation',
        no_retuning=True,xgb='OMITTED optional control: keep fixed Ridge/momentum scope',activation='OFF; no scheduler',training_protocol_hash=sha(original))
    return ResearchService(store).freeze(spec)

def collect(store):
    silence_upstream_logs();source=HistoricalCandleSource(load_settings());data=DataChain(store);receipts=[]
    # Two pilot stocks chosen from B4.4 data cleanliness, never profitability.
    try:
        raw,meta=source.get('master');h=hashlib.sha256(raw).hexdigest();path=OUT/'private'/('master.'+h+'.gz')
        if not path.exists():write_new(path,raw);path.chmod(0o600)
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as compressed:expanded=compressed.read(100_000_001)
        if len(expanded)>100_000_000:raise SourceFailure('EXPANDED_MASTER_LIMIT')
        mapping,report=resolve(json.loads(expanded),ResearchAdapter().instruments)
        store.append('SOURCE','MASTER:'+meta['retrieved_at'],meta|dict(payload_hash=h,mapped=len(mapping)))
    except (SourceFailure,ValueError,OSError) as exc:
        reason=str(exc) if isinstance(exc,SourceFailure) else 'MASTER_INVALID'
        return store.append('SOURCE_FAILURE','FAILURE:'+clock().isoformat(),dict(reason=reason))
    by={v['symbol']:v for v in mapping.values()};today=clock().astimezone(__import__('zoneinfo').ZoneInfo('Asia/Kolkata')).date();start=today-timedelta(days=10)
    for symbol in ['ICICIBANK','INFY']:
        identity=by.get(symbol)
        if not identity:receipts.append(dict(symbol=symbol,status='CURRENT_IDENTITY_UNAVAILABLE'));continue
        key=identity['instrument_key']
        data.register('IDENTITY',dict(version='CURRENT_MASTER_'+h[:12],source=meta['url'],source_hash=h,symbol=symbol,isin=identity['isin'],instrument_key=key,exchange='NSE',
            effective_from=str(today),effective_to=str(today),active=True,compatible_history=False,reorganization=False,
            limitation='current BOD observation only; no historical effective interval inferred'))
        for kind in ['actions','daily','daily']:
            try:
                if kind=='daily' and receipts and receipts[-1].get('kind')=='daily':time.sleep(2.1)
                payload,receipt=source.get(kind,key,str(start),str(today));hsh=hashlib.sha256(payload).hexdigest();path=OUT/'private'/f'{symbol}.{kind}.{hsh}.json'
                body=json.loads(payload)
                if body.get('status')!='success':raise SourceFailure('UNSUCCESSFUL_PAYLOAD')
                if not path.exists():write_new(path,payload);path.chmod(0o600)
                receipt.update(symbol=symbol,kind=kind,payload_hash=hsh,path=str(path.relative_to(ROOT)));receipts.append(receipt)
                store.append('SOURCE','SOURCE:'+receipt['retrieved_at']+':'+kind,receipt)
                if kind=='actions':
                    data.register('ACTIONS',dict(version='UPSTOX_ACTIONS_'+hsh[:12],source=receipt['url'],payload_hash=hsh,instrument_key=key,
                        coverage_complete=False,coverage_start=None,coverage_end=None,price_basis='UNKNOWN',events=body.get('data',[]),
                        source_published_at=None,establishes_absence=False,reason='API lists events; not complete absence/adjustment policy evidence'))
                else:
                    result=data.ingest(body,key,raw_hash=hsh,retrieved_at=receipt['retrieved_at'])
                    write_new(OUT/'collections'/f'{sha(receipt)}.json',json.dumps(result,indent=2,allow_nan=False).encode())
            except (SourceFailure,ValueError,OSError) as exc:
                reason=str(exc) if isinstance(exc,SourceFailure) else 'PAYLOAD_OR_VALIDATION_FAILED'
                receipts.append(dict(symbol=symbol,kind=kind,status=reason));store.append('SOURCE_FAILURE','FAILURE:'+clock().isoformat(),dict(symbol=symbol,kind=kind,reason=reason))
                if reason in ('AUTHENTICATION_REJECTED','ACCESS_DENIED','RATE_LIMITED_STOP'):return receipts
    return receipts

def main():
    p=argparse.ArgumentParser();p.add_argument('--db',default=str(DB));p.add_argument('--dry-run',action='store_true')
    sub=p.add_subparsers(dest='cmd',required=True)
    for n in ['status','verify','freeze','collect','off','enable-passive','dry-run-mode','evaluate']:sub.add_parser(n)
    reg=sub.add_parser('register');reg.add_argument('kind',choices=['CALENDAR','IDENTITY','ACTIONS']);reg.add_argument('file')
    preview=sub.add_parser('preview');preview.add_argument('session')
    predict=sub.add_parser('record');predict.add_argument('session')
    score=sub.add_parser('score');score.add_argument('prediction_hash')
    hist=sub.add_parser('history');hist.add_argument('--limit',type=int,default=20)
    args=p.parse_args();store=Ledger(args.db,test=args.dry_run);service=ResearchService(store)
    if args.cmd=='freeze':result=freeze(store)
    elif args.cmd=='collect':
        if store.test:raise ValueError('real collection forbidden in fixture namespace')
        result=collect(store)
    elif args.cmd=='register':result=DataChain(store).register(args.kind,json.loads(Path(args.file).read_text()))
    elif args.cmd=='off':result=service.mode('OFF',operator=True)
    elif args.cmd=='enable-passive':result=service.mode('PASSIVE',operator=True)
    elif args.cmd=='dry-run-mode':result=service.mode('DRY_RUN')
    elif args.cmd=='record':result=service.attempt(args.session)
    elif args.cmd=='score':result=service.score(args.prediction_hash)
    elif args.cmd=='evaluate':result=__import__('research.prospective_b45.evaluation',fromlist=['evaluation']).evaluation(store)
    elif args.cmd=='preview':
        e=service.data.latest('FREEZE')
        try:
            if not e:raise ValueError('MODEL_NOT_FROZEN')
            f=service.features(e['payload'],args.session);result=dict(status='FEATURES_READY',eligible=f['assets'],feature_cutoff=f['feature_cutoff'],recorded=False)
        except ValueError as exc:result=dict(status='ABSTAIN',reason=str(exc),recorded=False)
    elif args.cmd=='history':result=store.events()[-max(1,min(args.limit,100)):]
    elif args.cmd=='verify':result=dict(integrity='VERIFIED',events=len(store.events()))
    else:result=service.status()
    print(json.dumps(result,indent=2,allow_nan=False,default=str))

if __name__=='__main__':main()
