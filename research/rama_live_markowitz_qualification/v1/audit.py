"""Audit admitted Rank inputs for S2; no acquisition, fit or fallback portfolio."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT

OUT=ROOT/'outputs/rama_live_markowitz_qualification/v1'
RANK=ROOT/'outputs/rama_live_cutoff_extension/v1'
CALIBRATION=ROOT/'outputs/b4_3/v2/calibration.json'
def read(path):return json.loads(Path(path).read_text())
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def covariance_admission(returns,symbols,cutoff,scope_start='2026-01-16'):
    if list(returns.columns)!=list(symbols) or len(symbols)!=len(set(symbols)):
        raise ValueError('STOCK_ORDER_OR_UNIVERSE_MISMATCH')
    if returns.index.has_duplicates or not returns.index.is_monotonic_increasing:raise ValueError('INVALID_SESSION_CHRONOLOGY')
    if any(str(d.date())>cutoff for d in returns.index):raise ValueError('FUTURE_RISK_INPUT')
    panel=returns.loc[scope_start:cutoff].tail(756)
    if np.isinf(panel.to_numpy()).any() or (panel<=-1).any().any():raise ValueError('INVALID_RETURN_VALUES')
    counts={s:int(panel[s].count()) for s in symbols};joint=int(panel.dropna().shape[0])
    sufficient=all(n>=600 for n in counts.values()) and joint>=126 and len(symbols)>=15
    return dict(status='QUALIFIED' if sufficient else 'BLOCKED_INSUFFICIENT_QUALIFIED_RISK_HISTORY',
        symbols=list(symbols),cutoff=cutoff,qualified_scope=[scope_start,cutoff],observed_session_slots=len(panel),
        required_per_stock=600,maximum_history_slots=756,minimum_synchronous_rows=126,
        per_stock_valid_returns=counts,per_stock_shortfall={s:max(0,600-n) for s,n in counts.items()},
        synchronous_rows=joint,risk_eligible_stocks=sum(n>=600 for n in counts.values()),
        estimator='Existing Ledoit-Wolf daily covariance; not invoked until admission passes',
        units='daily_decimal_return_squared',matrix=None,min_eigenvalue=None,condition_number=None,
        input_returns_hash=hashlib.sha256(panel.to_csv(float_format='%.17g').encode()).hexdigest(),
        no_historical_2023_panel_concatenated=True,no_missing_return_filling=True)

def calibration_admission(row,rank,calibration_sha):
    if row.get('model')!='ridge' or row.get('fold')!=2023 or row.get('horizon')!=20 or row.get('units')!='daily_decimal_active_price_return':
        raise ValueError('CALIBRATION_MODEL_HORIZON_OR_UNITS_MISMATCH')
    if not all(np.isfinite(row.get(k,np.nan)) for k in ['slope_20','residual_sd_20','shrinkage']):raise ValueError('INVALID_CALIBRATION_PARAMETERS')
    if not row['training_end']<rank['cutoff'] or not row['calibration_end']<rank['cutoff']:raise ValueError('CALIBRATION_FUTURE_LABEL_BOUNDARY')
    return dict(status='BLOCKED_CURRENT_CALIBRATION_COMPATIBILITY_UNREVIEWED',
        frozen_candidate_exists=True,application_requires_new_fit=False,application_requires_current_future_labels=False,
        time_expiry_inferred_from_2023=False,archived_fold=2023,model='ridge',artifact_file=str(CALIBRATION.relative_to(ROOT)),
        artifact_sha256=calibration_sha,candidate=row,
        exact_transform='pct=rank(score,pct=True)-0.5; mu=clip(pct*slope_20/20,-0.002,0.002)',
        slope_training='dot(cs,centered_future_return20)/(dot(cs,cs)+100), then multiply by0.1',
        score_centering='Rank percentiles on the exact S2 risk-eligible stock pool, not raw Ridge scores',
        target_centering='Held-out20-session stock price return minus same-date calibration cross-sectional mean',
        active_not_absolute_return=True,units='daily_decimal_active_price_return',horizon_input=20,horizon_output=1,
        conversion='Existing first-order /20, not compounded wealth or cash-inclusive total return',
        archived_scope='Held-out2022 calibration for the frozen2023 outer-fold Ridge; no evaluation labels needed at inference',
        current_rank_model_hash=rank['model_hash'],current_cohort=rank['eligible_symbols'],current_mu=None,
        current_compatibility_binding=None,
        missing_review='No existing deployment/scoped review binds this archived mean map to the2026 B48 event-screened source/label basis and current risk-eligible cohort. Rank-only input admission did not qualify expected-return magnitudes.',
        required_review_fields=['exact Ridge file/artifact hash','calibration file and selected Ridge-row hash','supported current source/label basis',
            'supported cohort and risk-pool reranking rule','20-session active-price-return target and daily /20 convention','shrinkage and cap retained',
            'nonfuture training/calibration endpoints and actual availability','explicit read-only mean-map compatibility conclusion'],
        scope_note='Mathematical deployability is established; current mean admission is not inferred from numerical computability or an invented expiry date.')

def validate_matrix(matrix,symbols,expected):
    from research.nse_direct_a35.numerics import validate_covariance
    if list(symbols)!=list(expected):raise ValueError('COVARIANCE_STOCK_ORDER_MISMATCH')
    c=validate_covariance(matrix)
    if c.shape!=(len(expected),len(expected)):raise ValueError('COVARIANCE_DIMENSION_MISMATCH')
    eig=float(np.linalg.eigvalsh(c).min());ridge=max(0.,max(float(np.trace(c)/len(c))*1e-8,1e-12)-eig)
    regularized=c+np.eye(len(c))*ridge
    return dict(min_eigenvalue=eig,required_diagonal_floor=ridge,condition_number=float(np.linalg.cond(regularized)))

def s2_gate(rank,calibration,covariance):
    reasons=[]
    if rank.get('status')!='SHADOW_READY' or not rank.get('current_signal_computed'):reasons.append('QUALIFIED_CURRENT_RANK_REQUIRED')
    if calibration['status']!='QUALIFIED':reasons.append(calibration['status'])
    if covariance['status']!='QUALIFIED':reasons.append(covariance['status'])
    return dict(status='QUALIFIED' if not reasons else 'BLOCKED',reasons=reasons,
        weights=None,cash=None,expected_daily_active_return=None,risk_daily=None,concentration=None,
        hypothetical_one_way_reallocation=None,illustrative_costs=None,proposed_orders=[],orders_enabled=False)

def compute_if_qualified(rank,calibration,covariance,previous):
    result=s2_gate(rank,calibration,covariance)
    if result['status']=='BLOCKED':return result
    # Only internally admitted vectors/matrices may reach this boundary. No API
    # client can submit inputs, calibration overrides, prices or execution flags.
    from research.nse_mvo_stability.optimizer import allocate,Constraints
    symbols=rank['eligible_symbols'];mu=np.asarray(calibration['current_mu'],float)
    if (calibration.get('units')!='daily_decimal_active_price_return' or calibration.get('horizon_output')!=1
        or calibration.get('horizon_input')!=20 or calibration.get('current_rank_model_hash')!=rank.get('model_hash')):
        raise ValueError('MEAN_MODEL_OR_UNITS_MISMATCH')
    if covariance.get('units')!='daily_decimal_return_squared' or covariance.get('cutoff')!=rank.get('cutoff'):
        raise ValueError('COVARIANCE_UNITS_OR_CUTOFF_MISMATCH')
    validate_matrix(covariance['matrix'],covariance['symbols'],symbols)
    if mu.shape!=(len(symbols),) or not np.isfinite(mu).all():raise ValueError('UNQUALIFIED_MEAN_VECTOR')
    weights,diagnostics=allocate(mu,covariance['matrix'],np.zeros(len(mu)),previous,np.ones(len(mu),bool),
        Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1,gamma=10,l2=.02,max_turnover=.9,turnover_penalty=.0001),method='regularized_mvo')
    result.update(status='SHADOW_READY',weights=dict(zip(symbols,map(float,weights))),cash=diagnostics['cash'],
        expected_daily_active_return=diagnostics['expected_return'],risk_daily=diagnostics['volatility'],concentration=diagnostics['stock_hhi'])
    return result

def main():
    from research.rama_live_cutoff_extension.v1.audit import extension_context,cohort_admission
    ctx,histories,store,cohort=extension_context()
    rank=read(RANK/'current_ridge_result.json');baseline=read(RANK/'top10_shadow_target.json')
    admitted=cohort_admission(ctx,histories,store,cohort)
    if admitted['eligible_count']!=15 or set(rank['eligible_symbols'])!=set(cohort):raise ValueError('CURRENT_RANK_SOURCE_ADMISSION_CHANGED')
    if rank['cutoff']!=ctx.cutoff or rank['signal_session']!=ctx.signal_session or rank['model_hash']!=ctx.spec['artifact_hash']:
        raise ValueError('CURRENT_RANK_MODEL_OR_DATE_MISMATCH')
    if not set(rank['scores'])==set(rank['eligible_symbols']) or not np.isfinite(list(rank['scores'].values())).all():raise ValueError('INVALID_SAVED_RANK')
    symbols=rank['eligible_symbols'];by={h.symbol:h for h in histories}
    returns=pd.DataFrame({s:by[s].returns for s in symbols})
    risk=covariance_admission(returns,symbols,ctx.cutoff)
    row=next(r for r in read(CALIBRATION) if r['model']=='ridge' and r['fold']==2023)
    cal=calibration_admission(row,rank,digest(CALIBRATION))
    # Existing current Rank target is a comparator only, never assumed to be
    # the current account holdings or an optimizer fallback portfolio.
    result=compute_if_qualified(rank,cal,risk,np.zeros(len(symbols)))
    split=pd.read_csv(ROOT/'outputs/b4_3/v2/walk_forward_splits.csv').query('fold==2023').to_dict('records')[0]
    hmm_rows=read(ROOT/'outputs/b4_3/v2/hmm_diagnostics.json')
    hmm=next(r for r in hmm_rows if r['fold']==2023 and r['states']==2)
    payload=dict(schema='CURRENT_S2_S3_QUALIFICATION_V1',audited_at=datetime.now(timezone.utc).isoformat(),mode='SHADOW_ONLY',
        rank=dict(status='ADMITTED_SAVED_CURRENT_RANK',inference_at=rank['evaluated_at'],cutoff=rank['cutoff'],signal_session=rank['signal_session'],
            model_hash=rank['model_hash'],model_file_sha256=rank['model_file_sha256'],symbols=symbols,scores=rank['scores'],
            source_result_sha256=digest(RANK/'current_ridge_result.json'),rerun=False),
        baseline=dict(status='ADMITTED_RANK_TOP10_SHADOW_ONLY',weights=baseline['weights'],source_sha256=digest(RANK/'top10_shadow_target.json')),
        calibration=cal,covariance=risk,s2=result,
        s3=dict(status='BLOCKED',reasons=['S2_ADMISSIBLE_MEANS_AND_COVARIANCE_REQUIRED','HMM_CURRENT_OBSERVATION_BASIS_UNQUALIFIED',
            'HMM_SAME_MODEL_TERMINAL_AND_SEQUENTIAL_HISTORY_MISSING'],probabilities=None,covariance=None,weights=None,
            current_cohort=15,minimum_regime_cross_section=30,minimum_original_training_rows=500,minimum_state_mass_and_effective_support=50,
            conditional_prior_rows=126,archived_parameter_cutoff=hmm['training_end'],parameters_file='outputs/b4_3/v2/hmm_diagnostics.json',
            parameters_sha256=digest(ROOT/'outputs/b4_3/v2/hmm_diagnostics.json'),scaler_dimensions=len(hmm['scaler_mean']),
            state_count=2,filtered_not_smoothed_required=True,independent_HMM_benefit='NOT_ESTABLISHED'),
        constraints=dict(long_only=True,equity=.9,cash=.1,stock_cap=.1,gamma=10,l2=.02,turnover_penalty=.0001,
            archived_S2_max_target_distance=.9,archived_initial_reference='Independent all-cash research target',
            operational_preview_max_target_distance=.2,operational_stock_hhi_limit=.09,
            regularization_anchor='Minimum variance target derived from the supplied covariance; changes with covariance'),
        paper_preview=dict(status='BLOCKED_NO_S2_TARGET',reason='No qualified S2 target; authorized portfolio/quote prerequisites not requested or assumed',
            target_vs_current=None,proposed_orders=[],virtual_orders_executed=0,broker_orders_executed=0),
        comparison=dict(status='NOT_ESTIMABLE',L1=None,one_way_reallocation=None,cost_10_25_50bps=None,common_plain_risk_difference=None,
            common_HMM_risk_difference=None,reason='No admissible S2/S3 weights or covariance; missing quantities are not zero'),
        calibration_split=split,source_activity=dict(saved_real_Upstox_history_reused=True,cohort_source_closes_per_stock=195,
            saved_cohort_candle_observations=5850,new_provider_requests=0,new_LTPC_observations=0,new_rank_predictions=0),
        controls=dict(recorder='OFF',candidate9='INACTIVE',genuine_ledger_events=47,genuine_predictions=0,genuine_outcomes=0,
            orders_enabled=False,automatic_evaluation=False,model_fits=0,covariance_estimation_calls=0,optimizer_calls=0))
    save('qualification_payload.json',payload)
    returns.loc['2026-01-16':ctx.cutoff].to_csv(OUT/'QUALIFIED_RETURN_AVAILABILITY.csv')
    save('input_manifest.json',dict(sha256={p:digest(ROOT/p) for p in [
        'outputs/rama_live_cutoff_extension/v1/completion_receipt.json','outputs/rama_live_cutoff_extension/v1/current_ridge_result.json',
        'outputs/rama_live_cutoff_extension/v1/top10_shadow_target.json','outputs/b4_3/v2/calibration.json','outputs/b4_3/v2/walk_forward_splits.csv',
        'research/rama_rank/core.py','research/rama_rank/run.py','research/rama_rank/risk.py','research/btp_strategy_demo/v1/core.py',
        'research/nse_direct_a35/numerics.py','research/nse_mvo_stability/optimizer.py','outputs/b4_3/v2/hmm_diagnostics.json']}))
    print(json.dumps(dict(S2=result['status'],calibration=cal['status'],covariance=risk['status'],stock_counts=risk['per_stock_valid_returns'],
        synchronous_rows=risk['synchronous_rows'],S3='BLOCKED',new_source_requests=0,optimizer_calls=0)))
if __name__=='__main__':main()
