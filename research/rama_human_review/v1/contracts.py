"""Two pure, fictional QA witnesses. No archive, recorder, network or performance test."""
import copy
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'research/rama_accelerated/v1'))
from fixtures import documents
from evaluation import make_forecast,mature
from common import sha

def snap(docs,cut):
 core=dict(data_class='SYNTHETIC_QA',cutoff=cut,source_event_hashes=[],documents=docs,
           scope_review={'classification':'FICTIONAL_IN_MEMORY_REVIEW_WITNESS_ONLY'})
 return core|dict(snapshot_hash=sha(core),genuine_forward_qualification=False)

def main():
 day,docs=documents();cal=docs['CALENDAR']['records'];sessions=[r['session'] for r in cal];i=sessions.index(day)
 initial=copy.deepcopy(docs)
 initial['BARS']['records']=[r for r in initial['BARS']['records'] if sessions[i-61]<=r['session']<=sessions[i-2]]
 f=make_forecast(snap(initial,day+'T09:00:00+05:30'),day)
 # The same next-day public state, with one previously chosen member's
 # entire known liquidity history below threshold, witnesses daily filtering.
 nextday=sessions[i+1];second=copy.deepcopy(docs)
 for d in second.values():d['asof_session']=nextday
 for r in second['BARS']['records']:
  if r['security_id']=='QA000':r['turnover']=1
 second['BARS']['records']=[r for r in second['BARS']['records'] if sessions[i-60]<=r['session']<=sessions[i-1]]
 f2=make_forecast(snap(second,nextday+'T09:00:00+05:30'),nextday,monthly=f['monthly_universe'])
 assert 'QA000' in f['monthly_universe']['members'] and 'QA000' not in [r['security_id'] for r in f2['cohort']]
 assert len(f['cohort'])==100 and len(f2['cohort'])==99
 # Same action terms, same effective session, only arbitrary IDs differ.
 # The schema lacks an explicit pre/post-split dividend entitlement basis.
 endpoint=f['outcome_sessions'][-1];effective=f['outcome_sessions'][1]
 cut=f['calendar_marks'][9]['close'];values=[]
 for dividend_id,split_id in [('A_DIV','Z_SPLIT'),('Z_DIV','A_SPLIT')]:
  outdocs=copy.deepcopy(docs)
  for r in outdocs['BARS']['records']:
   if r['security_id']=='QA000' and r['session']==endpoint:r['close']/=2
  outdocs['ACTIONS']['records']=[dict(event_id=dividend_id,security_id='QA000',effective_date=effective,
    event_type='DIVIDEND',cash_per_share=2,entitlement_supported=True),
   dict(event_id=split_id,security_id='QA000',effective_date=effective,event_type='SPLIT',share_factor=2,entitlement_supported=True)]
  result=mature(f,snap(outdocs,cut),cut)
  assert result['status']=='MATURED'
  values.append(result['returns']['QA000'])
 assert abs(values[0]-values[1])>0
 print(json.dumps(dict(classification='SYNTHETIC_QA_CONTRACT_WITNESSES_NO_MARKET_PERFORMANCE',
  daily_liquidity=dict(monthly_members=100,first_admitted=100,next_admitted=99,removed='QA000',
   reason=next(r['reasons'] for r in f2['rejections'] if r['security_id']=='QA000'),
   status_unchanged=True,monthly_universe_hash_unchanged=f['monthly_universe']['universe_hash']==f2['monthly_universe']['universe_hash'],
   interpretation='Code reapplies daily liquidity admission; protocol explicitly mentions daily status but does not specify this daily liquidity rule.'),
  action_order=dict(arbitrary_event_ID_order_changes_QA_return=True,absolute_return_difference=abs(values[0]-values[1]),
   interpretation='Explicit dividend share basis and same-date event precedence are needed; this is an underdefined entitlement schema, not a measured market return error.'),
  constructors=0,archive_ingests=0,market_performance_metrics=0,genuine_records=0)))
if __name__=='__main__':main()
