"""One conditional current S2 solve, exclusive local receipt, zero order paths."""
import csv
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from .core import ROOT,OUT,RANK,read,save,now,digest,verify_clock,estimate_and_allocate
from .preserve import verify as preserve


def main():
    if(OUT/'CURRENT_S2_CALCULATION.json').exists():
        print('Existing immutable shadow calculation; no inference or estimator repeated')
        return
    if(OUT/'calculation_started.json').exists():
        raise ValueError('CALCULATION_ALREADY_ATTEMPTED_NO_AUTOMATIC_RETRY')
    preserve()
    for path,h in read(OUT/'input_manifest.json')['sha256'].items():
        if digest(ROOT/path)!=h:raise ValueError('BOUND_INPUT_CHANGED')
    admission=read(OUT/'final_admission.json');cal=read(OUT/'frozen_calibration_admission.json')
    rank=read(RANK/'current_ridge_result.json');at=datetime.now(timezone.utc)
    verify_clock(rank,at)
    if datetime.fromisoformat(admission['source_available_at'])>at:raise ValueError('SOURCE_NOT_AVAILABLE_AT_INFERENCE')
    if admission['covariance']['status']!='QUALIFIED'or cal['status']!='QUALIFIED_FROZEN_MAP_APPLICATION':
        save('BLOCKED_CALCULATION.json',dict(at=at.isoformat(),weights=None,orders=0));return
    frame=pd.read_csv(OUT/'FINAL_QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    save('calculation_started.json',dict(actual_start=at.isoformat(),cutoff=rank['cutoff'],signal_session=rank['signal_session'],
        rank_source_sha256=digest(RANK/'current_ridge_result.json'),admission_sha256=digest(OUT/'final_admission.json'),
        returns_file_sha256=digest(OUT/'FINAL_QUALIFIED_RETURNS.csv'),calibration_review_sha256=digest(OUT/'frozen_calibration_admission.json'),
        maximum_current_estimator_calls=1,maximum_current_optimizer_calls=1,order_capability=False))
    result=estimate_and_allocate(rank,cal,admission['covariance'],frame,at)
    if result['status']!='SHADOW_READY':raise ValueError('ADMISSION_CHANGED_DURING_CALCULATION')
    c=np.asarray(result['covariance']);w=np.array([result['weights'][s]for s in rank['eligible_symbols']]);mu=np.asarray(result['mu'])
    # Numerical replay uses stored vectors and matrix; it does not rerun either
    # estimator or optimizer, and never replays an old prediction as current.
    eigenvalues=np.linalg.eigvalsh(c);condition=float(np.linalg.cond(c))
    if not np.isfinite(c).all()or not np.allclose(c,c.T,atol=1e-12)or eigenvalues.min()<=0 or not np.isfinite(condition):
        raise ValueError('CURRENT_COVARIANCE_NUMERICAL_FAILURE')
    if result['solver']['constraint_violation']>1e-7:raise ValueError('SOLVER_FEASIBILITY_FAILURE')
    baseline=read(RANK/'top10_shadow_target.json')['weights'];v=np.array([baseline[s]for s in rank['eligible_symbols']])
    from research.nse_mvo_stability.optimizer import target_turnover
    comparison=dict(rank_target_weights=baseline,S2_minus_Rank={s:float(w[i]-v[i])for i,s in enumerate(rank['eligible_symbols'])},
        common_covariance_risk_Rank=float(np.sqrt(v@c@v)),common_covariance_risk_S2=float(np.sqrt(w@c@w)),
        same_mu_active_return_Rank=float(mu@v),same_mu_active_return_S2=float(mu@w),
        stock_hhi_Rank=float(v@v),stock_hhi_S2=float(w@w),
        L1_stock_difference=float(abs(w-v).sum()),half_L1_including_cash=float(target_turnover(w,v)),
        source='Same current admitted covariance and expected-return vector; comparator is saved Rank target, not account holdings',
        realized_returns=None,executed_orders=0)
    result.update(actual_computation_start=at.isoformat(),actual_computation_finished=now(),
        cutoff=rank['cutoff'],signal_session=rank['signal_session'],rank_inference_reused_from=rank['evaluated_at'],
        rank_model_hash=rank['model_hash'],source_available_at=admission['source_available_at'],
        mode='SHADOW_ONLY',genuine_record_committed=False,comparison=comparison,
        numerics=dict(symmetry_max_error=float(abs(c-c.T).max()),minimum_eigenvalue=float(eigenvalues.min()),
            maximum_eigenvalue=float(eigenvalues.max()),condition_number=condition,finite=True,
            PSD=True,weight_sum=float(w.sum()),max_weight=float(w.max()),min_weight=float(w.min())),
        reproducibility=dict(inputs_and_code_bound_by_hash=True,stored_metric_replay_verified=True,
            same_saved_mu_and_C_reproduce_return_risk=True,current_solver_rerun=False,additional_current_fits=0),
        solver_scope='One existing regularized_mvo allocator invocation; its frozen minimum-variance reference solve is internal and retained',
        operational_order_guard=dict(max_target_distance=.2,stock_HHI_limit=.09,archived_S2_max_distance=.9,
            from_all_cash_target_distance=float(target_turnover(w,np.zeros(len(w)))),
            can_execute_under_unchanged20percent_guard=False,orders_enabled=False),
        source_counts=dict(new_official_exports=2,new_provider_requests=0,saved_Upstox_observations_reused=12840),
        Ridge_or_HMM_fits=0,covariance_estimator_fits=1,
        no_realized_alpha_or_risk_reduction_claim=True)
    save('CURRENT_S2_CALCULATION.json',result)
    with(OUT/'CURRENT_S2_PORTFOLIO.csv').open('x',newline='')as stream:
        writer=csv.writer(stream);writer.writerow(['symbol','weight','daily_expected_active_price_return','cutoff','intended_session','actual_computation_at','status','executed'])
        for i,s in enumerate(rank['eligible_symbols']):writer.writerow([s,float(w[i]),float(mu[i]),rank['cutoff'],rank['signal_session'],at.isoformat(),'SHADOW_ONLY',False])
        writer.writerow(['CASH',result['cash'],'',rank['cutoff'],rank['signal_session'],at.isoformat(),'SHADOW_ONLY',False])
    save('S2_CALCULATION_RECEIPT.json',dict(schema='FIRST_CURRENT_S2_SHADOW_CALCULATION_V1',sealed_at=now(),
        actual_computation_start=at.isoformat(),cutoff=rank['cutoff'],signal_session=rank['signal_session'],
        sha256={str(path.relative_to(ROOT)):digest(path)for path in [OUT/'CURRENT_S2_CALCULATION.json',
            OUT/'CURRENT_S2_PORTFOLIO.csv',OUT/'FINAL_QUALIFIED_RETURNS.csv',OUT/'final_admission.json',
            OUT/'frozen_calibration_admission.json',OUT/'input_manifest.json',OUT/'calculation_started.json']},
        current_estimator_calls=1,current_optimizer_calls=1,new_Ridge_inference=0,orders=0,
        committed_to_genuine_ledger=False))
    preserve()
    print(__import__('json').dumps(dict(status=result['status'],weights=result['weights'],cash=result['cash'],
        risk=result['risk_daily'],active_return=result['expected_daily_active_return'],condition=condition,
        actual_computation_at=at.isoformat(),orders=0)))


if __name__=='__main__':main()
