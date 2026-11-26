"""Append-only price/identity/action audit of already acquired originals."""
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.b4.audit import candles
from .data import ROOT,OUT

def main():
    binding=json.loads((OUT/'data_coverage.json').read_text())
    run=ROOT/binding['source_run']
    manifest=json.loads((run/'free_source_manifest.json').read_text())
    returns=pd.read_parquet(OUT/'screened_returns.parquet')
    panel=[];identities=[]
    for entry in manifest['datasets']:
        path=ROOT/entry['normalized_path']
        if digest(path)!=entry['sha256']:raise ValueError('original bars changed')
        q=pd.read_parquet(path)
        identities.append(dict(symbol=entry['symbol'],observed_historical_isins=sorted(q['isin'].dropna().unique().tolist()),
            source_sha256=entry['sha256'],rows=len(q),first=str(q.date.min().date()),last=str(q.date.max().date()),
            excluded_from_b43=entry['symbol'] not in returns.columns,
            no_current_isin_splice=True))
        q=q[['date','symbol','series','isin','open','high','low','close','volume','source_sha256']].copy()
        q['normalized_file_sha256']=entry['sha256']
        q['price_basis']='EXCHANGE_DERIVED_UNADJUSTED_REFERENCE_NOT_CERTIFIED_EXECUTION'
        q['execution_class']='C';q['independently_verified']=False
        q['return_class']='C'
        if entry['symbol'] in returns.columns:
            good=returns[entry['symbol']].notna()
            q.loc[q.date.map(good).fillna(False),'return_class']='B'
        panel.append(q)
    write_new(OUT/'price_reference_panel.parquet',pd.concat(panel,ignore_index=True).to_parquet(index=False))
    json_new(OUT/'observed_identity_mapping.json',identities)
    actions=ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet'
    a=pd.read_parquet(actions)
    # Publisher metadata is evidence of known exclusions, not a complete verified
    # entitlement/publication history. Do not invert splits/bonuses/dividends.
    known=a[a.symbol.isin(['RELIANCE','HDFCBANK','BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'])]
    write_new(OUT/'known_action_reference.csv',known.to_csv(index=False).encode())
    refs=pd.read_csv(ROOT/'outputs/nse_a3_5_data_recovery/v1/price_reconciliation.csv')
    samples=[]
    for symbol in ('HDFCBANK','RELIANCE','ICICIBANK','INFY','TCS'):
        source=ROOT/f'outputs/b4/v1/private_provider/{symbol}_daily.json'
        if not source.exists():continue
        f=candles(json.loads(source.read_text())).set_index('date')
        for _,row in refs[refs.symbol.eq(symbol)&refs.source_origin_accepted.eq(True)].iterrows():
            date=pd.Timestamp(row.date)
            if date not in f.index:continue
            samples.append(dict(symbol=symbol,date=row.date,nse_close=float(row.nse_close),provider_close=float(f.at[date,'close']),
                provider_to_nse_close=float(f.at[date,'close']/row.nse_close),provider_sha256=digest(source),nse_sha256=row.source_sha256,
                supports='EXACT_SAMPLED_PRICE_COMPARISON_ONLY',execution_chain=False))
    json_new(OUT/'price_unit_samples.json',samples)
    json_new(OUT/'corporate_action_review.json',dict(source_sha256=digest(actions),source_rows=len(a),
        known_events=len(known),complete_verified_history=False,rights_to_redistribute_not_inferred=True,
        major_events=known[known.type.ne('dividend')][['symbol','ex_date','type','raw_subject']].astype(str).to_dict('records'),
        action_treatment='all action dates and next session remain excluded; no dividend reinvestment; strict20 labels cannot cross them',
        residual_risk='unknown actions and retrospective vendor revisions remain possible; OHLC structure alone cannot certify return adjustment',
        new_downloads=0,local_originals_reused=True,original_certification_unchanged=True))

if __name__=='__main__':main()
