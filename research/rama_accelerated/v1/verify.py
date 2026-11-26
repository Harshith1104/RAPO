"""Read-only closed-package verification; no recorder constructor or network."""
from common import *
from archive import InactiveCollector
from evaluation import validate_forecast
def main():
 seals=[check_seal(p/'completion_receipt.json') for p in [A,B]]
 rank=sealed_private('rank_entrypoint').review(A/'proposed_inactive_registration_payload.json')
 f=read(B/'final_synthetic_forecast.json');validate_forecast(f)
 events=InactiveCollector.verify_existing(B/'scratch/final_demo_receipts',capture_class='SYNTHETIC_QA');assert len(events)==2
 for r in read(B/'design_source_receipts.json'):
  if r.get('file'):assert digest(ROOT/r['file'])==r['sha256']
 for r in read(B/'reused_implementation_manifest.json')['files']:assert digest(ROOT/r['source'])==r['sha256']
 binding=read(B/'proposal_and_implementation_seal.json')
 for name,h in binding['sha256'].items():assert digest(ROOT/name)==h
 from research.safety_stabilization.storage import Ledger
 qa=Ledger.readonly(B/'scratch/rank_workflow/NEVER_CREATED.sqlite3');assert qa.test and len(qa.events())==2
 off=read(ROOT/'outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json');assert off['mode']=='OFF' and off['paused']
 assert all(v is False for v in read(B/'protocol_config.json')['authority'].values())
 print(canonical(dict(seals=seals,rank=rank['package_identity'],rank_review='READY_FOR_INACTIVE_REVIEW',X='ACCELERATED_PROTOCOL_READY_FOR_HUMAN_REVIEW',state='PROPOSED_INACTIVE_AWAITING_REVIEW',synthetic_receipts=len(events),genuine_predictions=0,genuine_outcomes=0,collector='OFF',network_requests=0,writes=0)))
if __name__=='__main__':main()
