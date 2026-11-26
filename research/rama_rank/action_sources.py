"""Bounded official documentary checks only; no new prices or entitlement repair."""
from datetime import datetime,timezone
import httpx
from research.nse_data_recovery.controls import write_new,json_new,digest
from .data import OUT

def main():
    refs=[dict(symbol='HDFCBANK',event='2019 split',ex_date='2019-09-19',record_date='2019-09-20',ratio='two-for-one',
               url='https://www.msei.in/SX-Content/Circulars/2019/August/Circular-8016.pdf',file='hdfcbank_2019.pdf'),
          dict(symbol='RELIANCE',event='2023 demerger special pre-open',ex_date='2023-07-20',record_date=None,ratio=None,
               url='https://nsearchives.nseindia.com/web/sites/default/files/2023-07/ind_prs17072023.pdf',file='reliance_2023.pdf'),
          dict(symbol='HDFCBANK',event='2025 bonus; post-development explanation only',ex_date='2025-08-26',record_date='2025-08-27',ratio='one-for-one bonus',
               url='https://www.msei.in/SX-Content/Circulars/2025/August/Circular-17589.pdf',file='hdfcbank_2025.pdf')]
    with httpx.Client(timeout=10,follow_redirects=True) as client:
        for row in refs:
            row.update(retrieved_at=datetime.now(timezone.utc).isoformat(),used_for_features=False,certifies_return_chain=False)
            try:
                with client.stream('GET',row['url']) as response:
                    row['http_status']=response.status_code;response.raise_for_status();parts=[];n=0
                    for part in response.iter_bytes():
                        n+=len(part)
                        if n>4_000_000:raise ValueError('document review limit')
                        parts.append(part)
                payload=b''.join(parts)
                if not payload.startswith(b'%PDF'):raise ValueError('not a PDF')
                path=OUT/'action_sources'/row['file'];write_new(path,payload)
                row.update(status='OFFICIAL_DOCUMENT_CAPTURED',sha256=digest(path))
            except Exception as exc:row.update(status='LOCAL_CAPTURE_UNAVAILABLE_WEB_REFERENCE_ONLY',error_type=type(exc).__name__)
    json_new(OUT/'action_source_receipts.json',refs)
    print([(r['symbol'],r['status']) for r in refs])

if __name__=='__main__':main()
