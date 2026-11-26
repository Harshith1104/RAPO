"""Non-executing previews only; no capture/register/approve/activate commands."""
import argparse
from common import *
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['rank-preview','X-plan']);a=p.parse_args()
 if a.command=='rank-preview':
  result=sealed_private('rank_entrypoint').review(A/'proposed_inactive_registration_payload.json')
  result.update(verdict='READY_FOR_INACTIVE_REVIEW',external_record=read(A/'external_record_preview_NOT_SUBMITTED.json'),submission_executed=False)
 else:result=dict(state=read(B/'protocol_config.json')['state'],primary_horizon=5,universe=100,collector='INACTIVE_SYNTHETIC_ONLY',model='FIXED_RANK_NO_FIT',authority=read(B/'protocol_config.json')['authority'])
 print(canonical(result))
if __name__=='__main__':main()
