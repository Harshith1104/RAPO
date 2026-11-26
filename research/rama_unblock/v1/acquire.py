"""Fixed small official-source requests for the single-date bridge; no retries."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import hashlib
from common import *


TASKS=[
    dict(id='MII_PUBLIC_DISSEMINATION_2024',url='https://nsearchives.nseindia.com/content/circulars/MSD60315.pdf',name='MSD60315.pdf',kind='OFFICIAL_SOURCE_CHANNEL_SCOPE',embedded_document_date='2024-01-19',effective_date='2024-02-05'),
    dict(id='LEGACY_SECURITY_FORMAT',url='https://nsearchives.nseindia.com/content/circulars/cmtr11581.htm',name='cmtr11581.htm',kind='OFFICIAL_LEGACY_MASTER_FORMAT',embedded_document_date='2008-11-04',effective_date=None),
    dict(id='MICEL_MSE_SERIES_NOTICE',url='https://www.msei.in/SX-Content/Circulars/2021/December/Circular-11300.pdf',name='MSE_11300_MICEL.pdf',kind='OTHER_EXCHANGE_PRIMARY_NOT_NSE_STATUS_AUTHORITY',embedded_document_date='2021-12-29',effective_date='2022-01-03'),
    dict(id='CIRCULAR_INDEX_WINDOW',url='https://www.nseindia.com/api/circulars?fromDate=29-12-2021&toDate=03-01-2022',name='circulars_20211229_20220103.json',kind='CURRENT_HISTORICAL_CIRCULAR_INDEX_NOT_VERSION_PROOF',embedded_document_date=None,effective_date=None),
]
for date,stamp in [('2021-12-30','30'),('2021-12-31','31')]:
    TASKS.extend([
        dict(id='BHAV_'+date,url=f'https://nsearchives.nseindia.com/content/historical/EQUITIES/2021/DEC/cm{stamp}DEC2021bhav.csv.zip',name=f'cm{stamp}DEC2021bhav.csv.zip',kind='ADJACENT_DATE_IDENTITY_RECONCILIATION_NOT_EXTRA_TRAINING_DATA',embedded_document_date=date,effective_date=date),
        dict(id='PR_'+date,url=f'https://nsearchives.nseindia.com/archives/equities/bhavcopy/pr/PR{stamp}1221.zip',name=f'PR{stamp}1221.zip',kind='ADJACENT_DATE_ANNOUNCEMENTS_AND_INSTRUMENT_CLASSIFICATION',embedded_document_date=date,effective_date=date)])


def fetch(t):
    r=dict(t,attempted_at_utc=now(),historical_publication_at=None,historical_availability_by_cutoff='UNKNOWN')
    try:
        with urlopen(Request(t['url'],headers={'User-Agent':'RAMA-Research-Evidence/1.0','Accept':'*/*'}),timeout=25) as response:
            body=response.read(10_000_001)
            if len(body)>10_000_000:raise ValueError('PER_FILE_BYTE_CAP')
            r.update(http_status=response.status,final_url=response.url,retrieved_at_utc=now(),bytes=len(body),sha256=hashlib.sha256(body).hexdigest())
            if response.status==200:
                p=B/'raw'/t['name']
                with safe_path(p).open('xb') as f:f.write(body)
                r['file']=str(p.relative_to(ROOT))
    except HTTPError as ex:r.update(http_status=ex.code,error=str(ex))
    except Exception as ex:r.update(http_status=None,error=type(ex).__name__+':'+str(ex))
    return r


def main():
    save(B/'bounded_acquisition_plan.json',dict(frozen_at_utc=now(),tasks=TASKS,max_requests=len(TASKS),max_bytes_per_file=10000000,
        timeout_seconds=25,retries=0,paid_cost_limit=0,dates_expanded=False,wayback_rate_limited_replays_not_retried=True,
        scope='Resolve source-channel dates, adjacent identity states and relevant series notices; no bulk OHLCV or full experiment acquisition'))
    with ThreadPoolExecutor(max_workers=4) as pool:receipts=list(pool.map(fetch,TASKS))
    save(B/'new_fetch_receipts.json',receipts)
    print(json.dumps([dict(id=r['id'],status=r.get('http_status'),bytes=r.get('bytes')) for r in receipts],indent=2))


if __name__=='__main__':main()
