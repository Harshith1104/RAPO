"""Versioned current NSE identity projection, separate from historical research.

python -m paper_trading.b3_universe --prepare
One bounded public official-master request. No credential access or broker API.
Old B3 pilot mapping and all historical manifests remain immutable.
"""
import argparse,gzip,hashlib,io,json,re
from datetime import datetime,timezone,timedelta
from pathlib import Path
import httpx
from .b3_config import ROOT
from .b3_connectivity import MASTER_URL

DIRECTORY=ROOT/'outputs/b3_1/v1/mapping'
MAX_EQUITIES=40

def resolve(rows,instruments):
    if not isinstance(rows,list) or not 1<=len(instruments)<=MAX_EQUITIES:raise ValueError('Invalid bounded universe')
    equities=[r for r in rows if isinstance(r,dict) and r.get('exchange')=='NSE' and r.get('segment')=='NSE_EQ' and r.get('instrument_type')=='EQ']
    mapping={};report={}
    for symbol,historical in sorted(instruments.items()):
        exact=[r for r in equities if r.get('trading_symbol')==symbol]
        candidates=exact or [r for r in equities if r.get('isin')==historical['isin']]
        status='AMBIGUOUS_IDENTITY' if len(candidates)>1 else 'OFFICIAL_INSTRUMENT_UNAVAILABLE'
        entry=dict(symbol=symbol,research_isin=historical['isin'],research_identity_as_of=historical.get('identity_as_of'),mapping_status=status,current_identity=None)
        if len(candidates)==1:
            r=candidates[0];isin=r.get('isin','');key=r.get('instrument_key');tick=r.get('tick_size')
            valid=(isinstance(isin,str) and re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}[0-9]',isin) and key=='NSE_EQ|'+isin
                   and isinstance(tick,(int,float)) and not isinstance(tick,bool) and 0<tick<100000
                   and r.get('lot_size',1)==1 and r.get('security_type','NORMAL')=='NORMAL')
            if valid:
                identity=dict(symbol=symbol,trading_symbol=r['trading_symbol'],isin=isin,instrument_key=key,exchange='NSE',segment='NSE_EQ',instrument_type='EQ',series='EQ',tick_size=tick,name=r.get('name',symbol),eligible=True,cas_eligible=r.get('cas_eligible'))
                mapping[key]=identity
                entry.update(mapping_status='MAPPING_VERIFIED',current_identity=identity,
                    identity_relationship='SAME_ISIN_RENAMED_SYMBOL' if r['trading_symbol']!=symbol else 'SAME_ISIN' if isin==historical['isin'] else 'CURRENT_TICKER_IDENTITY_CHANGED_HISTORICAL_CONTINUITY_UNVERIFIED')
            else:entry['mapping_status']='INVALID_OR_INELIGIBLE_OFFICIAL_IDENTITY'
        report[symbol]=entry
    # Two research aliases must not route the same provider key to different stocks.
    collisions={key for key in mapping if sum(e['current_identity'] is not None and e['current_identity']['instrument_key']==key for e in report.values())>1}
    for e in report.values():
        if e['current_identity'] and e['current_identity']['instrument_key'] in collisions:
            e.update(mapping_status='AMBIGUOUS_PROVIDER_KEY',current_identity=None)
    for key in collisions:mapping.pop(key,None)
    return mapping,report

def save(raw,instruments,directory=DIRECTORY,now=None):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:expanded=gz.read(100_000_001)
    if len(expanded)>100_000_000:raise ValueError('Oversize expanded master')
    mapping,report=resolve(json.loads(expanded),instruments)
    source_hash=hashlib.sha256(raw).hexdigest()
    archive=directory/('NSE.'+source_hash+'.json.gz')
    if not archive.exists():
        with archive.open('xb') as f:f.write(raw)
    data=dict(schema_version='UPSTOX_RESEARCH_UNIVERSE_MAPPING_V1',source_url=MASTER_URL,source_sha256=source_hash,source_file=archive.name,
              retrieved_at=(now or datetime.now(timezone.utc)).isoformat(),universe=sorted(instruments),mapping=mapping,instruments=report,
              usage='Existing private local market-data display and virtual ledger; no redistribution or historical continuity certification')
    payload=(json.dumps(data,indent=2,allow_nan=False)+'\n').encode();digest=hashlib.sha256(payload).hexdigest();name='mapping.'+digest+'.json'
    if not (directory/name).exists():
        with (directory/name).open('xb') as f:f.write(payload)
    # Only a new-phase local pointer moves. Neither older mappings nor research do.
    temporary=directory/'current.tmp'
    temporary.write_text(json.dumps(dict(schema_version='UPSTOX_MAPPING_POINTER_V1',file=name,sha256=digest))+'\n');temporary.replace(directory/'current.json')
    return data

def load(instruments,directory=DIRECTORY,now=None):
    try:
        directory=Path(directory);pointer=json.loads((directory/'current.json').read_text());digest=pointer['sha256']
        if not re.fullmatch(r'[0-9a-f]{64}',digest) or pointer['file']!='mapping.'+digest+'.json' or pointer.get('schema_version')!='UPSTOX_MAPPING_POINTER_V1':raise ValueError('Invalid pointer')
        raw=(directory/pointer['file']).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Mapping changed')
        d=json.loads(raw);age=((now or datetime.now(timezone.utc))-datetime.fromisoformat(d['retrieved_at'])).total_seconds()
        if not 0<=age<=86400 or d['source_url']!=MASTER_URL or d['universe']!=sorted(instruments) or d.get('schema_version')!='UPSTOX_RESEARCH_UNIVERSE_MAPPING_V1':raise ValueError('Expired or wrong universe')
        if not re.fullmatch(r'[0-9a-f]{64}',d['source_sha256']):raise ValueError('Invalid source hash')
        if d['source_file']!='NSE.'+d['source_sha256']+'.json.gz':raise ValueError('Invalid source')
        original=(directory/d['source_file']).read_bytes()
        if hashlib.sha256(original).hexdigest()!=d['source_sha256']:raise ValueError('Source changed')
        with gzip.GzipFile(fileobj=io.BytesIO(original)) as gz:expanded=gz.read(100_000_001)
        if len(expanded)>100_000_000:raise ValueError('Oversize source')
        mapping,report=resolve(json.loads(expanded),instruments)
        if mapping!=d['mapping'] or report!=d['instruments']:raise ValueError('Unverifiable identity projection')
        expiry=(datetime.fromisoformat(d['retrieved_at'])+timedelta(hours=24)).isoformat()
        return mapping,{s:e|dict(mapping_expires_at=expiry) for s,e in report.items()}
    except (OSError,KeyError,TypeError,ValueError):
        return {},{s:dict(symbol=s,mapping_status='MAPPING_MISSING_EXPIRED_OR_INVALID',current_identity=None) for s in instruments}

def active(instruments):
    if (DIRECTORY/'current.json').exists():return load(instruments)
    # Backward-compatible B3 startup; transparent pilot-only status until prepared.
    from .b3_connectivity import read_mapping
    mapping=read_mapping();by_symbol={v['symbol']:v for v in mapping.values()}
    return mapping,{s:dict(symbol=s,mapping_status='MAPPING_VERIFIED' if s in by_symbol else 'MAPPING_NOT_PREPARED',current_identity=by_symbol.get(s)) for s in instruments}

def main():
    p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true',required=True);p.parse_args()
    from .research_adapter import ResearchAdapter
    try:
        with httpx.Client(timeout=20,follow_redirects=False) as c:
            with c.stream('GET',MASTER_URL) as r:
                r.raise_for_status();chunks=[];size=0
                for chunk in r.iter_bytes():
                    size+=len(chunk)
                    if size>32_000_000:raise ValueError('Oversize master')
                    chunks.append(chunk)
        d=save(b''.join(chunks),ResearchAdapter().instruments)
        print(json.dumps(dict(status='VERIFIED_PUBLIC_MASTER',mapped=len(d['mapping']),universe=len(d['universe']),source_sha256=d['source_sha256'],exceptions={s:e['mapping_status'] for s,e in d['instruments'].items() if e['current_identity'] is None}),indent=2));return 0
    except Exception:
        print(json.dumps(dict(status='MASTER_ACQUISITION_FAILED',source_url=MASTER_URL,retries=0)));return 1

if __name__=='__main__':raise SystemExit(main())
