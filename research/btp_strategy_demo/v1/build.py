"""Deterministic read-only research replay; new outputs only, no models fitted."""
import argparse,json,hashlib,sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from research.btp_strategy_demo.v1.core import *

def build_payload(store):
 demo=ResearchStrategies(store);snapshots={date:demo.snapshot(date) for date in demo.dates}
 v1=store.json('outputs/rama_x_exploratory_b2_v1/v1/results.json')
 ax2=store.json('outputs/rama_x_ax2_official_recovery/v2/scientific_decision.json')
 revision=store.json('outputs/rama_x_accelerated_revision/v1/final_decision.json')
 return clean(dict(schema='BTP_READ_ONLY_STRATEGY_DEMO_V1',dates=demo.dates,default_date=demo.dates[-1],snapshots=snapshots,
  source_label='Archived 2021–2023 research;retrospective vintage unqualified;no current market substitution',
  evidence=dict(rank=dict(coverage=demo.rank_public['coverage'],summary=demo.rank_public['ranking'],tests=demo.rank_public['tests'],
   risk=demo.rank_public['risk'],stored_allocation_summary=demo.rank_public['allocations'],
   metric_class='HISTORICAL_STATISTICALLY_EVALUATED_ON_EXPLORATORY_INPUTS',model_label='Stored Ridge rank predictor;not proven prospective alpha'),
   rama_x=dict(comparisons=demo.x_public['comparisons'],tests=demo.x_public['hypothesis_tests'],warnings=demo.x_public['warnings'],
    source_label=demo.x_public['label'],historical_HMM_verdict='No qualifying incremental improvement established',
    volume_v1=dict(decision=v1['decision'],primary=v1['primary']['uncertainty'],paired_delta_IC=v1['primary']['paired_delta_IC']),
    strict_AX2=dict(decision=ax2['decision'],blocker=ax2['smallest_exact_blocker']),
    proposed_five_session=dict(status=revision['X'],objective=revision['revised_objective'],precision_target=revision['precision_halfwidth_target'],source_access=revision['source_access'],market_results=missing('Proposed inactive study;synthetic fixtures are not forecasts')))),
  boundaries=dict(read_only=True,recorder='OFF',genuine_events=47,genuine_predictions=0,genuine_outcomes=0,
   candidate9='INACTIVE_UNAPPROVED',registration_executed=False,source_polling=False,scheduler=False,broker=False,model_fits=0,market_backtests=0),
  limitations=['S1-S3 allocations share a past-qualified retrospective risk pool;complete historical membership and release vintage remain unqualified.',
   'S4 is a separate40-name residual-label family/date;its forecast export uses evaluation-label selection and is display-only.',
   'No cross-family strategy-performance leaderboard is scientifically supported.',
   'New Ridge MVO targets are numerical previews,not an extension of earlier statistical performance tests.',
   'Forecast covariance/expected return are ex-ante quantities;cost rates are illustrative,not measured execution.',
   'Synthetic tests and historical statistical evaluation are distinguished from genuine prospective observations.']))

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify-reproducibility',action='store_true');parser.add_argument('--refresh-unsealed',action='store_true');args=parser.parse_args()
 if args.refresh_unsealed and (OUT/'completion_receipt.json').exists():raise PermissionError('SEALED_OUTPUT_CANNOT_REFRESH')
 baseline=json.loads((OUT/'preservation_baseline.json').read_bytes())
 expected={name:baseline['sha256'][name] for name in INPUTS};store=Artifacts(expected)
 payload=build_payload(store);body=(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
 target=OUT/'strategy_bundle.json'
 if args.verify_reproducibility:
  if target.read_bytes()!=body:raise ValueError('DETERMINISTIC_REPLAY_MISMATCH')
  print(json.dumps(dict(status='PASS',deterministic_payload_sha256=hashlib.sha256(body).hexdigest(),dates=len(payload['dates']))));return
 with target.open('wb' if args.refresh_unsealed else 'xb') as f:f.write(body)
 manifest=dict(schema='BTP_STRATEGY_DEMO_MANIFEST_V1',generated_at_utc=datetime.now(timezone.utc).isoformat(),file=target.name,
  sha256=hashlib.sha256(body).hexdigest(),inputs_sha256=expected,config=dict(equity=.9,stock_cap=.1,risk_aversion=10,l2=.02,previous_preview='ALL_CASH',fits=0),
  meaning='Content bindings and offline research replay;not authenticated historical publication times or new alpha',
  source_hashes_class='Existing local archived research,not current data',dates=len(payload['dates']))
 with (OUT/'strategy_manifest.json').open('w' if args.refresh_unsealed else 'x') as f:json.dump(manifest,f,indent=2);f.write('\n')
 with (OUT/'replay_receipt.json').open('w' if args.refresh_unsealed else 'x') as f:json.dump(dict(dates=len(payload['dates']),strategies=['S1','S2','S3','S4'],rank_replay='Exact serialized artifact agreement within1e-11 for every displayed date',
  new_model_fits=0,new_hmm_fits=0,new_market_performance_backtests=0,new_numerical_Ridge_allocation_previews=True,S4='Reused archived X4 targets with their own controls and date',sha256=manifest['sha256']),f,indent=2)
 print(json.dumps(dict(status='BUILT',dates=len(payload['dates']),default_date=payload['default_date'],bytes=len(body),sha256=manifest['sha256'])))
if __name__=='__main__':main()
