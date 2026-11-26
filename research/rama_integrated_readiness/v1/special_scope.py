"""Reuse all rows of the eight protected official archives, without redownload."""
from decimal import Decimal
import pandas as pd
from common import *
from pilot import bhav,content_feasibility,isin_valid


def main():
    receipt=ROOT/'outputs/rama_x_exploratory_b2_v1/v1/archive_refetch_receipt.json'
    rows=[];bars=[];sources=[]
    for r in read(receipt):
        day=r['session'];name='cm'+pd.Timestamp(day).strftime('%d%b%Y').upper()+'bhav.csv.zip'
        p=ROOT/'research_data/rama_x_ax2_official_recovery/v1/raw'/name
        assert r['status']==200 and r['matches_staged'] and digest(p)==r['sha256']
        content,meta=bhav(p.read_bytes(),day);source_hash=digest(p)
        sources.append(dict(session=day,file=str(p.relative_to(ROOT)),sha256=source_hash,url=r['url'],
            actual_retrieved_at_utc=r['retrieved_at_utc'],reused_at_utc=now(),original_publication_at=None,
            EQ_rows=sum(x['SERIES']=='EQ' for x in content),**meta))
        for line,c in enumerate(content,2):
            eq=c['SERIES']=='EQ'
            valid_ohlc=all(Decimal(c[k]).is_finite() and Decimal(c[k])>0 for k in ['OPEN','HIGH','LOW','CLOSE'])
            if valid_ohlc:valid_ohlc=Decimal(c['LOW'])<=min(Decimal(c['OPEN']),Decimal(c['CLOSE']))<=max(Decimal(c['OPEN']),Decimal(c['CLOSE']))<=Decimal(c['HIGH'])
            rows.append(dict(session=day,symbol=c['SYMBOL'],series=c['SERIES'],isin=c['ISIN'],
                open=c['OPEN'],high=c['HIGH'],low=c['LOW'],close=c['CLOSE'],volume=c['TOTTRDQTY'],turnover=c['TOTTRDVAL'],
                EQ_isin_checksum_ok=isin_valid(c['ISIN']) if eq else '',positive_ohlc_range_ok=valid_ohlc,
                source_file=str(p.relative_to(ROOT)),source_sha256=source_hash,csv_member=meta['member'],csv_line=line,
                actual_retrieved_at_utc=r['retrieved_at_utc'],original_publication_at='',historical_qualification=False))
            if eq:bars.append(dict(session=day,symbol=c['SYMBOL'],isin=c['ISIN'],volume=int(c['TOTTRDQTY']),turnover=float(c['TOTTRDVAL'])))
    table(B/'special_session_all_series_source_content.csv',rows)
    save(B/'special_session_reuse_manifest.json',dict(source_receipt=str(receipt.relative_to(ROOT)),source_receipt_sha256=digest(receipt),
        archives=sources,raw_rows=len(rows),EQ_rows=len(bars),original_sources_modified=0,network_requests=0,
        EQ_checksum_invalid=sum(r['EQ_isin_checksum_ok'] is False for r in rows),
        EQ_ohlc_invalid=sum(r['series']=='EQ' and not r['positive_ohlc_range_ok'] for r in rows),
        annual_missing_sessions_covered_as_content=True,full_pool_or_vintage_qualified=False))
    table(B/'content_liquidity_with_official_special_sessions_NOT_QUALIFICATION.csv',content_feasibility(pd.DataFrame(bars)))
    save(B/'special_session_scope_resolution.json',dict(
        annual_only_report='content_window_gap_assessment.csv',scope='Annual files only; not all available local sources',
        additive_recovery='special_session_all_series_source_content.csv',
        corrected_content_diagnostic='content_liquidity_with_official_special_sessions_NOT_QUALIFICATION.csv',
        eight_missing_annual_sessions_recovered_from_existing_official_archives=True,
        covered_actual_sessions_2017_2023=1733,
        unresolved='Before2017 scope, complete preopen master/status, exact historical versions, action/unit chain and exit payoffs remain unqualified',
        qualification_gate_changed=False,qualified_dates=0))
    print(json.dumps(dict(reused_archives=len(sources),all_series_rows=len(rows),EQ_rows=len(bars),qualified_dates=0)))


if __name__=='__main__':main()
