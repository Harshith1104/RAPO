"""One follow-up bounded batch selected from the saved official dated index."""
from concurrent.futures import ThreadPoolExecutor
from common import *
from acquire import fetch


NUMBERS=['50843','50842','50827','50803','50882','50866','50811','50806','50825','50808','50815']


def main():
    index=read(B/'raw/circulars_20211229_20220103.json');tasks=[]
    for number in NUMBERS:
        row=next(r for r in index['data'] if r['circNumber']==number)
        tasks.append(dict(id=row['circDisplayNo'],url=row['circFilelink'],name=row['circFilename'],
            kind='OFFICIAL_DATED_CIRCULAR_CURRENT_DOWNLOAD',embedded_document_date=row['cirDate'],effective_date=None,subject=row['sub']))
    save(B/'bounded_circular_followup_plan.json',dict(frozen_at_utc=now(),selection='Series/status/exit/listing notices from saved29Dec-3Jan index only; no performance input',
        max_requests=11,retries=0,paid_cost_limit=0,max_bytes_per_file=10000000,tasks=tasks,index_sha256=digest(B/'raw/circulars_20211229_20220103.json')))
    with ThreadPoolExecutor(max_workers=4) as pool:receipts=list(pool.map(fetch,tasks))
    save(B/'new_circular_fetch_receipts.json',receipts)
    print(json.dumps([dict(id=r['id'],status=r.get('http_status'),bytes=r.get('bytes')) for r in receipts],indent=2))


if __name__=='__main__':main()
