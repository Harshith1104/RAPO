"""Inactive synthetic framework; deterministic scores, no fitting or online IO."""
import math
import numpy as np
import scipy,sys
from scipy.stats import rankdata,spearmanr
from common import *
from archive import instant

def model_binding():
 config=read(B/'protocol_config.json')
 sources=[p for p in sorted(CODE.glob('*.py')) if p.name in ['evaluation.py','archive.py','common.py']]+[ROOT/'research/rama_readiness_program/v1'/name for name in ['collector.py','validation.py','common.py']]
 return dict(architecture='FIXED_RANK_BLEND_NO_FIT',protocol_hash=sha(config),source_hashes={str(p.relative_to(ROOT)):digest(p) for p in sources},library_versions=dict(numpy=np.__version__,scipy=scipy.__version__,python=sys.version),
  feature_contract=config['features'],weights=[.5,.5],training_dates=0,retraining='NONE')

def check_snapshot(s):
 if s.get('data_class')!='SYNTHETIC_QA' or s.get('genuine_forward_qualification') is not False:raise PermissionError('SYNTHETIC_FRAMEWORK_ONLY')
 if s['snapshot_hash']!=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']}):raise ValueError('EVIDENCE_SNAPSHOT_HASH_MISMATCH')

def active_members(records,day):
 by={}
 for r in records:
  if r['valid_from']>day:continue
  by.setdefault(r['security_id'],[]).append(r)
 chosen={}
 for sid,rows in by.items():
  last=max(r['valid_from'] for r in rows);latest=[r for r in rows if r['valid_from']==last]
  if len({canonical(r) for r in latest})!=1:raise ValueError('AMBIGUOUS_IDENTITY_VERSION')
  r=latest[0]
  if r.get('valid_to') and day>=r['valid_to']:continue
  if r['status']=='ACTIVE' and r['series']=='EQ' and r['instrument_type']=='ORDINARY_FULLY_PAID_EQUITY' and r['fully_paid'] is True:chosen[sid]=r
 symbols=[r['symbol'] for r in chosen.values()];isins=[r['isin'] for r in chosen.values()]
 if len(symbols)!=len(set(symbols)) or len(isins)!=len(set(isins)):raise ValueError('DUPLICATE_ACTIVE_IDENTITY')
 return chosen

def make_forecast(s,decision,*,monthly=None,data_class='SYNTHETIC_QA'):
 if data_class!='SYNTHETIC_QA':raise PermissionError('GENUINE_RESEARCH_FORECAST_DISABLED')
 check_snapshot(s);config=read(B/'protocol_config.json');cutoff=decision+'T09:00:00+05:30'
 if instant(s['cutoff'])!=instant(cutoff):raise ValueError('SNAPSHOT_FORECAST_CUTOFF_MISMATCH')
 docs=s['documents'];cal=docs['CALENDAR']['records'];sessions=[r['session'] for r in cal]
 if len(set(sessions))!=len(sessions) or sorted(sessions)!=sessions:raise ValueError('CANONICAL_SESSION_IDENTITY')
 i=sessions.index(decision)
 if i<61 or i+9>=len(sessions):raise ValueError('EXACT60_OR_MATURITY_CALENDAR_SCOPE')
 if instant(cutoff)>=instant(cal[i]['open']):raise ValueError('FORECAST_NOT_BEFORE_OPEN')
 info=sessions[i-2];lookback=sessions[i-61:i-1]
 if len(lookback)!=60:raise ValueError('EXACT60_REQUIRED')
 # Same-date pre-open master/status/action/exit scope is required in this lab;
 # an old complete export cannot masquerade as current without a change bridge.
 for kind in ['MASTER','ACTIONS','STATUS','EXIT']:
  if docs[kind].get('asof_session')!=decision or docs[kind].get('export_complete') is not True:raise ValueError('STALE_OR_PARTIAL_'+kind)
 master=active_members(docs['MASTER']['records'],decision)
 status={}
 for r in docs['STATUS']['records']:
  if r['effective_date']<=decision:
   old=status.get(r['security_id'])
   if old and old['effective_date']==r['effective_date'] and old!=r:raise ValueError('AMBIGUOUS_EFFECTIVE_STATUS')
   if old is None or old['effective_date']<r['effective_date']:status[r['security_id']]=r
 for sid,r in status.items():
  if r['event_type'] in ['SUSPENSION','DELISTING','NON_EQ']:master.pop(sid,None)
 sourcebars=docs['BARS']['records'];seen=set();bar={}
 for r in sourcebars:
  key=(r['security_id'],r['session'])
  if key in seen:raise ValueError('DUPLICATE_SECURITY_SESSION')
  seen.add(key)
  if r['session']<=info:bar[key]=r
 candidates=[];reject=[]
 for sid,m in master.items():
  reasons=[];hist=[bar.get((sid,d)) for d in lookback]
  if m.get('listing_history_supported') is not True or m.get('listing_sessions',0)<252:reasons.append('LISTING_AGE_SCOPE')
  if m.get('listing_date','9999-01-01')>decision:reasons.append('FUTURE_LISTED')
  if any(r is None for r in hist):reasons.append('MISSING_CANONICAL_SESSION')
  else:
   if any(r['isin']!=m['isin'] or not r.get('unit_scope_supported') or not r.get('TR_supported') or r['volume_unit']!='SHARES' or r['turnover_unit']!='INR' for r in hist):reasons.append('IDENTITY_UNIT_ACTION_SCOPE')
   if any(not all(math.isfinite(float(r[k])) for k in ['volume','turnover','TR_level']) or r['volume']<=0 or r['volume']%1 or r['turnover']<0 or r['TR_level']<=0 for r in hist):reasons.append('INVALID_CONTENT')
  for r in docs['ACTIONS']['records']:
   if r['security_id']==sid and lookback[0]<=r['effective_date']<=info and r['event_type'] in ['SPLIT','BONUS','RIGHTS','MERGER','UNIT_CHANGE']:reasons.append('UNRESOLVED_WINDOW_UNIT_TRANSITION')
  if reasons:reject.append(dict(security_id=sid,reasons=sorted(set(reasons))));continue
  median=float(np.median([r['turnover'] for r in hist]))
  if median<20000000:reject.append(dict(security_id=sid,reasons=['LIQUIDITY_BELOW_FIXED_THRESHOLD']));continue
  levels=np.array([r['TR_level'] for r in hist[-26:]],dtype=float);logs=np.diff(np.log(levels))
  candidates.append(dict(security_id=sid,symbol=m['symbol'],isin=m['isin'],median_turnover_INR=median,M=float(logs[:20].sum()),Q=float(-logs[-5:].sum())))
 candidates.sort(key=lambda r:(-r['median_turnover_INR'],r['security_id']))
 firstmonth=next(day for day in sessions if day[:7]==decision[:7])
 if decision==firstmonth:
  if len(candidates)<100:raise ValueError('FEWER_THAN100_ELIGIBLE_NAMES')
  universe=dict(month=decision[:7],selection_session=decision,members=[r['security_id'] for r in candidates[:100]],selection_snapshot=s['snapshot_hash'])
  universe['universe_hash']=sha(universe)
 else:
  if monthly is None:raise ValueError('IMMUTABLE_MONTHLY_UNIVERSE_REQUIRED')
  if monthly['universe_hash']!=sha({k:v for k,v in monthly.items() if k!='universe_hash'}) or monthly['month']!=decision[:7] or monthly['selection_session']>decision:raise ValueError('INVALID_MONTHLY_UNIVERSE')
  if len(monthly['members'])!=100 or len(set(monthly['members']))!=100:raise ValueError('MONTHLY100_REQUIRED')
  universe=monthly
 selected={r['security_id']:r for r in candidates};cohort=[selected[sid] for sid in universe['members'] if sid in selected]
 if len(cohort)<80:raise ValueError('FEWER_THAN80_PAST_ADMITTED_NAMES')
 x=(rankdata([r['M'] for r in cohort],method='average')-.5)/len(cohort)-.5
 q=(rankdata([r['Q'] for r in cohort],method='average')-.5)/len(cohort)-.5
 for r,a,b in zip(cohort,x,q):r.update(baseline=float(a),challenger=float(.5*a+.5*b))
 core=dict(schema='RAMA_SYNTHETIC_FORECAST_V1',data_class='SYNTHETIC_QA',protocol_hash=sha(config),model_binding=model_binding(),
  decision_session=decision,forecast_cutoff=cutoff,information_session=info,evidence_snapshot_hash=s['snapshot_hash'],source_event_hashes=s['source_event_hashes'],
  monthly_universe=universe,cohort=cohort,rejections=reject,outcome_sessions=sessions[i:i+5],grace_session=sessions[i+9],
  calendar_marks=cal[i:i+10],genuine=False)
 return core|dict(prediction_id=sha(core))

def validate_forecast(f):
 if f.get('data_class')!='SYNTHETIC_QA' or f.get('genuine') is not False:raise PermissionError('GENUINE_RESEARCH_FORECAST_DISABLED')
 if f.get('prediction_id')!=sha({k:v for k,v in f.items() if k!='prediction_id'}):raise ValueError('FORECAST_HASH_MISMATCH')
 if f['protocol_hash']!=sha(read(B/'protocol_config.json')) or f['model_binding']!=model_binding():raise ValueError('MODEL_OR_PROTOCOL_VERSION_CHANGED')
 if len(f['outcome_sessions'])!=5 or f['information_session']>=f['decision_session'] or len(f['cohort'])<80:raise ValueError('FORECAST_CONTRACT')
 if len({r['security_id'] for r in f['cohort']})!=len(f['cohort']):raise ValueError('DUPLICATE_FORECAST_SECURITY')
 return True

def record_fixture(archive,receipt,kind):
 if archive.capture_class!='SYNTHETIC_QA' or receipt.get('data_class')!='SYNTHETIC_QA':raise PermissionError('SYNTHETIC_RECEIPTS_ONLY')
 if kind=='FORECAST':validate_forecast(receipt);ident=receipt['prediction_id']
 elif kind=='OUTCOME':
  if receipt['outcome_id']!=sha({k:v for k,v in receipt.items() if k!='outcome_id'}):raise ValueError('OUTCOME_HASH_MISMATCH')
  ident=receipt['outcome_id']
 else:raise ValueError('SYNTHETIC_RECORD_KIND')
 row=dict(event_id=ident,security_id='QA_COHORT',effective_date=receipt['decision_session'],event_type='SYNTHETIC_'+kind,receipt=receipt)
 body=canonical(dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='STATUS',records=[row])).encode()
 meta=dict(kind='STATUS',logical_key='QA_'+kind+'/'+ident,format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/synthetic-receipt',embedded_date=receipt['decision_session'],version_label='QA_V1',http_status=200)
 return archive.ingest('QA_'+kind+':'+ident,body,meta)

def primary_outcome(archive,prediction_id):
 """First terminal assessment stays primary; later versions are sensitivities."""
 if archive.capture_class!='SYNTHETIC_QA':raise PermissionError('SYNTHETIC_RECEIPTS_ONLY')
 events=archive.events()
 with archive.connect() as c:
  for event in events:
   raw=c.execute('SELECT raw FROM objects WHERE sha256=?',(event['payload']['intent']['body_sha256'],)).fetchone()[0]
   d=json.loads(raw)
   for row in d.get('records',[]):
    r=row.get('receipt',{})
    if row.get('event_type')=='SYNTHETIC_OUTCOME' and r.get('prediction_id')==prediction_id and r.get('status')=='MATURED' and not r.get('pending'):
     if r['outcome_id']!=sha({k:v for k,v in r.items() if k!='outcome_id'}):raise ValueError('OUTCOME_HASH_MISMATCH')
     return r
 return None

def mature(f,s,asof):
 validate_forecast(f);check_snapshot(s)
 if instant(s['cutoff'])>instant(asof):raise ValueError('OUTCOME_SOURCE_NOT_AVAILABLE_ASOF')
 marks=f['calendar_marks'];end=f['outcome_sessions'][-1]
 core=dict(schema='RAMA_SYNTHETIC_OUTCOME_V1',data_class='SYNTHETIC_QA',genuine=False,prediction_id=f['prediction_id'],decision_session=f['decision_session'],
  asof=asof,evidence_snapshot_hash=s['snapshot_hash'],returns={},pending={},censored={},status='PENDING')
 # Do not examine a single price, terminal entitlement or action before endpoint.
 if instant(asof)<=instant(marks[4]['close']):return core|dict(outcome_id=sha(core))
 bars={}
 for r in s['documents']['BARS']['records']:
  key=(r['security_id'],r['session'])
  if key in bars:raise ValueError('DUPLICATE_OUTCOME_BAR')
  bars[key]=r
 actual=[r for r in s['documents']['CALENDAR']['records'] if f['decision_session']<=r['session']<=f['grace_session']]
 if actual!=marks:raise ValueError('OUTCOME_CALENDAR_REVISION_QUARANTINED')
 for member in f['cohort']:
  sid=member['security_id'];entry=bars.get((sid,f['decision_session']));endpoint=bars.get((sid,end));unknown=None;wealth=None
  if entry is None or not entry.get('unit_scope_supported'):unknown='ENTRY_SOURCE_UNKNOWN'
  exits=[r for r in s['documents']['EXIT']['records'] if r['security_id']==sid and f['decision_session']<=r['effective_date']<=end and r['event_type']!='NONE']
  if len(exits)>1:unknown='AMBIGUOUS_TERMINAL_EVENTS'
  if exits:
   e=exits[0]
   if e.get('payoff_known') is True and e.get('entitlement_supported') is True and e.get('cash_per_original_share') is not None:wealth=float(e['cash_per_original_share'])
   else:unknown='TERMINAL_PAYOFF_UNKNOWN'
  if not exits and unknown is None:
   shares=1.;cash=0.
   acts=[r for r in s['documents']['ACTIONS']['records'] if r['security_id']==sid and f['decision_session']<=r['effective_date']<=end and r['event_type']!='NONE']
   for e in sorted(acts,key=lambda r:(r['effective_date'],r['event_id'])):
    if e.get('entitlement_supported') is not True:unknown='ACTION_ENTITLEMENT_UNKNOWN';break
    if e['effective_date']==f['decision_session']:continue # entry is ex-entitlement
    if e['event_type'] in ['SPLIT','BONUS']:shares*=float(e['share_factor'])
    elif e['event_type']=='DIVIDEND':cash+=shares*float(e['cash_per_share'])
    else:unknown='COMPLEX_ACTION_PAYOFF_UNKNOWN';break
   if endpoint is None or not endpoint.get('unit_scope_supported'):unknown='ENDPOINT_SOURCE_UNKNOWN'
   elif unknown is None:wealth=shares*float(endpoint['close'])+cash
  if unknown is None:
   if wealth is None or not math.isfinite(wealth) or wealth<0 or not math.isfinite(float(entry['open'])) or entry['open']<=0:unknown='INVALID_TERMINAL_WEALTH'
  if unknown:
   if instant(asof)>instant(marks[9]['close']):core['censored'][sid]=unknown
   else:core['pending'][sid]=unknown
  else:core['returns'][sid]=wealth/float(entry['open'])-1
 core['status']='MATURED' if not core['pending'] else 'PENDING'
 return core|dict(outcome_id=sha(core))

def paired_ic(f,o):
 validate_forecast(f)
 if o.get('data_class')!='SYNTHETIC_QA' or o['prediction_id']!=f['prediction_id'] or o['outcome_id']!=sha({k:v for k,v in o.items() if k!='outcome_id'}):raise ValueError('OUTCOME_BINDING')
 if o['status']!='MATURED' or o['pending']:return dict(n=0,baseline=None,challenger=None,delta=None,reason='NOT_MATURED')
 rows=[r for r in f['cohort'] if r['security_id'] in o['returns']]
 if len(rows)<80:return dict(n=len(rows),baseline=None,challenger=None,delta=None,reason='MIN80_MATCHED')
 y=[o['returns'][r['security_id']] for r in rows]
 a=float(spearmanr([r['baseline'] for r in rows],y).statistic);b=float(spearmanr([r['challenger'] for r in rows],y).statistic)
 if not all(math.isfinite(v) for v in [a,b]):return dict(n=len(rows),baseline=None,challenger=None,delta=None,reason='DEGENERATE_CROSS_SECTION')
 return dict(n=len(rows),baseline=a,challenger=b,delta=b-a,reason=None,data_class='SYNTHETIC_QA')

def uncertainty(values,*,replicates=2000,block=20,seed=49):
 x=np.array([float('nan') if v is None else v for v in values],dtype=float)
 if len(x)<2 or np.isfinite(x).sum()<2:raise ValueError('INSUFFICIENT_DATE_SERIES')
 rng=np.random.default_rng(seed);means=[];center=np.nanmean(x)
 for _ in range(replicates):
  starts=rng.integers(0,len(x),size=math.ceil(len(x)/block));sample=np.concatenate([x[(start+np.arange(block))%len(x)] for start in starts])[:len(x)]
  if np.isfinite(sample).any():means.append(float(np.nanmean(sample)))
 lo,hi=np.quantile(means,[.025,.975]);p=(1+sum(abs(v-center)>=abs(center) for v in means))/(len(means)+1)
 return dict(mean=float(center),CI95=[float(lo),float(hi)],two_sided_centered_block_p=p,block=block,scheduled=len(x),usable=int(np.isfinite(x).sum()),
  stride5_n=int(np.isfinite(x[::5]).sum()),effective_sample_size_not_stock_days=True)

def final_decision(values,*,matched_outcome_fraction):
 cfg=read(B/'protocol_config.json');g=cfg['milestones']['final'];x=np.array([np.nan if v is None else v for v in values]);n=np.isfinite(x).sum()
 if len(x)!=504 or n<450 or np.isfinite(x[:252]).sum()<200 or np.isfinite(x[252:]).sum()<200 or np.isfinite(x[::5]).sum()<90 or n/504<.9 or matched_outcome_fraction<.95:return dict(decision='BLOCKED',reason='PREDECLARED_SAMPLE_OR_COVERAGE_GATE')
 u=uncertainty(values);m=u['mean'];lo,hi=u['CI95']
 positive=m>=.005 and lo>0 and u['two_sided_centered_block_p']<.05 and np.nanmean(x[:252])>0 and np.nanmean(x[252:])>0
 return dict(decision='POSITIVE_PREDICTIVE_ONLY' if positive else 'NULL_OR_NEGATIVE' if m<=0 or hi<=0 else 'INCONCLUSIVE',uncertainty=u,
  practical_minimum_ruled_out=hi<.005,not_net_alpha=True,synthetic_only_framework=True)

def sleeve_cost_sensitivity(f,previous=None):
 """Illustrative weight-turnover only; no price PnL/fill or broker simulation."""
 validate_forecast(f);previous=previous or {}
 ranked=sorted(f['cohort'],key=lambda r:(-r['challenger'],r['security_id']))[:20]
 target={r['security_id']:.2/20 for r in ranked} # one of five interleaved sleeves
 if any(not math.isfinite(float(v)) or v<0 for v in previous.values()):raise ValueError('INVALID_PREVIOUS_WEIGHTS')
 turnover=sum(abs(target.get(k,0)-previous.get(k,0)) for k in set(target)|set(previous))
 return dict(sleeve_weight=.2,sleeve_one_way_turnover=turnover,one_way_cost_fraction_total_capital={str(bps):turnover*bps/10000 for bps in [10,25,50]},
  target_weights=target,source='Fixed rank weight arithmetic; no executable fills,dated fees,impact or net alpha claim',paper_execution=False)
