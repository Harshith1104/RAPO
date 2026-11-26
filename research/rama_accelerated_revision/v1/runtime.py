"""Focused synthetic wrappers; reuse old archive/scoring/IC, never enable real IO."""
import math
from types import SimpleNamespace
import numpy as np
from common import *
old_archive,old_eval,old_fixtures=reuse()

QA_PERMISSION=dict(classification='SYNTHETIC_QA_ONLY',offline_review_authorized=True,provider_permission=False)
def qa_permission(value):
 if value!=QA_PERMISSION:raise PermissionError('OFFLINE_SYNTHETIC_PERMISSION_REQUIRED_NO_REAL_ENTITLEMENT')
def revision_binding():
 return dict(protocol_hash=sha(read(OUT/'protocol_config.json')),
  wrapper_sources={str(p.relative_to(ROOT)):digest(p) for p in sorted(CODE.glob('*.py')) if p.name in ['runtime.py','common.py']},
  reused_sources={str(p.relative_to(ROOT)):digest(p) for folder,names in [
   ('research/rama_accelerated/v1',['evaluation.py','archive.py','common.py']),
   ('research/rama_readiness_program/v1',['collector.py','validation.py','common.py'])] for p in [ROOT/folder/n for n in names]})

class RevisionArchive:
 def __init__(self,root,*,capture_class='SYNTHETIC_QA',permission=None):
  if capture_class!='SYNTHETIC_QA':raise PermissionError('GENUINE_AND_RETROSPECTIVE_CAPTURE_DISABLED')
  qa_permission(permission)
  self.root=Path(root);self.source=old_archive.InactiveCollector(self.root/'source',capture_class=capture_class)
  self.receipts=old_archive.InactiveCollector(self.root/'receipts',capture_class=capture_class)
  self.permission=permission
 def ingest(self,key,body,meta):
  qa_permission(self.permission);return self.source.ingest(key,body,meta)
 def snapshot(self,cutoff,review):
  qa_permission(self.permission)
  s=old_archive.snapshot(self.source,cutoff,review);self.retain_snapshot(s);return s
 def _object(self,value):
  body=canonical(value).encode();ident=hashlib.sha256(body).hexdigest()
  atomic_object(self.root/'retained_objects',ident+'.json',body);return ident
 def _read_object(self,ident):
  p=self.root/'retained_objects'/(ident+'.json');body=p.read_bytes()
  if hashlib.sha256(body).hexdigest()!=ident:raise ValueError('RETAINED_OBJECT_HASH_MISMATCH')
  return json.loads(body)
 def _receipt(self,key,kind,day,receipt):
  row=dict(event_id=key,security_id='QA_SCOPE',effective_date=day,event_type=kind,receipt=receipt)
  body=canonical(dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='STATUS',records=[row])).encode()
  meta=dict(kind='STATUS',logical_key=key,format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/receipt',embedded_date=day,version_label='QA_R1',http_status=200)
  return self.receipts.ingest(key,body,meta)
 def retain_snapshot(self,s):
  qa_permission(self.permission);old_eval.check_snapshot(s)
  for event in self.receipts.events():
   r=self._receipt_body(event)
   if r.get('snapshot_hash')==s['snapshot_hash'] and 'full_object' in r:
    if self.replay_snapshot(s['snapshot_hash'])!=s:raise ValueError('SNAPSHOT_REPLAY_BINDING')
    return event
  if old_archive.snapshot(self.source,s['cutoff'],s['scope_review'])!=s:raise ValueError('SNAPSHOT_NOT_EXACT_SOURCE_PROJECTION')
  prefix=self.source.events()
  full=self._object(s);review=self._object(s['scope_review'])
  return self._receipt('SNAPSHOT:'+s['snapshot_hash'],'RETAINED_SNAPSHOT',s['cutoff'][:10],dict(snapshot_hash=s['snapshot_hash'],full_object=full,review_object=review,
   source_prefix_length=len(prefix),source_prefix_head=prefix[-1]['event_hash']))
 def replay_snapshot(self,snapshot_hash):
  qa_permission(self.permission)
  for event in self.receipts.events():
   r=self._receipt_body(event)
   if r.get('snapshot_hash')==snapshot_hash and 'full_object' in r:
    s=self._read_object(r['full_object']);review=self._read_object(r['review_object'])
    old_eval.check_snapshot(s)
    if s['scope_review']!=review or s['snapshot_hash']!=snapshot_hash:raise ValueError('SNAPSHOT_REPLAY_BINDING')
    # Read-only integrity checks include all referenced raw source/manifest bytes.
    events=self.source.events();prefix=events[:r['source_prefix_length']]
    if not prefix or prefix[-1]['event_hash']!=r['source_prefix_head']:raise ValueError('SNAPSHOT_SOURCE_PREFIX_CHANGED')
    known={e['event_hash'] for e in prefix}
    if not set(s['source_event_hashes']).issubset(known):raise ValueError('SNAPSHOT_SOURCE_REFERENCE_MISSING')
    proxy=SimpleNamespace(capture_class='SYNTHETIC_QA',connect=self.source.connect,
     as_of=lambda cutoff:[e for e in prefix if old_archive.instant(e['payload']['intent']['first_seen_at_utc'])<old_archive.instant(cutoff)
      and old_archive.instant(e['payload']['committed_at_utc'])<old_archive.instant(cutoff)])
    if old_archive.snapshot(proxy,s['cutoff'],review)!=s:raise ValueError('SNAPSHOT_REPLAY_SOURCE_PROJECTION_CHANGED')
    return s
  raise ValueError('SNAPSHOT_NOT_RETAINED')
 def _receipt_body(self,event):
  with self.receipts.connect() as c:
   raw=c.execute('SELECT raw FROM objects WHERE sha256=?',(event['payload']['intent']['body_sha256'],)).fetchone()[0]
  return json.loads(raw)['records'][0]['receipt']
 def persist_forecast(self,f):
  validate_forecast(f);ident=self._object(f)
  return self._receipt('FORECAST:'+f['prediction_id'],'SYNTHETIC_FORECAST',f['decision_session'],dict(prediction_id=f['prediction_id'],object=ident))
 def persist_outcome(self,o):
  if o.get('outcome_id')!=sha({k:v for k,v in o.items() if k!='outcome_id'}) or o.get('genuine') is not False:raise ValueError('OUTCOME_RECEIPT_BINDING')
  return self._receipt('OUTCOME:'+o['outcome_id'],'SYNTHETIC_OUTCOME',o['decision_session'],o)
 def primary_outcome(self,prediction_id):
  for event in self.receipts.events():
   r=self._receipt_body(event)
   if r.get('prediction_id')==prediction_id and r.get('status')=='MATURED' and not r.get('pending'):
    if r['outcome_id']!=sha({k:v for k,v in r.items() if k!='outcome_id'}):raise ValueError('OUTCOME_RECEIPT_BINDING')
    return r
  return None
 def acquire(self,*a,**k):raise PermissionError('NETWORK_ACQUISITION_DISABLED')
 def schedule(self,*a,**k):raise PermissionError('SCHEDULING_DISABLED')

def make_forecast(archive,s,decision,*,monthly=None,permission=None):
 qa_permission(permission)
 if archive.replay_snapshot(s['snapshot_hash'])!=s:raise ValueError('RETAINED_SNAPSHOT_REQUIRED')
 f=old_eval.make_forecast(s,decision,monthly=monthly)
 # Daily admission is deliberately retained from the sealed implementation.
 f.pop('prediction_id');f['revision_binding']=revision_binding()
 f['admission_policy']='MONTHLY100_INTERSECT_DAILY_ALL_PAST_GATES_NO_REPLACEMENT'
 f['prediction_id']=sha(f);return f
def validate_forecast(f):
 old_eval.validate_forecast(f)
 if f.get('revision_binding')!=revision_binding():raise ValueError('REVISION_BINDING_CHANGED')

def wealth(entry,endpoint,actions,exits,decision):
 """One original entry share. No implicit unit conversion or last-price fallback."""
 if entry is None or not entry.get('unit_scope_supported') or not entry.get('unit_id'):return None,'ENTRY_UNIT_OR_PRICE_UNKNOWN'
 if not math.isfinite(float(entry['open'])) or entry['open']<=0:return None,'INVALID_ENTRY'
 if len(exits)>1:return None,'AMBIGUOUS_TERMINAL_EVENTS'
 if exits:
  e=exits[0]
  if e.get('payoff_known') is not True or e.get('entitlement_supported') is not True or not e.get('basis_evidence') or e.get('original_unit')!=entry['unit_id'] or e.get('payoff_scope')!='TOTAL_WINDOW_WEALTH_PER_ENTRY_SHARE':return None,'TERMINAL_PAYOFF_UNKNOWN'
  amount=e.get('cash_per_original_share')
  if amount is None or not math.isfinite(float(amount)) or amount<0:return None,'TERMINAL_PAYOFF_UNKNOWN'
  return float(amount)/entry['open']-1,None
 current=entry['unit_id'];holdings={current:1.};cash=0.;keys=set()
 for e in actions:
  if not e.get('entitlement_supported') or not e.get('basis_evidence'):return None,'ACTION_ENTITLEMENT_UNKNOWN'
  if e['effective_date']==decision:
   if e.get('entry_entitlement')!='EXCLUDED_OFFICIAL_EX_OPEN':return None,'ENTRY_ACTION_BASIS_UNKNOWN'
   if e['event_type'] in ['SPLIT','BONUS'] and e.get('to_unit')!=current:return None,'ENTRY_ACTION_UNIT_CONFLICT'
   continue
  key=(e['effective_date'],e.get('economic_order'))
  if type(key[1]) is not int or key[1]<1 or key in keys:return None,'ECONOMIC_ACTION_ORDER_UNKNOWN'
  keys.add(key)
 for e in sorted([a for a in actions if a['effective_date']!=decision],key=lambda a:(a['effective_date'],a['economic_order'])):
  if e['event_type'] in ['SPLIT','BONUS']:
   factor=e.get('share_factor')
   if e.get('from_unit')!=current or not e.get('to_unit') or e['to_unit'] in holdings or factor is None or not math.isfinite(float(factor)) or factor<=0:return None,'ACTION_UNIT_TRANSITION_UNKNOWN'
   holdings[e['to_unit']]=holdings[current]*factor;current=e['to_unit']
  elif e['event_type']=='DIVIDEND':
   amount=e.get('cash_per_share');basis=e.get('entitlement_unit')
   if basis not in holdings or amount is None or not math.isfinite(float(amount)) or amount<0:return None,'DIVIDEND_UNIT_BASIS_UNKNOWN'
   cash+=holdings[basis]*amount
  else:return None,'COMPLEX_ACTION_PAYOFF_UNKNOWN'
 if endpoint is None or not endpoint.get('unit_scope_supported') or endpoint.get('unit_id')!=current:return None,'ENDPOINT_UNIT_OR_PRICE_UNKNOWN'
 price=endpoint.get('close')
 if price is None or not math.isfinite(float(price)) or price<=0:return None,'INVALID_ENDPOINT'
 return (holdings[current]*price+cash)/entry['open']-1,None

def mature(archive,f,s,asof,*,permission=None):
 qa_permission(permission);validate_forecast(f);old_eval.check_snapshot(s)
 if archive.replay_snapshot(s['snapshot_hash'])!=s:raise ValueError('RETAINED_SNAPSHOT_REQUIRED')
 instant=old_archive.instant
 if instant(s['cutoff'])>instant(asof):raise ValueError('OUTCOME_SOURCE_NOT_AVAILABLE_ASOF')
 core=dict(schema='RAMA_REVISION_SYNTHETIC_OUTCOME_R1',data_class='SYNTHETIC_QA',genuine=False,prediction_id=f['prediction_id'],
  decision_session=f['decision_session'],asof=asof,evidence_snapshot_hash=s['snapshot_hash'],returns={},pending={},censored={},status='PENDING')
 marks=f['calendar_marks'];end=f['outcome_sessions'][-1]
 if instant(asof)<=instant(marks[4]['close']):return core|dict(outcome_id=sha(core))
 actual=[r for r in s['documents']['CALENDAR']['records'] if f['decision_session']<=r['session']<=f['grace_session']]
 if actual!=marks:raise ValueError('OUTCOME_CALENDAR_REVISION_QUARANTINED')
 bars={}
 for r in s['documents']['BARS']['records']:
  key=r['security_id'],r['session']
  if key in bars:raise ValueError('DUPLICATE_OUTCOME_BAR')
  bars[key]=r
 for member in f['cohort']:
  sid=member['security_id']
  events=lambda kind:[r for r in s['documents'][kind]['records'] if r['security_id']==sid and f['decision_session']<=r['effective_date']<=end and r['event_type']!='NONE']
  value,reason=wealth(bars.get((sid,f['decision_session'])),bars.get((sid,end)),events('ACTIONS'),events('EXIT'),f['decision_session'])
  if reason:
   destination=core['censored'] if instant(asof)>instant(marks[9]['close']) else core['pending'];destination[sid]=reason
  else:core['returns'][sid]=value
 core['status']='MATURED' if not core['pending'] else 'PENDING'
 return core|dict(outcome_id=sha(core))

def paired_ic(f,o):
 validate_forecast(f)
 if o.get('status')!='MATURED' or o.get('pending'):return dict(n=0,reason='NOT_MATURED',delta=None)
 result=old_eval.paired_ic(f,o)
 result['matched_outcome_fraction']=result['n']/len(f['cohort'])
 if result['matched_outcome_fraction']<.95:result.update(delta=None,reason='OUTCOME_COVERAGE_BELOW95PCT')
 return result

def effective_dates(values):
 x=np.asarray([np.nan if v is None else v for v in values],dtype=float);valid=np.isfinite(x);n=int(valid.sum())
 if n<2:raise ValueError('INSUFFICIENT_DATE_SERIES')
 center=float(np.nanmean(x));z=x-center;var=float(np.nanmean(z*z))
 if var<=0 or np.ptp(x[valid])==0:raise ValueError('DEGENERATE_DATE_VARIANCE')
 ratios=[]
 for lagmax in [20,60]:
  lrv=var
  for lag in range(1,min(lagmax+1,len(x))):
   pairs=valid[lag:]&valid[:-lag]
   # Scheduled-grid zero-filled covariance: denominators remain n, never
   # compress missing sessions into adjacent observed dates.
   cov=float(np.sum((z[lag:]*z[:-lag])[pairs]))/n
   lrv+=2*(1-lag/(lagmax+1))*cov
  ratios.append(lrv/var)
 D=max(5.,*ratios)
 return dict(usable=n,design_effect_proxy=D,effective_date_proxy=n/D,HAC_ratios=ratios,not_independence_proof=True)

def estimate(values,*,coverage,permission=None):
 qa_permission(permission)
 vals=[None if v is None else float(v) for v in values]
 if any(v is not None and (not math.isfinite(v) or abs(v)>2) for v in vals):raise ValueError('INVALID_PAIRED_IC')
 n=sum(v is not None for v in vals)
 base=dict(data_class='SYNTHETIC_QA',scientific_conclusion_is_fixture=True,genuine=False,not_net_alpha=True)
 if len(vals)!=504 or n<454 or sum(v is not None for v in vals[:252])<200 or sum(v is not None for v in vals[252:])<200 or sum(v is not None for v in vals[::5])<90 or coverage<.95:
  return base|dict(decision='BLOCKED',reason='PREDECLARED_SAMPLE_OR_COVERAGE_GATE')
 try:ess=effective_dates(vals)
 except ValueError as e:return base|dict(decision='BLOCKED',reason=str(e))
 if ess['effective_date_proxy']<40:return base|dict(decision='BLOCKED',reason='EFFECTIVE_DATE_PROXY_BELOW40',effective_dates=ess)
 intervals=[old_eval.uncertainty(vals,replicates=2000,block=b,seed=s) for b,s in [(20,49),(60,50)]]
 low=min(v['CI95'][0] for v in intervals);high=max(v['CI95'][1] for v in intervals);half=(high-low)/2
 precise=half<=.03
 decision='INCONCLUSIVE_PRECISION_TARGET_MISSED' if not precise else 'POSITIVE_PREDICTIVE_ESTIMATE_ONLY' if low>0 else 'NEGATIVE_PREDICTIVE_ESTIMATE_ONLY' if high<0 else 'INCONCLUSIVE_INTERVAL_SPANS_ZERO'
 return base|dict(decision=decision,mean=float(np.nanmean([np.nan if v is None else v for v in vals])),CI95_union=[low,high],halfwidth=half,
  precision_target=.03,precision_target_met=precise,effective_dates=ess,component_intervals=intervals,
  economic_break_even_IC=None,reference005_bounded_below=high<.005)
