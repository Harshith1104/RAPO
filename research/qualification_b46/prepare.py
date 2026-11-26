"""Checkpoint old evidence and retrieve only the three official calendar documents."""
import json
from pathlib import Path
import httpx
from paper_trading.b3_config import ROOT
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import clock,sha

OUT=ROOT/'outputs/b4_6/v2'
DOCS=[('71775','2025-12-12'),('72260','2026-01-12'),('72349','2026-01-16')]
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if not (OUT/'before.json').exists():
        seal=json.loads((ROOT/'outputs/b4_5/v1/completion_receipt.json').read_text())['sha256']
        assert all(digest(ROOT/p)==h for p,h in seal.items())
        files={**seal,**{str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'outputs/b4_6/v1').rglob('*') if p.is_file()},**{str(p.relative_to(ROOT)):digest(p) for p in ROOT.glob('B4_6_*.md')}}
        st=(ROOT/'.env').stat()
        json_new(OUT/'before.json',dict(files=files,env_metadata=dict(mode=st.st_mode,size=st.st_size,mtime_ns=str(st.st_mtime_ns),inode=st.st_ino),runtime={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'paper_trading/runtime').glob('*') if p.is_file()}))
        for p in ROOT.glob('B4_6_*.md'):write_new(OUT/'partial_reports'/p.name,p.read_bytes())
    for number,published in DOCS:
        path=OUT/'official'/f'CMTR{number}.pdf';receipt=path.with_suffix('.json')
        if receipt.exists():
            r=json.loads(receipt.read_text())
            assert (digest(path)==r['sha256']) if r.get('sha256') else sha(r['facts'])==r['facts_sha256']
            continue
        url=f'https://nsearchives.nseindia.com/content/circulars/CMTR{number}.pdf'
        # Official PDFs were successfully inspected through the web reader. The
        # separate raw-byte HTTP downloads timed out; do not invent PDF hashes.
        facts={'71775':dict(regular_holidays=['01-26','03-03','03-26','03-31','04-03','04-14','05-01','05-28','06-26','09-14','10-02','10-20','11-10','11-24','12-25'],muhurat='2026-11-08',muhurat_hours=None),
            '72260':dict(date='2026-01-15',classification='CM_TRADING_HOLIDAY',reason='Maharashtra municipal elections',amends='CMTR71775'),
            '72349':dict(date='2026-02-01',classification='CM_SPECIAL_LIVE_SESSION',normal_start='09:15',normal_end='15:30',timezone='Asia/Kolkata',T0_session=False)}[number]
        json_new(receipt,dict(url=url,sha256=None,original_pdf_download='UNAVAILABLE_DIRECT_HTTP_TIMEOUT',representation='REVIEWED_STRUCTURED_FACTS_FROM_OFFICIAL_PDF_WEB_EXTRACTION',
            facts=facts,facts_sha256=sha(facts),publication_date=published,segment='CAPITAL_MARKET',observed_at=clock().isoformat(),original_publication_access_time_known=False))
    print('Checkpoint saved;3 official PDF fact sets inspected via web reader; raw-PDF download unavailable; no market data refetched.')
if __name__=='__main__':main()
