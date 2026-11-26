"""Explicit session calendar, observed daily-bar revisions and scoped evidence."""
import math,re
from dataclasses import dataclass
from datetime import timedelta
from zoneinfo import ZoneInfo
from .ledger import instant,sha
IST=ZoneInfo('Asia/Kolkata')

@dataclass(frozen=True)
class CompletionPolicy:
    version:str='B45_STABLE_2_POST_CLOSE_30MIN_V1'
    post_close_minutes:int=30
    separation_seconds:int=2
    def __post_init__(self):
        if not self.version or self.post_close_minutes<30 or self.separation_seconds<2:raise ValueError('unsafe completion policy')

def calendar(value):
    sessions=value.get('sessions',[])
    if not value.get('source') or not value.get('version') or not sessions:raise ValueError('calendar evidence required')
    dates=[r['session_date'] for r in sessions]
    if dates!=sorted(set(dates)):raise ValueError('unordered/duplicate calendar')
    for row in sessions:
        start,end=instant(row['start']),instant(row['end'])
        if end<=start or str(end.astimezone(IST).date())!=row['session_date'] or row.get('type') not in ('REGULAR','SPECIAL'):raise ValueError('invalid session')
    return {r['session_date']:r for r in sessions}

def normalize(row,key):
    if not re.fullmatch(r'NSE_EQ\|IN[A-Z0-9]{9}[0-9]',key) or not isinstance(row,list) or len(row)!=7:raise ValueError('daily schema/key invalid')
    stamp=instant(row[0]);local=stamp.astimezone(IST)
    if local.hour!=0 or local.minute!=0 or not isinstance(row[0],str) or not row[0].endswith('+05:30'):raise ValueError('daily candle must start at midnight IST')
    nums=row[1:6]
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in nums):raise ValueError('non-numeric candle')
    o,h,l,c,v=nums
    if min(o,h,l,c)<=0 or l>min(o,c) or h<max(o,c) or h<l or v<0 or v%1:raise ValueError('invalid OHLC/volume')
    return dict(session_date=str(local.date()),provider_candle_timestamp=row[0],open=o,high=h,low=l,close=c,volume=int(v),instrument_key=key)

class DataChain:
    def __init__(self,ledger,policy=None):self.ledger=ledger;self.policy=policy or CompletionPolicy()
    def register(self,kind,value):
        if kind not in ('CALENDAR','IDENTITY','ACTIONS'):raise ValueError('unknown evidence')
        if not value.get('source') or not value.get('version'):raise ValueError('evidence attribution missing')
        if kind=='CALENDAR':calendar(value)
        if kind=='IDENTITY':
            if value['instrument_key']!='NSE_EQ|'+value['isin'] or value.get('exchange')!='NSE':raise ValueError('identity key mismatch')
            if value['effective_from']>value['effective_to']:raise ValueError('identity interval')
        if kind=='ACTIONS' and value.get('coverage_complete'):
            if not value.get('coverage_evidence') or not value.get('coverage_start') or not value.get('coverage_end'):raise ValueError('absence requires evidence, not empty API')
            if value['coverage_start']>value['coverage_end'] or any(not e.get('ex_date') or not e.get('event_type') for e in value.get('events',[])):raise ValueError('action evidence schema invalid')
        return self.ledger.append(kind,kind+':'+sha(value),value)
    def latest(self,kind,key=None,as_of=None):
        rows=[e for e in self.ledger.events() if e['kind']==kind and (key is None or e['payload'].get('instrument_key')==key) and (as_of is None or instant(e['created_at'])<=instant(as_of))]
        return rows[-1] if rows else None
    def ingest(self,payload,key,*,raw_hash,retrieved_at):
        now=instant(self.ledger.now());retrieved=instant(retrieved_at)
        if retrieved>now or (now-retrieved).total_seconds()>300:raise ValueError('stale/future retrieval')
        cal=self.latest('CALENDAR')
        if not cal:raise ValueError('calendar unavailable')
        sessions=calendar(cal['payload']);rows=payload.get('data',{}).get('candles')
        if payload.get('status')!='success' or not isinstance(rows,list) or not rows:raise ValueError('missing candles')
        bars={}
        for row in rows:
            bar=normalize(row,key);date=bar['session_date']
            if date in bars and bars[date]!=bar:raise ValueError('conflicting duplicate candle')
            bars[date]=bar
        results=[]
        for date,bar in sorted(bars.items()):
            if date not in sessions:results.append(dict(session_date=date,status='CALENDAR_UNSUPPORTED'));continue
            event_key=f'BAR:{key}:{date}:{retrieved.isoformat()}:{raw_hash}'
            existing=next((e for e in self.ledger.events() if e['event_key']==event_key),None)
            if existing:results.append(existing['payload']|dict(event_hash=existing['record_hash']));continue
            prior=[e for e in self.ledger.events() if e['kind']=='BAR' and e['payload']['instrument_key']==key and e['payload']['session_date']==date]
            old=prior[-1] if prior else None;content=sha(bar);revision=1 if not old else old['payload']['data_revision']+(old['payload']['content_hash']!=content)
            if old and retrieved<instant(old['payload']['retrieved_at']):raise ValueError('out-of-order provider observation')
            same=old is not None and old['payload']['content_hash']==content
            end=instant(sessions[date]['end'])+timedelta(minutes=self.policy.post_close_minutes)
            stable=bool(same and retrieved>=end and instant(old['payload']['retrieved_at'])>=end and (retrieved-instant(old['payload']['retrieved_at'])).total_seconds()>=self.policy.separation_seconds)
            # Two identical post-close observations establish our conservative completion policy, not exchange finality.
            b=bar|dict(provider_name='Upstox',source_timezone='Asia/Kolkata',retrieved_at=retrieved.isoformat(),validation_completed_at=now.isoformat(),
                first_observed_at=prior[0]['created_at'] if prior else now.isoformat(),source_published_at=None,data_revision=revision,payload_hash=raw_hash,content_hash=content,
                completion_policy=self.policy.version,completion_status='STABLE_COMPLETED' if stable else 'PENDING_STABILITY_OR_CLOSE',
                completion_qualified_at=now.isoformat() if stable else None,eligible_for_prediction_at=None,
                identity_version=(self.latest('IDENTITY',key) or {}).get('payload',{}).get('version'),calendar_hash=sha(cal['payload']))
            event=self.ledger.append('BAR',event_key,b);results.append(b|dict(event_hash=event['record_hash']))
            if old and not same:
                self.ledger.append('REVISION','REVISION:'+event['record_hash'],dict(instrument_key=key,session_date=date,previous=old['record_hash'],current=event['record_hash']))
                for p in self.ledger.events():
                    affected={e['record_hash'] for e in prior if e['payload']['content_hash']!=content}
                    if p['kind']=='PREDICTION' and affected.intersection(p['payload']['input_event_hashes']):
                        self.ledger.append('INVALIDATION','REVISION_INVALIDATES:'+p['record_hash']+':'+event['record_hash'],dict(prediction_hash=p['record_hash'],reason='INPUT_REVISED',revision=event['record_hash']))
        return results
    def scoped(self,key,start,end,as_of):
        identity=self.latest('IDENTITY',key,as_of);action=self.latest('ACTIONS',key,as_of);reasons=[]
        if not identity or not identity['payload'].get('compatible_history') or identity['payload'].get('reorganization') or not identity['payload'].get('active') or identity['payload']['effective_from']>start or identity['payload']['effective_to']<end:
            reasons.append('IDENTITY_CHAIN_UNSUPPORTED')
        a=action['payload'] if action else {}
        if not a.get('coverage_complete') or a.get('coverage_start','9999')>start or a.get('coverage_end','')<end or a.get('price_basis')!='UNADJUSTED_CONSISTENT_PRICE_RETURN':reasons.append('ACTION_OR_UNIT_COVERAGE_UNSUPPORTED')
        if any(start<=e.get('ex_date','')<=end for e in a.get('events',[])):reasons.append('ACTION_INTERVAL_EXCLUDED')
        return reasons,identity,action
