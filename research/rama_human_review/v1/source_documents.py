"""Bounded review documentation retrieval. No market-data endpoint or collector."""
import concurrent.futures
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'outputs/rama_x_scientific_permission_review/v1'
DOCUMENTS = {
 'terms.html':'https://www.nseindia.com/static/nse-terms-of-use',
 'disclaimer.html':'https://www.nseindia.com/static/nse-disclaimer',
 'research_initiatives.html':'https://www.nseindia.com/static/research/research-initiatives',
 'research_request_form.pdf':'https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20Seeking%20Request%20Form-20250319.pdf',
 'data_policy.html':'https://www.nseindia.com/static/market-data/nse-data-policy',
 'data_policy.pdf':'https://nsearchives.nseindia.com/web/sites/default/files/inline-files/NSE_Data_Sharing%26Usage_Policy.pdf',
 'sebi_research_2024.pdf':'https://www.sebi.gov.in/sebi_data/attachdocs/dec-2024/1734693561713.pdf',
 'research_catalogue.pdf':'https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20list%20under%20NSE%20Data%20Sharing%20Policy%20for%20Research%20and%20Analysis_20250728.pdf',
 'reports_catalogue.html':'https://www.nseindia.com/all-reports',
 'master_specification.pdf':'https://nsearchives.nseindia.com/content/circulars/MSD60315.pdf',
 'securities_catalogue.html':'https://www.nseindia.com/static/market-data/securities-available-for-trading',
 'actions_catalogue.html':'https://www.nseindia.com/companies-listing/corporate-filings-actions',
 'announcements_catalogue.html':'https://www.nseindia.com/companies-listing/corporate-filings-announcements',
 'circulars_catalogue.html':'https://www.nseindia.com/resources/exchange-communication-circulars',
 'calendar_catalogue.html':'https://www.nseindia.com/resources/exchange-communication-holidays',
 'paid_master_catalogue.html':'https://www.nseindia.com/static/market-data/paid-master-data',
 'paid_corporate_catalogue.html':'https://www.nseindia.com/static/market-data/corporate-data-subscription',
}

def fetch(item):
 name,url=item
 row=dict(document=name,url=url,requested_at_utc=datetime.now(timezone.utc).isoformat(),
          purpose='ONE_OFF_REVIEW_DOCUMENTATION_ONLY',attempts=1)
 try:
  with urlopen(url,timeout=20) as r:
   body=r.read(4000001)
   if len(body)>4000000:raise ValueError('DOCUMENT_LIMIT')
   row.update(status=r.status,final_url=r.url,content_type=r.headers.get('Content-Type'),
              response_date=r.headers.get('Date'),last_modified_claim=r.headers.get('Last-Modified'))
  path=OUT/'sources'/name
  with path.open('xb') as f:f.write(body)
  row.update(file=str(path.relative_to(ROOT)),sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),
             retrieved_at_utc=datetime.now(timezone.utc).isoformat(),retrieval='RETAINED_DOCUMENT_BYTES')
 except Exception as e:
  row.update(retrieval='UNAVAILABLE_NO_RETRY_NO_BYPASS',error=type(e).__name__+': '+str(e))
 return row

def main():
 (OUT/'sources').mkdir(exist_ok=True)
 assert not (OUT/'source_document_receipts.json').exists()
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,DOCUMENTS.items()))
 with (OUT/'source_document_receipts.json').open('x') as f:json.dump(dict(documents=rows,
  retrieval_date_is_not_publication_date=True,market_payload_requests=0,external_submissions=0),f,indent=2)
 print(json.dumps([dict(document=r['document'],retrieval=r['retrieval'],bytes=r.get('bytes')) for r in rows]))
if __name__=='__main__':main()
