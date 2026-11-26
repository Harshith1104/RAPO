"""Three ordinary public GETs, one attempt each; no access-control workaround."""
import json
import httpx
from research.rama_live_signal_qualification.v1.acquire import save,private,now
def main():
    urls={
      'bhavcopy_20261030':'https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_20261030_F_0000.csv.zip',
      'security_20261030':'https://nsearchives.nseindia.com/content/cm/NSE_CM_security_30102026.csv.gz',
      'actions_20261024_20261030':'https://www.nseindia.com/api/corporates-corporateActions?index=equities&from_date=24-10-2026&to_date=30-10-2026'}
    save('official_probe_plan.json',dict(created_at=now(),method='Ordinary HTTPS GET, no cookies/authentication/header impersonation',
        attempts_per_URL=1,timeout_seconds=12,maximum_response_bytes=8000000,urls=urls,
        candidate_URLs_not_proof_until_received_and_validated=True))
    for name,url in urls.items():
        receipt=dict(url=url,started_at=now(),attempts=1,source_published_at=None)
        try:
            with httpx.Client(timeout=12,follow_redirects=False) as c:
                with c.stream('GET',url) as response:
                    receipt['http_status']=response.status_code
                    if response.status_code==200:
                        chunks=[];size=0
                        for part in response.iter_bytes():
                            size+=len(part)
                            if size>8000000:raise ValueError('SIZE')
                            chunks.append(part)
                        raw=b''.join(chunks);file,h=private(raw,'zip' if name.startswith('bhav') else 'gz' if name.startswith('security') else 'json')
                        receipt.update(file=file,sha256=h,bytes=size,status='RECEIVED_NOT_YET_CONTENT_QUALIFIED')
                    else:receipt['status']='UNAVAILABLE_HTTP_'+str(response.status_code)
        except (httpx.HTTPError,ValueError,OSError):receipt['status']='UNAVAILABLE_TRANSFER_OR_SIZE'
        receipt['retrieved_at']=now();save('requests/'+name+'.json',receipt)
        print(name,receipt['status'],flush=True)
if __name__=='__main__':main()
