"""Hash-bound, read-only projection of actual experiment outputs."""
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import json_new,digest
from .data import OUT

BOUND = ('preregistration.json','data_coverage.json','ranking_summary.json','hypothesis_tests.json',
         'allocation_summary.csv','risk_summary.csv','forward_status.json','state_points.json','predictions.parquet')

def main():
    p=pd.read_parquet(OUT/'predictions.parquet')
    dates=pd.Series(sorted(p.decision.unique()))
    monthly=dates.groupby(pd.to_datetime(dates).dt.to_period('M')).first().tolist()
    rows=p[p.decision.isin(monthly)].pivot(index=['decision','symbol','information_through'],columns='model',values='score').reset_index()
    uncertainty=p[p.model.eq('xgb')].groupby('decision').rank_error_sd.first().to_dict()
    rows['rank_error_sd']=rows.decision.map(uncertainty)
    weights=pd.read_csv(OUT/'theoretical_weights.csv');last=weights.decision.max()
    weights=weights[weights.decision.eq(last)]
    alloc=pd.read_csv(OUT/'allocation_summary.csv')
    cov=pd.read_csv(OUT/'risk_summary.csv')
    result=dict(schema_version='RAMA_RANK_PUBLIC_V1',label='Provisional fixed-survivor historical predictive research, not validated alpha',
        coverage=json.loads((OUT/'data_coverage.json').read_text()),ranking=json.loads((OUT/'ranking_summary.json').read_text()),
        tests=json.loads((OUT/'hypothesis_tests.json').read_text()),allocations=alloc.to_dict('records'),
        risk=cov.to_dict('records'),states=json.loads((OUT/'state_points.json').read_text()),
        ranks=rows.to_dict('records'),dates=monthly,last_target=last,weights=weights.to_dict('records'),
        forward=json.loads((OUT/'forward_status.json').read_text()),
        papers=[dict(title='Do Market Regimes Improve Machine-Learning Stock Ranking?',url='https://github.com/carlospascualmiralles/Market-Regimes-Machine-Learning',
                     status='Pinned author code inspected; full SSRN paper inaccessible; XGBRegressor percentile target and monthly Top10 reproduced; NSE features and chronology adapted'),
                dict(title='Machine Learning and the Implementable Efficient Frontier',url='https://academic.oup.com/rfs/article/39/10/3035/8524346',status='Cost-aware objective motivation only; dynamic policy learning NOT replicated'),
                dict(title='Adaptive Portfolio Optimization Using MVF',url='https://jurnal.uinsu.ac.id/index.php/zero/article/view/29447',status='Full publisher PDF inspected; signed-error/absolute-error ambiguity; RF branch omitted')],
        warning='20-session analytical price labels are not executable returns. Retrospective data vintage, survivor selection and incomplete action/unit evidence remain. 2024–2025 excluded as exposed.',
        uncertainty='Rank-error standard deviation from past calibration residuals; not a probability of success or a prediction confidence interval.',
        net_return=None,costs=None,sharpe=None,cagr=None,current_live_prediction=False,
        source_hashes={name:digest(OUT/name) for name in BOUND})
    json_new(OUT/'public_evidence.json',result)
    json_new(OUT/'public_evidence_manifest.json',dict(schema_version='RAMA_RANK_PUBLIC_MANIFEST_V1',file='public_evidence.json',sha256=digest(OUT/'public_evidence.json')))

if __name__=='__main__':main()
