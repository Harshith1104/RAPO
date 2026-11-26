"""Inactive plan/demo/verify commands only; no online collection command."""
import argparse
import json
from common import *
from collector import InactiveCollector


def demo(root):
    a=InactiveCollector(root,capture_class='SYNTHETIC_QA')
    meta=dict(kind='BARS',logical_key='QA_SECURITY_1/SESSION_1',format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/source1',embedded_date='2022-01-03',version_label='qa_v1',http_status=200)
    row=dict(security_id='QA_SECURITY_1',session='2022-01-03',isin='INE040A01034',open=100,high=102,low=99,close=101,volume=1000,turnover=101000,volume_unit='SHARES',turnover_unit='INR')
    body=canonical(dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='BARS',records=[row])).encode()
    prepared=a.prepare('qa_request_1',body,meta)
    restarted=InactiveCollector(root,capture_class='SYNTHETIC_QA');recovered=restarted.recover()
    first=restarted.finalize('qa_request_1');again=restarted.ingest('qa_request_1',body,meta)
    historical=InactiveCollector(str(Path(root).with_name(Path(root).name+'_historical')),capture_class='RETROSPECTIVE_EXPOSED')
    p=ROOT/'research_data/rama_x_ax2_official_recovery/v1/raw/cm04NOV2021bhav.csv.zip'
    event=historical.ingest('existing_exposed_special_20211104',p.read_bytes(),dict(kind='BARS',logical_key='CM_BHAV/2021-11-04',format='NSE_BHAV_ZIP',
        source_url='https://nsearchives.nseindia.com/content/historical/EQUITIES/2021/NOV/cm04NOV2021bhav.csv.zip',embedded_date='2021-11-04',version_label='PERMITTED_EXISTING_SAMPLE',http_status=200))
    return dict(collector='INACTIVE',prepared_request=prepared['request_key'],recovered_intents=len(recovered),manifest_events=len(restarted.events()),
        same_retry_hash=first['event_hash']==again['event_hash'],fixture_format=first['payload']['validation']['format_status'],
        historical_sample_sha256=digest(p),historical_sample_format=event['payload']['validation']['format_status'],
        historical_sample_first_local_ingest=event['payload']['intent']['first_seen_at_utc'],
        historical_sample_prior_receipt='outputs/rama_x_exploratory_b2_v1/v1/archive_refetch_receipt.json',
        historical_sample_backdated=False,qualified_forward_rows=0,network_calls=0,predictions=0,outcomes=0)


def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='command',required=True)
    sub.add_parser('plan');d=sub.add_parser('demo');d.add_argument('--root',required=True)
    v=sub.add_parser('verify');v.add_argument('--root',required=True);v.add_argument('--class',dest='capture_class',choices=['SYNTHETIC_QA','RETROSPECTIVE_EXPOSED'],required=True)
    args=ap.parse_args()
    if args.command=='plan':result=read(B/'collector_OFF.json')
    elif args.command=='demo':result=demo(args.root)
    else:
        events=InactiveCollector.verify_existing(args.root,capture_class=args.capture_class)
        result=dict(events=len(events),qualified=False,forward_enabled=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
