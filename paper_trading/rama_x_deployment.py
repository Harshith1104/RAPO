"""Frozen X4 component loading and pure numeric projection; no fit or promotion."""
import json,hashlib
import numpy as np
from .b3_config import ROOT

XDIR=ROOT/'outputs/b4_2/v2'
RECOVERY_SHA='b0071fc9e50c8130d8af643c1936b8223b744ff7fc5724ef2cfc7a795221e243'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())

def load_components(directory=XDIR):
    # Integrity is anchored in the preserved completion receipt, not a self-signed manifest.
    directory=directory.resolve();seal=read(XDIR/'completion_receipt.json')['sha256']
    required=['preregistration.json','calibration_models.json','hmm_diagnostics.json','screened_returns.parquet','hypothesis_tests.json','forecast_date_metrics.csv','forecast_summary.csv','filtered_research_points.csv']
    hashes={}
    for name in required:
        path=directory/name;key=str((XDIR/name).relative_to(ROOT))
        if key not in seal or digest(path)!=seal[key]:raise ValueError('FROZEN_X4_COMPONENT_CHANGED:'+name)
        hashes[key]=digest(path)
    config=read(directory/'preregistration.json')
    for name,h in config['code_sha256'].items():
        if digest(ROOT/name)!=h:raise ValueError('FROZEN_X4_CODE_CHANGED')
    model=next(r for r in read(directory/'calibration_models.json') if r['fold']==2023)
    hmm=next(r for r in read(directory/'hmm_diagnostics.json') if r['fold']==2023 and r['states']==2)
    validate_components(model)
    recovered_path=ROOT/'outputs/rama_live_completion/v1/x4_recovered_components.json'
    recovered=None
    if recovered_path.exists():
        if digest(recovered_path)!=RECOVERY_SHA:raise ValueError('RECOVERED_X4_COMPONENT_CHANGED')
        recovered=read(recovered_path)
        if recovered['original_component_hashes']!=hashes or recovered['calibration_year']!=2022:raise ValueError('RECOVERED_X4_SOURCE_INCOMPATIBLE')
    return dict(model=model,hmm=hmm,config=config,sha256=hashes,
        recovered_control_median=recovered['calibration_control_median'] if recovered else None,
        archived_same_model_terminal=recovered['archived_terminal_probability'] if recovered else None,
        research_components_complete=recovered is not None,
        feature_order=['residual_momentum_percentile_minus_half','residual_reversal_percentile_minus_half'],
        control_order=['vol20','vol_change','trend63','drawdown126'],
        deployment_complete=False,missing=([] if recovered else ['FROZEN_CALIBRATION_CONTROL_MEDIAN'])+['X4_SAME_MODEL_CAUSAL_TERMINAL_CONTINUATION','CURRENT_SOURCE_AND_SCIENTIFIC_ADMISSION'],
        status='BLOCKED_PENDING_SCIENTIFIC_REVIEW')

def validate_components(m):
    for key,shape in [('expert_coefficients',(2,)),('scaler_mean',(4,)),('scaler_scale',(4,)),('coefficients',(7,))]:
        a=np.asarray(m[key],float)
        if a.shape!=shape or not np.isfinite(a).all():raise ValueError('X4_PARAMETER_SHAPE_OR_FINITE')
    if (np.asarray(m['scaler_scale'])<=0).any():raise ValueError('X4_SCALE')
    if len(m['projections'])!=2:raise ValueError('X4_PROJECTIONS')
    for p in m['projections']:
        if np.asarray(p['coefficients']).shape!=(5,) or not np.isfinite(p['coefficients']).all() or not np.isfinite(p['residual_sd']) or p['residual_sd']<0:raise ValueError('X4_PROJECTION')

def project_x4(model,signals,controls,probabilities,transition,control_median,*,feature_order,control_order):
    """Exact saved X4 algebra for admitted components; never creates a missing median."""
    validate_components(model)
    if feature_order!=['residual_momentum_percentile_minus_half','residual_reversal_percentile_minus_half'] or control_order!=['vol20','vol_change','trend63','drawdown126']:raise ValueError('X4_FEATURE_ORDER')
    s=np.asarray(signals,float);c=np.asarray(controls,float);p=np.asarray(probabilities,float);a=np.asarray(transition,float)
    if s.ndim!=2 or s.shape[1]!=2 or c.shape!=(4,) or p.shape!=(2,) or a.shape!=(2,2) or not all(np.isfinite(v).all() for v in [s,c,p,a]) or control_median is None or not np.isfinite(control_median):raise ValueError('X4_INPUTS_OR_FROZEN_MEDIAN_MISSING')
    if (abs(s)>.5+1e-12).any() or (p<0).any() or (a<0).any() or not np.isclose(p.sum(),1) or not np.allclose(a.sum(axis=1),1):raise ValueError('X4_INPUT_RANGE')
    z=(c-model['scaler_mean'])/model['scaler_scale'];intercept=np.r_[1,z]
    hazard=1-p@np.diag(a);entropy=-np.sum(p*np.log(p.clip(1e-300)))/np.log(2)
    hz=np.array([(x-intercept@np.asarray(v['coefficients']))/max(v['residual_sd'],1e-8) for x,v in zip([hazard,entropy],model['projections'])])
    coef=np.asarray(model['coefficients']);control=intercept@coef[:5]
    gate=1/(1+max(0,control-control_median+hz@coef[5:]))
    fixed=s@np.asarray(model['expert_coefficients'])*.1
    return dict(forecast=np.clip(fixed*gate,-.005,.005).tolist(),full_gate=float(gate),predicted_logloss=float(np.r_[intercept,hz]@coef),model_fits=0)

def current_inference(bundle,features,admission):
    # Booleans from a browser never constitute source/science permissions. This
    # incomplete frozen deployment cannot currently be invoked as a live model.
    if not bundle['deployment_complete'] or admission.get('status')!='QUALIFIED':
        return dict(status='BLOCKED_PENDING_SCIENTIFIC_REVIEW',forecast=None,inference_calls=0,
            reasons=bundle['missing'],source_status='BLOCKED_PENDING_EXTERNAL_SOURCE')
    raise ValueError('REVIEWED_DEPLOYMENT_CONTRACT_REQUIRED')

def recover_archived_components(bundle):
    """Recover an omitted scalar from original calibration inputs, with no fit.

    Historical replay establishes component arithmetic only. It grants neither
    current input admission nor permission to deploy an unpromoted model.
    """
    import pandas as pd
    from types import SimpleNamespace
    from research.rama_x.model import residual_experts,regime_statistics
    from research.nse_alpha_repair.filtering import SessionClock,forward_filter
    r=pd.read_parquet(XDIR/'screened_returns.parquet')
    signals,y,beta,controls,observations=residual_experts(r)
    row=bundle['hmm'];m=bundle['model']
    model=SimpleNamespace(startprob_=np.array(row['startprob']),transmat_=np.array(row['transition']),means_=np.array(row['means']),covars_=np.array(row['covars']))
    scaler=SimpleNamespace(mean_=np.array(row['scaler_mean']),scale_=np.array(row['scaler_scale']))
    filtered=forward_filter(model,scaler,observations,SessionClock(r.index,'ARCHIVED_X4_SAME_MODEL_REPLAY_ONLY'))
    p=filtered[['filtered_0','filtered_1']].to_numpy(float);hazard,entropy=regime_statistics(p,model.transmat_)
    endpoints=pd.Series(r.index,index=r.index).shift(-2)
    cal=(r.index.year==2022)&endpoints.le('2022-12-31').to_numpy()
    c=controls.to_numpy();valid=cal&np.isfinite(c).all(axis=1)&np.isfinite(hazard)&np.isfinite(entropy)
    z=np.nan_to_num((c-m['scaler_mean'])/m['scaler_scale']);intercept=np.column_stack([np.ones(len(z)),z])
    median=float(np.median((intercept@np.asarray(m['coefficients'])[:5])[valid]))
    receipt=read(XDIR/'prediction_export_receipt.json')
    if digest(XDIR/'timestamped_predictions.parquet')!=receipt['sha256']:raise ValueError('X4_ARCHIVED_PREDICTIONS_CHANGED')
    exported=pd.read_parquet(XDIR/'timestamped_predictions.parquet')
    exported=exported[exported.model.eq('X4')&exported.decision.str.startswith('2023')]
    maximum=0.;checked=0;dates=0
    for information,frame in exported.groupby('information_through'):
        j=r.index.get_loc(pd.Timestamp(information));columns=r.columns.get_indexer(frame.symbol)
        # Frozen fit_reliability uses nan_to_num(z), so archived missing controls
        # have z=0. This explicit archived replay reproduces that convention;
        # project_x4 itself continues rejecting missing current inputs.
        replay_controls=np.where(np.isfinite(c[j]),c[j],np.asarray(m['scaler_mean']))
        result=project_x4(m,signals[j,columns],replay_controls,p[j],model.transmat_,median,
            feature_order=bundle['feature_order'],control_order=bundle['control_order'])
        difference=float(np.max(np.abs(np.array(result['forecast'])-frame.expected_residual_return.to_numpy())))
        maximum=max(maximum,difference);checked+=len(frame);dates+=1
    if maximum>1e-12:raise ValueError('X4_ARCHIVED_COMPONENT_REPLAY_MISMATCH')
    return dict(status='RESOLVED_BY_IMPLEMENTATION',calibration_control_median=median,
        calibration_valid_rows=int(valid.sum()),calibration_year=2022,rows_replayed=checked,dates_replayed=dates,
        maximum_absolute_forecast_difference=maximum,universe=list(r.columns),
        archived_terminal_date=str(filtered.index[-1].date()),archived_terminal_probability=p[-1].tolist(),
        original_component_hashes=bundle['sha256'],prediction_export_sha256=receipt['sha256'],
        reconstructed_scalar_original_publication_time=None,archived_filter_calls=1,current_filter_calls=0,
        model_fits=0,current_prediction=False,scientific_promotion=False)
