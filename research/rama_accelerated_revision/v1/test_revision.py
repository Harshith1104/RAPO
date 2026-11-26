"""Fictional QA only. No genuine samples, network transport, fitting or trades."""
import copy
import json
from pathlib import Path
import numpy as np
import pytest
from common import *
from runtime import *

def metadata(kind,day,key,**extra):
 return dict(kind=kind,logical_key=key,format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/'+kind.lower(),embedded_date=day,version_label='QA_R1',http_status=200,**extra)

def build(root,edit=None):
 day,docs=old_fixtures.documents();sessions=[r['session'] for r in docs['CALENDAR']['records']];i=sessions.index(day)
 for r in docs['BARS']['records']:r['unit_id']=r['security_id']+':U0'
 allbars=copy.deepcopy(docs['BARS']['records'])
 docs['BARS']['records']=[r for r in docs['BARS']['records'] if sessions[i-61]<=r['session']<=sessions[i-2]]
 if edit:edit(day,docs,sessions,i)
 a=RevisionArchive(root,permission=QA_PERMISSION);events=[]
 for kind,doc in docs.items():
  shards=[doc]
  if kind=='BARS':
   ids=sorted({r['security_id'] for r in doc['records']})
   shards=[dict(doc,records=[r for r in doc['records'] if r['security_id'] in ids[j:j+25]]) for j in range(0,len(ids),25)]
  for j,part in enumerate(shards):
   key=kind+str(j);events.append(a.ingest(key,canonical(part).encode(),metadata(kind,day,key)))
 s=a.snapshot(day+'T09:00:00+05:30',old_archive.review_for(events))
 return dict(archive=a,day=day,docs=docs,allbars=allbars,sessions=sessions,index=i,events=events,snapshot=s)

@pytest.fixture(scope='module')
def lab(tmp_path_factory):
 fx=build(tmp_path_factory.mktemp('initial'))
 fx['forecast']=make_forecast(fx['archive'],fx['snapshot'],fx['day'],permission=QA_PERMISSION)
 return fx

def test_effective_future_listing_excluded(lab):
 docs=copy.deepcopy(lab['snapshot']);m=docs['documents']['MASTER']['records'][0];m['valid_from']='2041-01-01'
 docs['snapshot_hash']=sha({k:v for k,v in docs.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 f=old_eval.make_forecast(docs,lab['day'])
 assert 'QA000' not in f['monthly_universe']['members']

def test_late_identity_correction_does_not_mutate_forecast(lab):
 a=lab['archive'];f=copy.deepcopy(lab['forecast']);old=lab['snapshot']['snapshot_hash']
 event=next(e for e in lab['events'] if e['payload']['intent']['metadata']['kind']=='MASTER')
 doc=copy.deepcopy(lab['docs']['MASTER']);doc['records'][0]['symbol']='QA_CHANGED'
 meta=dict(event['payload']['intent']['metadata'],amends=event['event_hash'],version_label='QA_CORRECTED')
 new=a.ingest('MASTER_CORRECTION',canonical(doc).encode(),meta)
 selected=[new if e==event else e for e in lab['events']]
 s2=a.snapshot(lab['day']+'T09:00:00+05:30',old_archive.review_for(selected))
 assert a.replay_snapshot(old)==lab['snapshot'] and lab['forecast']==f
 assert s2['snapshot_hash']!=old

def test_branching_amendment_denied(tmp_path):
 fx=build(tmp_path/'branch');a=fx['archive'];old=next(e for e in fx['events'] if e['payload']['intent']['metadata']['kind']=='MASTER')
 meta=dict(old['payload']['intent']['metadata'],amends=old['event_hash'])
 a.ingest('BRANCH1',canonical(fx['docs']['MASTER']).encode(),dict(meta,version_label='QA_BRANCH1'))
 a.ingest('BRANCH2',canonical(fx['docs']['MASTER']).encode(),dict(meta,version_label='QA_BRANCH2'))
 with pytest.raises(ValueError,match='AMBIGUOUS_AMENDMENT_BRANCH'):a.snapshot(fx['day']+'T09:00:00+05:30',old_archive.review_for(a.source.events()))

def test_midmonth_no_new_admissions_and_daily_liquidity(lab):
 s=copy.deepcopy(lab['snapshot']);sessions=lab['sessions'];i=lab['index'];day=sessions[i+1];s['cutoff']=day+'T09:00:00+05:30'
 for doc in s['documents'].values():doc['asof_session']=day
 s['documents']['BARS']['records']=[copy.deepcopy(r) for r in lab['allbars'] if sessions[i-60]<=r['session']<=sessions[i-1]]
 for r in s['documents']['BARS']['records']:
  if r['security_id']=='QA000':r['turnover']=1
 s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 f=old_eval.make_forecast(s,day,monthly=lab['forecast']['monthly_universe'])
 assert len(f['cohort'])==99 and f['monthly_universe']==lab['forecast']['monthly_universe']
 assert 'QA100' not in [r['security_id'] for r in f['cohort']]

def test_status_removal_no_replacement(lab):
 # Ordinary next session, current dated scope and frozen monthly cohort.
 nextday=lab['sessions'][lab['index']+1];s=copy.deepcopy(lab['snapshot']);s['cutoff']=nextday+'T09:00:00+05:30'
 for d in s['documents'].values():d['asof_session']=nextday
 s['documents']['BARS']['records']=[r for r in lab['allbars'] if lab['sessions'][lab['index']-60]<=r['session']<=lab['sessions'][lab['index']-1]]
 s['documents']['STATUS']['records'].append(dict(event_id='SUSPEND',security_id='QA000',effective_date=nextday,event_type='SUSPENSION'))
 s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 f=old_eval.make_forecast(s,nextday,monthly=lab['forecast']['monthly_universe'])
 assert len(f['cohort'])==99 and 'QA000' not in [r['security_id'] for r in f['cohort']]

def act(kind,order,**kw):
 return dict(event_id='ARBITRARY_'+str(order),event_type=kind,effective_date='2040-05-02',economic_order=order,entitlement_supported=True,basis_evidence='QA_DOC_HASH',**kw)
ENTRY=dict(open=100,unit_scope_supported=True,unit_id='U0')
END=dict(close=50,unit_scope_supported=True,unit_id='U1')

@pytest.mark.parametrize('basis,expected',[('U0',.02),('U1',.04)])
def test_dividend_explicit_share_basis(basis,expected):
 events=[act('SPLIT',1,from_unit='U0',to_unit='U1',share_factor=2),act('DIVIDEND',2,entitlement_unit=basis,cash_per_share=2)]
 value,reason=wealth(ENTRY,END,events,[],'2040-05-01')
 assert reason is None and abs(value-expected)<1e-12
 for e in events:e['event_id']='REVERSED_'+e['event_id']
 assert wealth(ENTRY,END,list(reversed(events)),[],'2040-05-01')[0]==value

def test_split_bonus_chain_order():
 events=[act('BONUS',2,from_unit='U1',to_unit='U2',share_factor=1.5),act('SPLIT',1,from_unit='U0',to_unit='U1',share_factor=2)]
 value,reason=wealth(ENTRY,dict(END,close=100/3,unit_id='U2'),events,[],'2040-05-01')
 assert reason is None and abs(value)<1e-12

@pytest.mark.parametrize('mutation,reason',[
 (lambda e:e[1].update(economic_order=1),'ECONOMIC_ACTION_ORDER_UNKNOWN'),
 (lambda e:e[1].pop('entitlement_unit'),'DIVIDEND_UNIT_BASIS_UNKNOWN'),
 (lambda e:e[0].update(from_unit='WRONG'),'ACTION_UNIT_TRANSITION_UNKNOWN'),
 (lambda e:e[0].update(entitlement_supported=False),'ACTION_ENTITLEMENT_UNKNOWN')])
def test_ambiguous_units_fail_closed(mutation,reason):
 events=[act('SPLIT',1,from_unit='U0',to_unit='U1',share_factor=2),act('DIVIDEND',2,entitlement_unit='U0',cash_per_share=2)];mutation(events)
 assert wealth(ENTRY,END,events,[],'2040-05-01')[1]==reason

def test_entry_ex_open_requires_explicit_evidence():
 e=act('SPLIT',1,from_unit='PRE',to_unit='U0',share_factor=2);e['effective_date']='2040-05-01'
 assert wealth(ENTRY,dict(END,unit_id='U0',close=100),[e],[],'2040-05-01')[1]=='ENTRY_ACTION_BASIS_UNKNOWN'
 e['entry_entitlement']='EXCLUDED_OFFICIAL_EX_OPEN'
 assert wealth(ENTRY,dict(END,unit_id='U0',close=100),[e],[],'2040-05-01')==(0.,None)

@pytest.mark.parametrize('payoff,expected',[(0,-1.),(125,.25)])
def test_supported_terminal_cash_including_zero(payoff,expected):
 event=dict(payoff_known=True,entitlement_supported=True,basis_evidence='QA_EXIT_DOC',original_unit='U0',cash_per_original_share=payoff,payoff_scope='TOTAL_WINDOW_WEALTH_PER_ENTRY_SHARE')
 assert wealth(ENTRY,None,[],[event],'2040-05-01')==(expected,None)

def test_unknown_exit_and_complex_action_never_zero_or_last():
 assert wealth(ENTRY,END,[],[dict(payoff_known=False)],'2040-05-01')[1]=='TERMINAL_PAYOFF_UNKNOWN'
 assert wealth(ENTRY,END,[act('RIGHTS',1)],[],'2040-05-01')[1]=='COMPLEX_ACTION_PAYOFF_UNKNOWN'
 assert wealth(ENTRY,None,[],[],'2040-05-01')[1]=='ENDPOINT_UNIT_OR_PRICE_UNKNOWN'
 bare=dict(payoff_known=True,entitlement_supported=True,basis_evidence='QA_OFFER_ONLY',original_unit='U0',cash_per_original_share=100)
 assert wealth(ENTRY,END,[],[bare],'2040-05-01')[1]=='TERMINAL_PAYOFF_UNKNOWN'

def test_snapshot_replay_restart_and_raw_binding(lab):
 a=RevisionArchive(lab['archive'].root,permission=QA_PERMISSION)
 assert a.replay_snapshot(lab['snapshot']['snapshot_hash'])==lab['snapshot']
 events=a.source.events();parents={e['payload']['intent']['metadata'].get('amends') for e in events}
 selected=[e for e in events if e['event_hash'] not in parents]
 fake=old_archive.snapshot(a.source,lab['snapshot']['cutoff'],old_archive.review_for(selected))
 fake['documents']['MASTER']['records'][0]['symbol']='FORGED'
 fake['snapshot_hash']=sha({k:v for k,v in fake.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 with pytest.raises(ValueError,match='SOURCE_PROJECTION'):a.retain_snapshot(fake)

def test_ingestion_idempotency_and_pending_restart(tmp_path):
 a=RevisionArchive(tmp_path/'restart',permission=QA_PERMISSION);body=canonical(dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='STATUS',records=[dict(event_id='QA',security_id='QA',event_type='NONE',effective_date='2040-01-01')])).encode();meta=metadata('STATUS','2040-01-01','S')
 a.source.prepare('PREPARED',body,meta)
 restarted=RevisionArchive(a.root,permission=QA_PERMISSION);recovered=restarted.source.recover()
 again=restarted.ingest('PREPARED',body,meta)
 assert len(recovered)==1 and again['event_hash']==recovered[0]['event_hash'] and len(restarted.source.events())==1
 with pytest.raises(ValueError,match='IDEMPOTENCY_CONFLICT'):restarted.ingest('PREPARED',body+b' ',meta)

def test_stale_scope_missing_access_real_mode_and_network(tmp_path,lab):
 with pytest.raises(PermissionError):RevisionArchive(tmp_path/'no_permission')
 with pytest.raises(PermissionError):RevisionArchive(tmp_path/'real',capture_class='GENUINE_FORWARD',permission=QA_PERMISSION)
 with pytest.raises(PermissionError):lab['archive'].acquire()
 with pytest.raises(PermissionError):lab['archive'].schedule()
 with pytest.raises(PermissionError):make_forecast(lab['archive'],lab['snapshot'],lab['day'])
 with pytest.raises(ValueError,match='SCOPE_REVIEW'):lab['archive'].snapshot(lab['snapshot']['cutoff'],dict(classification='NO_SCOPE'))

def outcome_snapshot(lab):
 s=copy.deepcopy(lab['snapshot']);s['documents']['BARS']['records']=copy.deepcopy(lab['allbars']);s['cutoff']=lab['forecast']['calendar_marks'][9]['close']
 s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 return s

def test_matured_only_and_matched_IC(lab):
 f=lab['forecast'];s=outcome_snapshot(lab)
 # Pure source projection and retention are separately exercised above.
 # A tiny proxy supplies this explicitly fictional endpoint snapshot only.
 class QAProjection:
  def replay_snapshot(self,h):assert h==s['snapshot_hash'];return s
 a=QAProjection();before=f['calendar_marks'][4]['close'];s['cutoff']=before
 s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 early=mature(a,f,s,before,permission=QA_PERMISSION)
 assert early['returns']=={} and paired_ic(f,early)['reason']=='NOT_MATURED'
 s['cutoff']=f['calendar_marks'][9]['close'];s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 o=mature(a,f,s,s['cutoff'],permission=QA_PERMISSION)
 result=paired_ic(f,o);assert result['n']==100 and result['matched_outcome_fraction']==1
 # No IC values are exported as market evidence.
 o['returns'].pop('QA000');o['outcome_id']=sha({k:v for k,v in o.items() if k!='outcome_id'})
 assert paired_ic(f,o)['n']==99

def test_pending_then_censored_and_first_terminal(lab):
 f=lab['forecast'];s=outcome_snapshot(lab)
 s['documents']['BARS']['records']=[r for r in s['documents']['BARS']['records'] if not(r['security_id']=='QA000' and r['session']==f['outcome_sessions'][-1])]
 class QAProjection:
  def replay_snapshot(self,h):return s
 a=QAProjection();at=f['calendar_marks'][9]['close'];s['cutoff']=at;s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 pending=mature(a,f,s,at,permission=QA_PERMISSION);assert 'QA000' in pending['pending']
 after=at.replace('15:30','15:31');s['cutoff']=after;s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 censored=mature(a,f,s,after,permission=QA_PERMISSION);assert 'QA000' in censored['censored'] and 'QA000' not in censored['returns']
 archive=lab['archive'];archive.persist_outcome(pending);archive.persist_outcome(censored)
 amended=copy.deepcopy(censored);amended['returns']['QA000']=0.;amended['censored'].pop('QA000');amended['outcome_id']=sha({k:v for k,v in amended.items() if k!='outcome_id'});archive.persist_outcome(amended)
 assert archive.primary_outcome(f['prediction_id'])==censored

def test_precision_and_direction_rules_are_not_point_estimate_rules():
 x=np.random.default_rng(92).normal(-.0001,.06,504).tolist()
 r=estimate(x,coverage=1,permission=QA_PERMISSION)
 assert r['decision']=='INCONCLUSIVE_INTERVAL_SPANS_ZERO' and r['precision_target_met']
 assert r['effective_dates']['effective_date_proxy']<=504/5 and r['genuine'] is False
 for shift,direction in [(.10,'POSITIVE_PREDICTIVE_ESTIMATE_ONLY'),(-.10,'NEGATIVE_PREDICTIVE_ESTIMATE_ONLY')]:
  assert estimate([v+shift for v in x],coverage=1,permission=QA_PERMISSION)['decision']==direction

@pytest.mark.parametrize('missing',[51,101])
def test_missing_date_denominators_block(missing):
 values=np.random.default_rng(1).normal(0,.1,504).tolist();values[:missing]=[None]*missing
 assert estimate(values,coverage=1,permission=QA_PERMISSION)['decision']=='BLOCKED'

def test_effective_date_proxy_and_degenerate_gate():
 values=(np.sin(np.arange(504)/30)*.1).tolist()
 assert estimate(values,coverage=1,permission=QA_PERMISSION)['reason']=='EFFECTIVE_DATE_PROXY_BELOW40'
 assert estimate([.001]*504,coverage=1,permission=QA_PERMISSION)['reason']=='DEGENERATE_DATE_VARIANCE'

def test_history_and_exact_rank_bindings_unchanged():
 base=read(OUT/'preservation_baseline.json')
 from research.safety_control_capture import binding
 from research.prospective_b45.ledger import sha as ranksha
 p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,ranksha(p))
 for name in ['outputs/rama_x_exploratory_b2_v1/v1/results.json','outputs/rama_x_accelerated_prospective/v1/protocol_config.json','outputs/b4_9_1/v1/active_registry.json','outputs/b4_3/v2/models/ridge_2023.json']:
  assert digest(ROOT/name)==base['sha256'][name]
 assert not (ROOT/'outputs/rama_rank_external_inactive_registration/v1/registration_record.json').exists()

def test_postcutoff_correction_does_not_backdate_and_snapshot_retry(tmp_path,monkeypatch):
 day=old_fixtures.documents()[0]
 monkeypatch.setattr(old_archive.prior,'now',lambda:day+'T08:00:00+05:30')
 fx=build(tmp_path/'clock');a=fx['archive'];old=next(e for e in fx['events'] if e['payload']['intent']['metadata']['kind']=='MASTER')
 monkeypatch.setattr(old_archive.prior,'now',lambda:day+'T09:01:00+05:30')
 doc=copy.deepcopy(fx['docs']['MASTER']);doc['records'][0]['symbol']='LATE_CORRECTION'
 a.ingest('LATE',canonical(doc).encode(),dict(old['payload']['intent']['metadata'],amends=old['event_hash'],version_label='QA_LATE'))
 original=a.snapshot(day+'T09:00:00+05:30',fx['snapshot']['scope_review'])
 assert original==fx['snapshot'] and a.replay_snapshot(original['snapshot_hash'])==original

def test_end_to_end_retained_sources_forecast_outcome_restart(tmp_path):
 fx=build(tmp_path/'integrated');a=fx['archive'];s=fx['snapshot']
 f=make_forecast(a,s,fx['day'],permission=QA_PERMISSION);a.persist_forecast(f)
 selected=[]
 for event in fx['events']:
  meta=event['payload']['intent']['metadata']
  if meta['kind']!='BARS':selected.append(event);continue
  with a.source.connect() as c:old=json.loads(c.execute('SELECT raw FROM objects WHERE sha256=?',(event['payload']['intent']['body_sha256'],)).fetchone()[0])
  ids={r['security_id'] for r in old['records']}
  doc=dict(old,records=[r for r in fx['allbars'] if r['security_id'] in ids and r['session']<=f['grace_session']])
  selected.append(a.ingest('OUTCOME_'+meta['logical_key'],canonical(doc).encode(),dict(meta,amends=event['event_hash'],version_label='QA_ENDPOINT')))
 cut=f['calendar_marks'][9]['close'];out=a.snapshot(cut,old_archive.review_for(selected))
 o=mature(a,f,out,cut,permission=QA_PERMISSION);a.persist_outcome(o)
 assert o['status']=='MATURED' and len(o['returns'])==100 and paired_ic(f,o)['n']==100
 restarted=RevisionArchive(a.root,permission=QA_PERMISSION)
 assert restarted.replay_snapshot(s['snapshot_hash'])==s and restarted.replay_snapshot(out['snapshot_hash'])==out
 assert restarted.primary_outcome(f['prediction_id'])==o
 assert all(e['payload']['qualified'] is False for e in restarted.source.events())
