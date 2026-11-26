"""Artifact-bound offline strategy projections. No training, network or recorder."""
from pathlib import Path
import hashlib,json,math
import numpy as np
import pandas as pd
from research.rama_rank.core import FEATURES,daily_mu
from research.nse_mvo_stability.optimizer import allocate,Constraints,target_turnover
from research.nse_direct_a35.numerics import validate_covariance

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/btp_strategy_demo/v1'
RANK='outputs/b4_3/v2/'
X='outputs/b4_2/v2/'
LABEL='HISTORICAL_EXPLORATORY'
REASON='No qualified execution,dated fills/costs or genuine prospective observations;analytical price/residual labels are not portfolio performance.'
INPUTS=[RANK+n for n in ['public_evidence.json','public_evidence_manifest.json','predictions.parquet','feature_label_panel.parquet','screened_returns.parquet',
 'calibration.json','preregistration.json','covariance_forecasts.npz','hmm_diagnostics.json','state_points.json','ranking_summary.json','hypothesis_tests.json',
 'allocation_summary.csv','allocation_diagnostics.csv','theoretical_weights.csv','risk_summary.csv','walk_forward_splits.csv','data_coverage.json','forward_status.json',
 'models/ridge_2021.json','models/ridge_2022.json','models/ridge_2023.json','hmm2_2021_filtered.csv','hmm2_2022_filtered.csv','hmm2_2023_filtered.csv']]
INPUTS += [X+n for n in ['public_evidence.json','public_evidence_manifest.json','preregistration.json','forecast_summary.csv','hypothesis_tests.json',
 'filtered_research_points.csv','allocation_diagnostics.csv','theoretical_weights.csv','timestamped_predictions.parquet','prediction_export_receipt.json',
 'input_binding.json','hmm_diagnostics.json','calibration_models.json']]
INPUTS += ['outputs/rama_x_exploratory_b2_v1/v1/results.json','outputs/rama_x_ax2_official_recovery/v2/scientific_decision.json',
 'outputs/b4_9_1/v1/active_registry.json','outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json','paper_trading/runtime/prospective-b45.sqlite3',
 'outputs/rama_x_accelerated_revision/v1/final_decision.json','research/nse_mvo_stability/optimizer.py','research/nse_direct_a35/numerics.py',
 'research/rama_rank/core.py','research/b4/pilot.py','research/rama_rank/risk.py','research/nse_alpha_repair/filtering.py','research/rama_x/model.py','research/rama_x/run.py']
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(value):
 if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
 if isinstance(value,(list,tuple,np.ndarray)):return [clean(v) for v in value]
 if isinstance(value,np.generic):return clean(value.item())
 if isinstance(value,float) and not math.isfinite(value):return None
 return value
def missing(reason):return dict(status='NOT_ESTIMABLE',value=None,reason=reason)
def performance():return {key:missing(REASON) for key in ['net_return','sharpe','cagr','drawdown','realized_costs','realized_turnover','prospective_alpha']}

class Artifacts:
 def __init__(self,expected,root=ROOT):self.expected=expected;self.root=Path(root)
 def checked(self,name):
  if name not in self.expected:raise ValueError('UNBOUND_RESEARCH_SOURCE:'+name)
  p=self.root/name
  if not p.is_file() or digest(p)!=self.expected[name]:raise ValueError('RESEARCH_SOURCE_HASH_CHANGED:'+name)
  return p
 def json(self,name):return json.loads(self.checked(name).read_bytes())
 def frame(self,name):
  p=self.checked(name);return pd.read_parquet(p) if p.suffix=='.parquet' else pd.read_csv(p)
 def validate_public(self,prefix):
  m=self.json(prefix+'public_evidence_manifest.json');p=self.checked(prefix+'public_evidence.json')
  if digest(p)!=m['sha256']:raise ValueError('PUBLIC_EVIDENCE_HASH_CHANGED')
  d=json.loads(p.read_bytes())
  for name,h in d['source_hashes'].items():
   if digest(self.checked(prefix+name))!=h:raise ValueError('PUBLIC_SOURCE_HASH_CHANGED')
  return d

def stable_ranks(rows):
 f=pd.DataFrame(rows)
 if f.empty or f.symbol.duplicated().any() or not np.isfinite(f.score).all():raise ValueError('INVALID_RANK_INPUT')
 return f.sort_values(['score','symbol'],ascending=[False,True],kind='stable').reset_index(drop=True)

def replay_ridge(matrix,artifact):
 """Replay the existing serialized imputer/scaler/linear model, no estimator fit."""
 a=artifact;x=np.asarray(matrix,float);med=np.asarray(a['imputation']);flags=np.asarray(a.get('indicator_indices',[]),int)
 if x.ndim!=2 or x.shape[1]!=len(med) or np.isinf(x).any():raise ValueError('RIDGE_FEATURE_DIMENSIONS')
 z=np.c_[np.where(np.isnan(x),med,x),np.isnan(x)[:,flags]]
 if z.shape[1]!=len(a['coef']) or np.any(np.asarray(a['scale'])<=0):raise ValueError('RIDGE_SERIALIZED_DIMENSIONS')
 result=((z-a['scale_mean'])/a['scale'])@np.asarray(a['coef'])+a['intercept']
 if not np.isfinite(result).all():raise ValueError('NONFINITE_RIDGE_SCORE')
 return result

def validate_hmm(probabilities,information_through,decision,fit_end):
 p=np.asarray(probabilities,float)
 if p.shape!=(2,) or not np.isfinite(p).all() or (p<0).any() or not np.isclose(p.sum(),1,atol=1e-8):raise ValueError('INVALID_HMM_PROBABILITIES')
 if not str(fit_end)[:10]<=str(information_through)[:10]<str(decision)[:10]:raise ValueError('HMM_DATE_OR_TRAINING_LOOKAHEAD')
 return p

def allocation_result(ident,name,date,cut,assets,weights,mu,cov,plain,previous=None,origin='OFFLINE_NUMERICAL_PREVIEW',diagnostics=None):
 w=np.asarray(weights,float);previous=np.zeros(len(w)) if previous is None else np.asarray(previous,float)
 cash=1-float(w.sum())
 if len(assets)!=len(w) or len(set(assets))!=len(w) or not np.isfinite(w).all() or w.min(initial=0)<-1e-8 or w.max(initial=0)>.1000001 or abs(w.sum()-.9)>1e-7 or abs(w.sum()+cash-1)>1e-9:raise ValueError('PORTFOLIO_CONSTRAINT_VIOLATION')
 if not cut<date:raise ValueError('ALLOCATION_LOOKAHEAD')
 stock_notional=float(np.abs(w-previous).sum())
 return clean(dict(id=ident,name=name,status='EXPLORATORY_ONLY',data_class=LABEL,evaluation_date=date,information_through=cut,
  comparison_family='RANK_36_SCREENED_PRICE_PANEL',membership_evidence='Fixed survivor subset;past score/risk admission only;historical complete master/PIT source availability unqualified',
  origin=origin,weights=[dict(symbol=s,weight=float(v)) for s,v in zip(assets,w)],cash_weight=cash,equity_weight=float(w.sum()),
  universe=assets,expected_daily_active_return=float(w@mu) if mu is not None else None,
  risk_daily=float(np.sqrt(w@cov@w)) if cov is not None else None,common_plain_risk_daily=float(np.sqrt(w@plain@w)) if plain is not None else None,
  risk_type='EX_ANTE_DAILY_NOT_REALIZED',stock_hhi=float(w@w),effective_holdings=float(w.sum()**2/(w@w)),max_weight=float(w.max()),
  turnover=target_turnover(w,previous),turnover_basis='Theoretical target distance including cash from an explicit all-cash anchor;not executed turnover',
  stock_traded_notional_fraction=stock_notional,cost_sensitivity=[dict(one_way_bps=bps,illustrative_capital_fraction=stock_notional*bps/10000) for bps in [10,25,50]],
  cost_label='Arithmetic only;not dated realized costs',constraints=dict(long_only=True,equity_budget=.9,cash=.1,stock_cap=.1,gamma=10,l2=.02),
  covariance=dict(status='AVAILABLE' if cov is not None else 'NOT_ESTIMABLE',units='daily_decimal_return_squared',symbols=assets,matrix=cov),
  diagnostics=diagnostics or {},performance=performance(),genuine=False,executed=False))

class ResearchStrategies:
 def __init__(self,store):
  self.store=store;self.rank_public=store.validate_public(RANK);self.x_public=store.validate_public(X)
  self.pred=store.frame(RANK+'predictions.parquet');self.features=store.frame(RANK+'feature_label_panel.parquet')
  self.returns=store.frame(RANK+'screened_returns.parquet');self.cal=store.json(RANK+'calibration.json')
  self.states=store.json(RANK+'state_points.json');self.hdiag=store.json(RANK+'hmm_diagnostics.json')
  self.w=store.frame(RANK+'theoretical_weights.csv');self.diag=store.frame(RANK+'allocation_diagnostics.csv')
  with np.load(store.checked(RANK+'covariance_forecasts.npz'),allow_pickle=False) as z:self.covs={k:z[k].copy() for k in z.files}
  self.dates=sorted(k[:-8] for k in self.covs if k.endswith('_symbols'))
  self.xweights=store.frame(X+'theoretical_weights.csv');self.xdiag=store.frame(X+'allocation_diagnostics.csv')
  self.xpoints=store.frame(X+'filtered_research_points.csv');self.xpred=store.frame(X+'timestamped_predictions.parquet')
  if digest(store.checked(X+'timestamped_predictions.parquet'))!=store.json(X+'prediction_export_receipt.json')['sha256']:raise ValueError('RAMAX_EXPORT_HASH_CHANGED')
 def rank_rows(self,date):
  rows=self.pred[self.pred.decision.eq(date)&self.pred.model.eq('ridge')].copy()
  if rows.empty or not rows.information_through.lt(date).all():raise ValueError('RANK_DATE_LOOKAHEAD_OR_UNAVAILABLE')
  if not rows.fold.eq(int(date[:4])).all():raise ValueError('WRONG_RIDGE_FOLD')
  f=self.features[self.features.decision.eq(pd.Timestamp(date))].set_index('symbol').loc[rows.symbol]
  artifact=self.store.json(RANK+f'models/ridge_{date[:4]}.json')
  replay=replay_ridge(f[FEATURES].to_numpy(float),artifact)
  if not np.allclose(replay,rows.score.to_numpy(float),atol=1e-11,rtol=0):raise ValueError('FROZEN_RIDGE_REPLAY_DISAGREEMENT')
  rows=stable_ranks(rows[['symbol','score','information_through']].to_dict('records'))
  rows['rank']=np.arange(1,len(rows)+1);rows['selection_reason']=np.where(rows['rank']<=10,'Top10 archived Ridge score before future labels','Outside transparent Top10;may still receive optimizer weight')
  allsymbols=list(self.returns.columns);present=set(rows.symbol)
  rejected=[dict(symbol=s,reason='No archived past-eligible complete-score row on this date;not filled or inferred') for s in allsymbols if s not in present]
  return rows,rejected
 def hmm(self,date):
  point=next(p for p in self.states if p['decision']==date)
  if '2' not in point['states']:return dict(status='NOT_ESTIMABLE',reason='Stored conditional state support failed')
  d=next(d for d in self.hdiag if d['fold']==int(date[:4]) and d['states']==2)
  cut=point['information_through']
  actual_fit_end=str(self.returns.index[self.returns.index<=pd.Timestamp(d['training_end'])].max().date())
  if not d['training_end']<date:raise ValueError('HMM_PARAMETER_CUTOFF_LOOKAHEAD')
  p=validate_hmm(point['states']['2']['filtered'],cut,date,actual_fit_end)
  transition=np.asarray(d['transition']);q=p@transition
  if not np.allclose(q,point['states']['2']['next_session'],atol=1e-8):raise ValueError('HMM_TRANSITION_ALIGNMENT')
  hist=self.store.frame(RANK+f'hmm2_{date[:4]}_filtered.csv')
  timeline=hist[hist.information_through.gt(d['training_end'])&hist.information_through.le(cut)].copy()
  probs=timeline[['filtered_0','filtered_1']].to_numpy(float)
  if not np.isfinite(probs).all() or (probs<0).any() or not np.allclose(probs.sum(axis=1),1):raise ValueError('INVALID_HMM_TIMELINE')
  if not timeline.forecast_session.gt(timeline.information_through).all():raise ValueError('HMM_TIMELINE_ALIGNMENT')
  # Descriptive training-only moments, never inputs to a new historical decision.
  training=hist[hist.information_through.le(d['training_end'])].set_index(pd.to_datetime(hist[hist.information_through.le(d['training_end'])].information_through))
  market=self.returns.mean(axis=1).where(self.returns.count(axis=1)>=30).reindex(training.index)
  stats=[]
  for k in range(2):
   weight=training[f'filtered_{k}'].to_numpy(float);y=market.to_numpy(float);valid=np.isfinite(y);weight=weight[valid];y=y[valid]
   mean=float(weight@y/weight.sum());vol=float(np.sqrt(weight@((y-mean)**2)/weight.sum()))
   stats.append(dict(state=k,label=['Lower training variance','Higher training variance'][k],weighted_realized_training_return=mean,
    weighted_realized_training_volatility=vol,training_end=d['training_end'],classification='TRAINING_DESCRIPTIVE_NOT_FORECAST',state_mass=float(weight.sum())))
  return clean(dict(status='AVAILABLE',data_class=LABEL,states=2,information_through=cut,decision=date,fit_end=d['training_end'],last_training_observation=actual_fit_end,filtered=p,next_session=q,
   state_labels=['Lower training variance','Higher training variance'],features=['cross-sectional mean return','log rolling20 market volatility','cross-sectional dispersion'],
   uses_smoothing=False,timeline=timeline[['information_through','forecast_session','filtered_0','filtered_1','forecast_0','forecast_1']].tail(252).to_dict('records'),
   statistics=stats,training_feature_means=(np.asarray(d['means'])*np.asarray(d['scaler_scale'])+np.asarray(d['scaler_mean'])),
   overlay='S3 replaces the plain covariance with the archived within-state plus between-state-mean mixture;Ridge means remain identical to S2.',
   contribution_verdict='No statistically reliable incremental HMM improvement established;see stored corrected tests.'))
 def legacy_x(self,requested):
  dates=sorted(self.xweights.decision.unique());eligible=[d for d in dates if d<=requested]
  if not eligible:return dict(id='S4',name='RAMA-X combined',status='NOT_ESTIMABLE',evaluation_date=None,reason='No prior archived RAMA-X target for this requested date',performance=performance())
  date=eligible[-1];point=self.xpoints[self.xpoints.decision.eq(date)].iloc[0];results=[]
  for ident,model,name in [('S4','X4','RAMA-X combined'),('X_EW','B0','RAMA-X equal weight'),('X_MINVAR','B1','RAMA-X minimum variance'),('X_NO_HMM','B4','RAMA-X no-HMM control'),('X_CONVENTIONAL','B5','RAMA-X conventional reliability'),('X_NO_MVO','B6','RAMA-X no-MVO control'),('X_NO_TURNOVER','B7','RAMA-X no-turnover-penalty control')]:
   rows=self.xweights[self.xweights.decision.eq(date)&self.xweights.model.eq(model)].sort_values('symbol');diag=self.xdiag[self.xdiag.decision.eq(date)&self.xdiag.model.eq(model)&self.xdiag.status.eq('SUCCESS')]
   if rows.empty or len(diag)!=1:
    results.append(dict(id=ident,name=name,status='NOT_ESTIMABLE',reason='Archived optimizer did not emit a supported target',performance=performance()));continue
   if not rows.information_through.lt(date).all() or rows.information_through.nunique()!=1 or str(point.information_through)!=str(rows.information_through.iloc[0]):raise ValueError('RAMAX_DATE_ALIGNMENT')
   prevdates=sorted(self.xweights.loc[self.xweights.model.eq(model)&self.xweights.decision.lt(date),'decision'].unique())
   prev=self.xweights[self.xweights.decision.eq(prevdates[-1])&self.xweights.model.eq(model)].set_index('symbol').weight if prevdates else pd.Series(dtype=float)
   assets=sorted(set(rows.symbol)|set(prev.index));current=rows.set_index('symbol').weight.reindex(assets,fill_value=0).to_numpy(float);previous=prev.reindex(assets,fill_value=0).to_numpy(float)
   result=allocation_result(ident,name,date,str(rows.information_through.iloc[0]),assets,current,None,None,None,previous,origin='STORED_RAMA_X_TARGET',diagnostics=diag.iloc[0].to_dict())
   if not np.isclose(result['turnover'],diag.iloc[0].turnover,atol=1e-8):raise ValueError('RAMAX_TURNOVER_REPLAY')
   result.update(comparison_family='RAMAX_40_RESIDUAL_PANEL_STRIDE21',requested_rank_date=requested,source_model=model,
    date_note='Latest preceding archived RAMA-X target;NOT date-matched to Rank strategies',risk_daily=float(np.sqrt(diag.iloc[0].variance)),common_plain_risk_daily=None,
    turnover_basis='Replayed distance from previous successful archived target including disappeared holdings/cash;not drifted or executed turnover',
    covariance=missing('Full X4 conditional risk input matrix was not retained with this target;stored scalar variance is available'),
    expected_return=missing('Residual forecast exports are evaluation-selected and cannot be treated as complete raw-return optimizer inputs'),
    hmm=dict(filtered=[float(point.p0),float(point.p1)],hazard=float(point.hazard),entropy=float(point.entropy),
     overlay='Stored X4:calibrated HMM reliability shrinkage of residual experts and entropy uncertainty charge;not a bull/bear switch'),
    membership_evidence='Separate fixed40 survivor panel;retrospective vintage/action/identity limitations;no complete historical universe qualification')
   results.append(result)
  forecasts=self.xpred[self.xpred.decision.eq(date)&self.xpred.model.isin(['B2','B3','B4','X4'])][['symbol','model','expected_residual_return','information_through','target_session']]
  return dict(strategy=results[0],controls=results[1:],forecast_rows=clean(forecasts.to_dict('records')),
   forecast_scope='Stored evaluation-selected residual forecasts for display only;not complete pre-outcome admissions and never inputs to new optimization',
   comparable_to_rank_performance=False)
 def snapshot(self,date,strict=False):
  if date not in self.dates:raise ValueError('UNSUPPORTED_ARCHIVED_DECISION_DATE')
  if strict:return dict(date=date,status='NOT_ESTIMABLE',reason='Strict historical PIT source/master/action/unit availability gates remain blocked',strategies=[],performance=performance())
  ranks,rejected=self.rank_rows(date);assets=self.covs[date+'_symbols'].tolist();c=validate_covariance(self.covs[date+'_plain'])
  lookup=ranks.set_index('symbol');scores=lookup.loc[assets,'score'];cut=str(lookup.information_through.iloc[0]);year=int(date[:4])
  mapping=next(m for m in self.cal if m['fold']==year and m['model']=='ridge')
  if not mapping['calibration_end']<date or not mapping['training_end']<date:raise ValueError('CALIBRATION_LOOKAHEAD')
  mu=daily_mu(scores.rank(pct=True).to_numpy()-.5,mapping)
  se=np.full(len(assets),mapping['residual_sd_20']/20);cfg=Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1,max_turnover=.9,turnover_penalty=.0001)
  stored=self.w[self.w.decision.eq(date)&self.w.model.eq('B_ridge')].set_index('symbol')
  if set(stored.index)!=set(assets):raise ValueError('RANK_TARGET_UNIVERSE_MISMATCH')
  s1=allocation_result('S1','RAMA-Rank · Top10',date,cut,assets,stored.loc[assets,'weight'].to_numpy(),mu,c,c,origin='STORED_RIDGE_TOP10')
  strategies=[s1];controls=[]
  def solve(ident,name,cov,method,target):
   try:
    w,diag=allocate(mu,cov,se,np.zeros(len(assets)),np.ones(len(assets),bool),cfg,method=method)
    target.append(allocation_result(ident,name,date,cut,assets,w,mu,cov,c,diagnostics=diag))
   except ValueError as e:target.append(dict(id=ident,name=name,status='NOT_ESTIMABLE',reason=str(e),performance=performance()))
  solve('S2','RAMA-Rank + Markowitz',c,'regularized_mvo',strategies)
  if date+'_hmm2' in self.covs:solve('S3','HMM + Markowitz · same Ridge means',validate_covariance(self.covs[date+'_hmm2']),'regularized_mvo',strategies)
  else:strategies.append(dict(id='S3',name='HMM + Markowitz',status='NOT_ESTIMABLE',reason='Conditional covariance state support failed;no silent plain-covariance fallback',performance=performance()))
  solve('C_EW','Equal weight · same Rank universe',c,'equal_weight',controls)
  solve('C_MINVAR','Minimum variance · no HMM',c,'minimum_variance',controls)
  legacy=self.legacy_x(date);strategies.append(legacy['strategy'] if 'strategy' in legacy else legacy)
  ranks['risk_eligible']=ranks.symbol.isin(assets)
  s1selected={s for s,w in zip(assets,stored.loc[assets,'weight']) if w>1e-7}
  ranks['selection_reason']=[('Selected by S1 Top10 among the shared risk-qualified pool' if s in s1selected else 'Outside S1 Top10;still optimizer-eligible' if s in assets else 'Excluded from allocation:past risk-history/state matrix support') for s in ranks.symbol]
  ranks['strategy_explanations']=[{p['id']:('Nonzero feasible theoretical allocation' if any(w['symbol']==s and w['weight']>1e-7 for w in p.get('weights',[])) else p.get('reason','Zero allocation or outside the risk-qualified pool')) for p in strategies[:3]} for s in ranks.symbol]
  mus=dict(zip(assets,mu));ranks['calibrated_daily_active_mean']=ranks.symbol.map(mus)
  return clean(dict(date=date,status='EXPLORATORY_ONLY',data_class=LABEL,rank_rows=ranks.to_dict('records'),rejections=rejected,
   rank_risk_exclusions=[dict(symbol=s,reason='Excluded from stored risk matrix:past risk-history/state support;no future-label admission') for s in ranks.symbol if s not in assets],
   ridge_model_source=RANK+f'models/ridge_{year}.json',ridge_model_sha256=digest(self.store.checked(RANK+f'models/ridge_{year}.json')),
   calibration=mapping,calibration_warning='Score ranks are not returns;held-out slope may invert their ordering;20-session active mean/20 is a first-order daily conversion,not compounded return.',
   strategies=strategies,controls=controls,legacy_x=legacy,hmm=self.hmm(date),
   comparable_performance=False,comparison_note='S1-S3 share the Rank risk pool/date,means and constraints for allocation diagnostics;S4 uses its own archival residual-target family/date. No cross-family return leaderboard.',
   genuine=False,execution_enabled=False))
