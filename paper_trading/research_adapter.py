"""Allowlisted, hash-bound, read-only archive projection. No model invocation."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.numerics import validate_covariance
from .engine import DomainError

ROOT=Path(__file__).resolve().parents[1]
LIMITATIONS=[
    'Historical exploratory snapshot (2017–2023), not live quotes or independently certified returns.',
    'Publication vintage is unverified; retrospective corporate-action screens and survivor bias remain.',
    'Private educational use only; redistribution/commercial rights are not established.',
    'HMM is an unpromoted challenger. No fresh HMM signals or automatic order generation.',
    'Covariance/window assumptions materially change weights. Preview is not an order or investment advice.'
]

class ResearchAdapter:
    def __init__(self,root=ROOT):
        self.root=Path(root)
        baseline=json.loads((self.root/'outputs/b0/v1/protected_before.json').read_text())
        self.hashes=baseline['files']
        self.run='outputs/nse_a3_5c/v2'
        self.direct='outputs/nse_a3_5_direct/v2'
        manifest=self.json(self.direct+'/free_source_manifest.json')
        self.entries={x['symbol']:x for x in manifest['datasets'] if x['status']=='QUALIFIED'}
        # Reuse the ingress gate, including original archives and permission receipt.
        FreeSourceStore(self.root/self.direct)._verify(CAPABILITY,'2023-12-31')
        self.instruments={}
        for symbol,e in self.entries.items():
            d=pd.read_parquet(self.checked(e['normalized_path']))
            r=d.sort_values('date').iloc[-1]
            self.instruments[symbol]=dict(symbol=symbol,series='EQ',isin=str(r['isin']),exchange='NSE',currency='INR',
                identity_as_of=str(pd.Timestamp(r['date']).date()),source_type='HISTORICAL_EXPLORATORY',
                source_name='TejHQ exchange-derived educational snapshot',quality='EXPLORATORY_UNVERIFIED_PUBLICATION_VINTAGE')

    def checked(self,path):
        p=Path(path);p=p if p.is_absolute() else self.root/p
        try:relative=str(p.resolve().relative_to(self.root.resolve()))
        except ValueError:raise DomainError('ARCHIVE_INTEGRITY','Archive path outside allowlist',503)
        expected=self.hashes.get(relative)
        if not expected or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
            raise DomainError('ARCHIVE_INTEGRITY','Research archive changed or missing; research endpoint disabled',503)
        return p

    def json(self,path):return json.loads(self.checked(path).read_text())

    def envelope(self,data,paths,version='A3.5C/v2'):
        evidence={}
        for path in paths:
            p=self.checked(path);relative=str(p.relative_to(self.root))
            evidence[relative]=self.hashes[relative]
        # JSON through pandas removes NaN and converts timestamps without inventing values.
        return dict(version=version,label='HISTORICAL_EXPLORATORY_NOT_EXECUTABLE',data=data,
                    limitations=LIMITATIONS,provenance=evidence)

    def history(self,symbol,limit=252):
        if symbol not in self.entries:raise DomainError('UNKNOWN_INSTRUMENT','Unknown research symbol',404)
        p=self.entries[symbol]['normalized_path'];d=pd.read_parquet(self.checked(p)).sort_values('date').tail(limit)
        rows=json.loads(d[['date','open','high','low','close','volume','isin','series']].to_json(orient='records',date_format='iso'))
        return self.envelope(dict(symbol=symbol,source_type='HISTORICAL_EXPLORATORY',records=rows,
            price_basis='unadjusted exchange-derived; not certified execution',market_timestamp_convention='session date, not publication timestamp',
            received_at=None,freshness='HISTORICAL_NOT_ELIGIBLE_FOR_FILL',source_name=self.instruments[symbol]['source_name']),[p],'direct-v2 / source-bars-v1')

    def forecasts(self,symbol=None):
        if symbol is not None and symbol not in self.entries:raise DomainError('UNKNOWN_INSTRUMENT','Unknown research symbol',404)
        path='research_data/free_sources/v2/research/return_forecasts.parquet'
        d=pd.read_parquet(self.checked(path));d=d[d.decision_session.eq(d.decision_session.max())]
        if symbol:d=d[d.symbol.eq(symbol)]
        # No future realized targets in the frontend payload.
        d=d.drop(columns=['target'],errors='ignore')
        return self.envelope(json.loads(d.to_json(orient='records',date_format='iso')),[path],'direct-v2 / saved Stage-A forecasts')

    def covariance(self):
        p=self.direct+'/covariance_diagnostics.csv';d=pd.read_csv(self.checked(p));d=d[d.decision_session.eq(d.decision_session.max())]
        return self.envelope(json.loads(d.to_json(orient='records')),[p],'direct-v2 / saved covariance diagnostics')

    def allocation(self,method='minimum_variance'):
        if method not in ('minimum_variance','equal_weight','regularized_mvo'):
            raise DomainError('UNSUPPORTED_MODEL','Only stored B0 preview models are supported',422)
        gate=self.json(self.run+'/gate_decision.json')
        if gate.get('selected')!='minimum_variance' or gate.get('failed_solver_attempts')!=0:
            raise DomainError('ALLOCATION_GATE','Stored baseline gate does not pass',503)
        wpath=self.run+'/target_weights.csv';spath=self.run+'/solver_diagnostics.csv'
        weights=pd.read_csv(self.checked(wpath));date=weights.date.max()
        w=weights[weights.date.eq(date)&weights.method.eq(method)].copy()
        s=pd.read_csv(self.checked(spath));s=s[s.decision_session.eq(date)&s.method.eq(method)]
        if len(s)!=1 or len(w)!=41 or w.symbol.duplicated().any():raise DomainError('ALLOCATION_GATE','Ambiguous or missing target vector',503)
        d=s.iloc[0];stock=w.loc[w.symbol.ne('CASH'),'weight'];cash=w.loc[w.symbol.eq('CASH'),'weight']
        if (d.status!='SUCCESS' or d.constraint_violation>1e-7 or not np.isfinite(w.weight).all()
            or stock.min()<-1e-9 or stock.max()>.1000001 or len(cash)!=1 or cash.iloc[0]<-1e-9
            or abs(w.weight.sum()-1)>1e-7 or any(x not in self.entries for x in w.symbol if x!='CASH')):
            raise DomainError('ALLOCATION_GATE','Target numerical/constraint checks failed',503)
        cpath='research_data/free_sources/v2/research/covariance_forecasts.npz'
        with np.load(self.checked(cpath),allow_pickle=False) as z:validate_covariance(z[date.replace('-','')+'_ledoit_wolf'])
        return self.envelope(dict(date=date,method=method,experimental=method=='regularized_mvo',
            selected_baseline='minimum_variance',risk_model='Ledoit-Wolf daily covariance',
            weights=json.loads(w[['symbol','weight']].to_json(orient='records')),
            diagnostics=json.loads(s.to_json(orient='records'))[0],gate=gate,
            sensitivity='HIGH: alternative covariance estimates moved minimum-variance stock L1 by up to 1.3463 in A3.5C.',
            order_conversion_enabled=False,refitted=False),[wpath,spath,cpath,self.run+'/gate_decision.json'])

    def regimes(self):
        # The inspected archive has probabilities but B0 has not established
        # their precise filtered/smoothed display semantics. Fail closed.
        return self.envelope(dict(status='UNAVAILABLE_FOR_B0_VALIDATED_VISUALIZATION',
            reason='Stored HMM research exists; filtered-state and display semantics are not certified by this adapter.',
            HMM_promoted=False,automatic_signals=False),[self.run+'/gate_decision.json'])

    def provenance(self):
        gate=self.json(self.run+'/gate_decision.json')
        return self.envelope(dict(gate=gate,capability=CAPABILITY,executable_prices=False,
            certified_performance=False,independent_return_certification=False,
            source_types=['HISTORICAL_EXPLORATORY','HISTORICAL_OFFICIAL_REFERENCE','LIVE_OR_DELAYED_AUTHORIZED','DEMO_SYNTHETIC','MANUAL_TEST_QUOTE'],
            active_fill_source='DEMO_SYNTHETIC',live_feed=None),[self.run+'/gate_decision.json',self.direct+'/free_source_manifest.json'])
