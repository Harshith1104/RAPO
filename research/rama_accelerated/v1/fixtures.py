"""Invented QA security paths/calendar, never presented as observed market data."""
from datetime import date,timedelta
from common import *
from archive import InactiveCollector,snapshot,review_for

def documents(n=105):
 dates=[];d=date(2040,1,2)
 while len(dates)<160:
  if d.weekday()<5:dates.append(d.isoformat())
  d+=timedelta(days=1)
 i=next(i for i in range(65,100) if dates[i][:7]!=dates[i-1][:7]);day=dates[i]
 cal=[dict(session=s,open=s+'T09:15:00+05:30',close=s+'T15:30:00+05:30') for s in dates]
 masters=[];bars=[]
 for k in range(n):
  sid=f'QA{k:03d}';isin='INE040A01034' # assign unique checksum-valid generated ISINs below
  base='INE'+str(k).zfill(8)
  isin_ok=module('_qa_isin',ROOT/'research/rama_readiness_program/v1/validation.py').isin_ok
  isin=next(base+str(d) for d in range(10) if isin_ok(base+str(d)))
  masters.append(dict(security_id=sid,symbol=sid,isin=isin,valid_from='2030-01-01',listing_date='2030-01-01',series='EQ',status='ACTIVE',instrument_type='ORDINARY_FULLY_PAID_EQUITY',fully_paid=True,listing_sessions=1000,listing_history_supported=True))
  for j,s in enumerate(dates):
   # Artificial varying momentum/reversal shape; no coefficient is fitted.
   level=100*(1+.0002*(k%11-5))**j*(1+.002*__import__('math').sin(j*.8+k*.31))
   bars.append(dict(security_id=sid,session=s,isin=isin,open=level*.999,high=level*1.02,low=level*.98,close=level,volume=100000,
    turnover=100000000-k*10000,volume_unit='SHARES',turnover_unit='INR',unit_scope_supported=True,TR_supported=True,TR_level=level))
 def doc(kind,records):return dict(schema='RAMA_RESEARCH_SOURCE_V1',kind=kind,asof_session=day,export_complete=True,records=records)
 none=lambda kind:dict(event_id='QA_NONE_'+kind,security_id='QA_SCOPE',effective_date='2030-01-01',event_type='NONE',payoff_known=False)
 docs={k:doc(k,r) for k,r in [('MASTER',masters),('BARS',bars),('CALENDAR',cal),('ACTIONS',[none('ACTIONS')]),('STATUS',[none('STATUS')]),('EXIT',[none('EXIT')])]}
 return day,docs

def ingest_docs(root,docs):
 archive=InactiveCollector(root,capture_class='SYNTHETIC_QA');events=[]
 for kind,doc in docs.items():
  # Only feature-window bars in initial forecast source; future outcome records
  # are provided later as a distinct synthetic amended version in tests/demo.
  shards=[doc]
  if kind=='BARS':
   ids=sorted({r['security_id'] for r in doc['records']});shards=[dict(doc,records=[r for r in doc['records'] if r['security_id'] in ids[i:i+25]]) for i in range(0,len(ids),25)]
  for i,part in enumerate(shards):
   key='QA_COMPLETE_'+kind+'_'+str(i)
   meta=dict(kind=kind,logical_key=key,format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/'+kind.lower(),embedded_date=doc['asof_session'],version_label='QA_V1',http_status=200)
   events.append(archive.ingest('QA_SOURCE_'+kind+'_'+str(i),canonical(part).encode(),meta))
 return archive,events

def fixture(root,n=105):
 day,docs=documents(n);allbars=docs['BARS']['records'];cal=docs['CALENDAR']['records'];sessions=[r['session'] for r in cal];i=sessions.index(day)
 docs['BARS']['records']=[r for r in allbars if sessions[i-61]<=r['session']<=sessions[i-2]]
 archive,events=ingest_docs(root,docs);review=review_for(events);s=snapshot(archive,day+'T09:00:00+05:30',review)
 return dict(day=day,docs=docs,allbars=allbars,archive=archive,events=events,review=review,snapshot=s)

def amended_outcome(fx):
 archive=fx['archive'];latest=[e for e in fx['events'] if e['payload']['intent']['metadata']['kind']!='BARS']
 for old in fx['events']:
  if old['payload']['intent']['metadata']['kind']!='BARS':continue
  with archive.connect() as c:original=json.loads(c.execute('SELECT raw FROM objects WHERE sha256=?',(old['payload']['intent']['body_sha256'],)).fetchone()[0])
  ids={r['security_id'] for r in original['records']}
  doc=dict(fx['docs']['BARS'],records=[r for r in fx['allbars'] if r['security_id'] in ids]);meta=dict(old['payload']['intent']['metadata'],amends=old['event_hash'],version_label='QA_V2_OUTCOME')
  latest.append(archive.ingest('QA_OUTCOME_'+meta['logical_key'],canonical(doc).encode(),meta))
 cut=fx['docs']['CALENDAR']['records'][-1]['close']
 return snapshot(archive,cut,review_for(latest))
