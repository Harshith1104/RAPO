"""Versioned concrete reconciliation; original data/certifications are immutable."""
import json
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from research.nse_data_recovery.controls import json_new, write_new, digest
from .core import inputs, labels

OUT = ROOT / 'outputs/b4_3/v2'

def prepare(config):
    store = FreeSourceStore()
    full = store.load_returns(capability=CAPABILITY, as_of='2023-12-31')
    r = full.drop(columns=config['identity_exclusions'])
    x, eligible = inputs(r)
    y, ranks, ends = labels(r, eligible)
    write_new(OUT/'screened_returns.parquet', r.to_parquet())
    frame = pd.concat({n: f.stack() for n, f in x.items()}, axis=1).rename_axis(['decision', 'symbol']).reset_index()
    frame['eligible_feature'] = eligible.stack().reindex(pd.MultiIndex.from_frame(frame[['decision','symbol']])).to_numpy()
    idx = pd.MultiIndex.from_frame(frame[['decision','symbol']])
    frame['future_return20'] = y.stack().reindex(idx).to_numpy()
    frame['target_rank'] = ranks.stack().reindex(idx).to_numpy()
    frame['information_through'] = frame.decision.map(pd.Series(r.index,index=r.index).shift(1))
    frame['target_end'] = frame.decision.map(ends)
    frame['feature_class'] = np.where(frame.eligible_feature, 'B', 'C')
    frame['label_class'] = np.where(frame.target_rank.notna(), 'B', 'C')
    frame['execution_class'] = 'C'
    frame['risk_eligible'] = frame.eligible_feature
    frame['capability'] = CAPABILITY
    frame['source_receipt_sha256'] = digest(store.run/'ingress_receipt.json')
    write_new(OUT/'feature_label_panel.parquet', frame.to_parquet(index=False))
    # Reuse all original provider hashes and strengthen evidence at the intended
    # 20-session horizon; agreement is NOT independent raw-price certification.
    old = pd.read_parquet(ROOT/'outputs/b4_2/v1/return_reconciliation.parquet')
    comparison = []
    for symbol, d in old.groupby('symbol'):
        q = d.assign(date=pd.to_datetime(d.date)).set_index('date').reindex(r.index)
        agreed = q.status.eq('EXPLORATORY_CROSS_SOURCE_AGREEMENT')
        good = agreed.rolling(20,min_periods=20).sum().shift(-19).eq(20)
        py = np.expm1(np.log1p(q.provider_price_return).rolling(20,min_periods=20).sum().shift(-19))
        sy = np.expm1(np.log1p(r[symbol]).rolling(20,min_periods=20).sum().shift(-19))
        for date in r.index[good]:
            comparison.append(dict(decision=str(date.date()),symbol=symbol,provider_return20=float(py[date]),screened_return20=float(sy[date]),
                                   absolute_difference=float(abs(py[date]-sy[date])),provider_sha256=q.loc[date,'sha256'],execution=False))
    write_new(OUT/'twenty_session_corroboration.csv',pd.DataFrame(comparison).to_csv(index=False).encode())
    identity=[]
    known={'BAJFINANCE':('INE296A01024','INE296A01032'),'DRREDDY':('INE089A01023','INE089A01031'),
           'KOTAKBANK':('INE237A01028','INE237A01036'),'NESTLEIND':('INE239A01016','INE239A01024')}
    for symbol in full.columns:
        identity.append(dict(symbol=symbol,archived_isin=known.get(symbol,(None,None))[0],current_isin=known.get(symbol,(None,None))[1],
            decision='EXCLUDE_UNRESOLVED_IDENTITY_CHAIN' if symbol in known else 'RETAIN_HASH_SCREENED_EXPLORATORY_NO_SYMBOL_SPLICE',independently_verified_continuity=False))
    json_new(OUT/'identity_mapping.json',identity)
    summary=dict(schema_version='RAMA_RANK_DATA_V1',source_run=str(store.run),source_receipt_sha256=digest(store.run/'ingress_receipt.json'),
                 source_sessions=len(full),source_assets=len(full.columns),source_returns=int(full.count().sum()),assets=len(r.columns),
                 returns=int(r.count().sum()),feature_rows=int(frame.eligible_feature.sum()),labels=int(frame.target_rank.notna().sum()),
                 cross_source_complete20_chains=len(comparison),execution=False,independently_verified_returns=0,
                 basis='screened exchange-derived close price returns; action interval + following interval excluded; NOT dividend total returns',
                 publication='one session delayed completed bars; retrospective vintage unverified',
                 changes='four unresolved historical/current ISIN chains excluded; strict contiguous20 labels; source-corrob20 chains added; no invented bars or source upgrades',
                 known='HDFCBANK half-scale provider prices and RELIANCE action discontinuities: no price-unit inversion; screened intervals only',
                 source_repair_receipt_sha256=digest(ROOT/'outputs/b4_2/v2/data_repair.json'),
                 identity_probe_sha256=digest(ROOT/'outputs/b4_2/v2/older_identity_probe.json'),
                 calendar_gaps=['2017-10-19','2018-11-07'],survivorship='fixed survivor subset; historical listing membership unverified')
    json_new(OUT/'data_coverage.json',summary)
    return r, frame, summary
