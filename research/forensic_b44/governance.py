"""Independent axes and corrected reporting counts, without permission escalation."""
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import digest
from .audit import ROOT,OLD,OUT,save,csv,uncertainty

def corrected_counts(diagnostics,common_dates):
    d=diagnostics[diagnostics.decision.isin(common_dates)&diagnostics.status.eq('SUCCESS')]
    return d.groupby('model').decision.nunique().astype(int).to_dict()

def main():
    tests=json.loads((OLD/'hypothesis_tests.json').read_text());matrix=[]
    for t in tests:
        metric=t.get('mean_ic_difference',t.get('mean_loss_difference'))
        matrix.append(dict(id=t['hypothesis'],source='research/rama_rank/risk.py:main; protocol.json',purpose='incremental candidate comparison',
            condition='Holm p<.05 AND effect sign in every year; ranking mean improvement>=.01',threshold_source='project preregistration, not externally established economic optimum',
            metric=metric,holm_p=t['holm_p'],folds=t['fold_differences'],passes=t['passes'],classification='GENUINE_STATISTICAL_FAILURE',
            necessity='appropriate for declared strong promotion claim; not necessary to label a result exploratory',missing_fails=True,reused_for_ridge=False))
    for ident,source,condition,classification,purpose in [
        ('verified_return','research/nse_forecast_a35/gates.py:audit','independent adjusted-return observations required; count0','MISSING_INPUT_EVIDENCE','strict certified forecasting track only'),
        ('exploratory','research/nse_direct_a35/data.py:FreeSourceStore._verify','explicit capability, bound ingress hashes, development<=2023','CORRECT_GATE','separate provisional forecasting'),
        ('minimum126','research/rama_rank/run.py:main','training/calibration>=126 distinct dates; min train257','UNSUPPORTED_THRESHOLD','pragmatic sample floor, not proof of statistical power'),
        ('minimum15','research/rama_rank/run.py:main','scored cross-section>=15','UNSUPPORTED_THRESHOLD','pragmatic cross-sectional floor; not an external theorem'),
        ('state_support','research/rama_rank/risk.py:conditional','state mass AND effective n>=50; history126','CORRECT_GATE','regularized state covariance; thresholds project-specific'),
        ('execution','research/rama_rank/core.py:require_execution','always deny this predictive capability','MISSING_INPUT_EVIDENCE','execution-price/action permissions, NOT IC validity'),
        ('level','research/rama_rank/risk.py:main','Level1 only if BOTH XGB ranking tests pass','CORRECT_GATE','RAMA-Rank incremental stock-selection claim only; not global absence of information'),
        ('forward','research/rama_rank/risk.py:main','INACTIVE literal; no candidate frozen','MISSING_INPUT_EVIDENCE','offline snapshot; cannot dynamically promote any model even if tests pass'),
        ('browser_safety','paper_trading/b2_research.py:forward_signal_status; paper_trading/api.py and engine.py','fresh server quote, source/account separation, cash/holdings and acknowledgment','CORRECT_GATE','paper order safety; not research hypothesis test')]:
        matrix.append(dict(id=ident,source=source,condition=condition,classification=classification,purpose=purpose,
                           necessity='retain safety; audit-purpose distinctions apply',missing_fails=True))
    save('gate_causality.json',matrix)
    diag=pd.read_csv(OLD/'allocation_diagnostics.csv');reported=pd.read_csv(OLD/'allocation_summary.csv')
    primary=json.loads((OLD/'preregistration.json').read_text())['config']['primary_configurations']
    common=set.intersection(*(set(diag[diag.model.eq(m)&diag.status.eq('SUCCESS')].decision) for m in primary if m!='uncertainty_sensitivity'))
    counts=corrected_counts(diag,common)
    corrected=reported.copy();corrected['paired_targets']=corrected.model.map(counts)
    csv('allocation_summary_corrected.csv',corrected)
    defects=[]
    for row in reported.itertuples():
        if row.paired_targets!=counts[row.model]:defects.append(dict(id='B44_COUNT',source='research/rama_rank/risk.py:allocation_summary.csv assign(paired_targets=len(common))',
            model=row.model,before=int(row.paired_targets),after=counts[row.model],impact='reporting denominator only; no saved weights, IC, loss or gate altered',
            fix='new audit corrected_counts and versioned corrected CSV; archived producer/UI projection deliberately unchanged'))
    save('confirmed_defects.json',defects)
    # Predeclared local clean subset, without using profitability for selection.
    prices=pd.read_parquet(OLD/'price_reference_panel.parquet');actions=pd.read_csv(OLD/'known_action_reference.csv')
    blocks=[]
    for s in ['ICICIBANK','INFY','TCS']:
        d=prices[prices.symbol.eq(s)&prices.date.between('2023-01-02','2023-03-31')].sort_values('date')
        blocks.append(dict(instrument=s,interval='2023-01-02..2023-03-31',recorded_bars=len(d),identities=sorted(d['isin'].unique().tolist()),
            failed_validation='No complete independently supported dividend/entitlement and historical publication/price-unit semantics for candidate window; structural consistency insufficient',
            source='price_reference_panel.parquet plus provider/official exact-date references',deterministic_correction=False,external_evidence_required=True,
            recovered_execution_observations=0,scope='exploratory execution candidate rejected pending action/unit coverage evidence',exploratory=True))
    for s in ['BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND']:
        blocks.append(dict(instrument=s,failed_validation='historical/current ISIN chain unresolved',source='observed_identity_mapping.json / identity_mapping.json',
            deterministic_correction=False,external_evidence_required=True,recovered_execution_observations=0,scope='features/labels/execution excluded in B4.3',exploratory=True))
    blocks.extend([dict(instrument='HDFCBANK',failed_validation='2023 provider/NSE price ratio approximately0.5',source='price_unit_samples.json and2019/2025 action documents',deterministic_correction=False,external_evidence_required=True,recovered_execution_observations=0,scope='execution; return intervals separately screened'),
                   dict(instrument='RELIANCE',failed_validation='bonus2017-09-07; rights2020-05-13; demerger2023-07-20; entitlement chain incomplete',source='corporate_action_review.json',deterministic_correction=False,external_evidence_required=True,recovered_execution_observations=0,scope='action-crossing labels and execution'),
                   dict(instrument='provider histories',failed_validation='2017-10-19 /2018-11-07 special sessions absent',source='data_coverage.json',deterministic_correction=False,external_evidence_required=True,recovered_execution_observations=0,scope='calendar continuity')])
    save('data_blockers.json',blocks)
    save('evidence_axes.json',dict(engineering='PARTIALLY VERIFIED: rank/label/reload arithmetic verified; reporting-count defect corrected in audit projection; vintage unverified',
        predictive='WEAK/EXPLORATORY: Ridge modest positive development IC; no confirmatory superiority established',
        portfolio='NOT ESTIMABLE',deployment='RESEARCH ONLY',
        five_questions=dict(engineering='core calculations reproduce; one denominator defect',predictive='Ridge outperforms XGB descriptively; attribution/power limited',statistical='uncertain/dependent/exposed development',financial='blocked by specific data chains',trading='disabled; passive recorder prerequisites absent'),
        passive=dict(eligible=False,enabled=False,reason='No qualified current completed-bar features, real publication clock, and pre-outcome model/collection freeze. Existing2023 model is not a current frozen candidate.',observations=0),
        old_decisions_unchanged=True,financial_metrics=None))
    print('confirmed defects',defects,flush=True)

if __name__=='__main__':main()
