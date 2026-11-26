"""Re-open the two original local NSE ZIPs; verify bytes and sampled closes."""
import json,zipfile
import pandas as pd
from paper_trading.b3_config import ROOT
from research.nse_data_recovery.controls import digest,json_new
from .checkpoint import OUT

def main():
    archives=[];rows=[]
    for filename,expected in [('cm16JAN2023bhav.csv.zip','0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3'),('cm15JUN2023bhav.csv.zip','872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4')]:
        path=ROOT/filename;actual=digest(path);assert actual==expected
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None;names=z.namelist();assert len(names)==1
            with z.open(names[0]) as f:d=pd.read_csv(f)
        d.columns=d.columns.str.strip();d['SYMBOL']=d.SYMBOL.str.strip();d['SERIES']=d.SERIES.str.strip()
        date=pd.to_datetime(d.TIMESTAMP,format='%d-%b-%Y').dt.strftime('%Y-%m-%d').unique().tolist();assert len(date)==1
        archives.append(dict(file=filename,sha256=actual,internal_name=names[0],trading_date=date[0],zip_integrity='PASS',columns=d.columns.tolist(),records=len(d),source='NSE official All Reports; source attribution preserved from prior ingestion'))
        for symbol in ['RELIANCE','HDFCBANK','ICICIBANK','INFY','TCS']:
            q=d[d.SYMBOL.eq(symbol)&d.SERIES.eq('EQ')];assert len(q)==1
            training_path=ROOT/f'research_data/free_sources/v1/normalized/EQ40/{symbol}.parquet';raw=pd.read_parquet(training_path);v=raw[pd.to_datetime(raw.date).eq(date[0])];assert len(v)==1
            a=float(q.CLOSE.iloc[0]);b=float(v.close.iloc[0]);assert a==b
            rows.append(dict(symbol=symbol,session=date[0],series='EQ',nse_close=a,training_source_close=b,absolute_difference=abs(a-b),nse_zip_sha256=actual,training_file_sha256=digest(training_path),certification='EXACT_CLOSE_OBSERVATION_ONLY; NOT ADJACENT_RETURN_OR_COMPLETE_HISTORY'))
    json_new(OUT/'nse_sample_recheck.json',dict(schema_version='B47_NSE_RECHECK_V1',archives=archives,records=rows,no_new_downloads=True,no_series_certification=True))
    print('2 original ZIP hashes/integrity reverified;10/10 EQ training-source closes exactly match NSE; no global return certification')

if __name__=='__main__':main()
