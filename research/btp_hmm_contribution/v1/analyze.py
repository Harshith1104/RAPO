"""Independent descriptive audit of saved S2/S3 targets; no portfolio/model fit."""
import argparse,ast,csv,hashlib,json,math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from research.nse_direct_a35.numerics import target_weights

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/btp_hmm_markowitz_contribution/v1'
DEMO=ROOT/'outputs/btp_strategy_demo/v1'
RANK=ROOT/'outputs/b4_3/v2'
TOL=1e-7
def read(p):return json.loads(Path(p).read_bytes())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple,np.ndarray)):return [clean(v) for v in x]
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float) and not math.isfinite(x):return None
 return x
def canonical(x):return json.dumps(clean(x),sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def require(ok,reason):
 if not ok:raise ValueError(reason)
def covariance(c,n):
 c=np.asarray(c,float)
 require(c.shape==(n,n) and np.isfinite(c).all(),'COVARIANCE_DIMENSIONS_OR_NONFINITE')
 require(np.allclose(c,c.T,atol=1e-12,rtol=0),'ASYMMETRIC_COVARIANCE')
 require(np.linalg.eigvalsh(c).min()>=-1e-12,'NON_PSD_COVARIANCE')
 return c
def risk(w,c):return float(np.sqrt(max(0.,float(w@c@w))))
def entropy(p):
 p=np.asarray(p,float)
 require(p.shape==(2,) and np.isfinite(p).all() and (p>=0).all() and abs(p.sum()-1)<1e-8,'INVALID_HMM_PROBABILITIES')
 return float(-np.sum(p*np.log(p.clip(1e-300)))/np.log(2))
def summarize(x):
 a=np.asarray(x,float)
 return dict(n=len(a),mean=float(a.mean()),median=float(np.median(a)),sample_sd=float(a.std(ddof=1)) if len(a)>1 else None,
  minimum=float(a.min()),maximum=float(a.max()),q25=float(np.quantile(a,.25)),q75=float(np.quantile(a,.75))) if len(a) else dict(n=0,status='NOT_ESTIMABLE')
def binding(w,cash):
 return dict(lower_count=int((w<=TOL).sum()),upper_count=int((w>=.1-TOL).sum()),stock_budget=abs(w.sum()-.9)<TOL,
  cash_target=abs(cash-.1)<TOL,initial_max_turnover=abs(w.sum()-.9)<TOL,
  note='Initial turnover cap is redundant at fixed.9 equity from all-cash;not an executed trading limit')
def association(x,y):
 x,y=np.asarray(x,float),np.asarray(y,float)
 if len(x)<3 or np.ptp(x)==0 or np.ptp(y)==0:return dict(status='NOT_ESTIMABLE',reason='Insufficient or constant paired observations')
 return dict(n=len(x),pearson=float(np.corrcoef(x,y)[0,1]),spearman=float(spearmanr(x,y).statistic),
  inference='DESCRIPTIVE_ASSOCIATION_ONLY_NO_IID_P_VALUE_NO_CAUSAL_CLAIM')

def source_config():
 tree=ast.parse((ROOT/'research/btp_strategy_demo/v1/core.py').read_text())
 calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='Constraints']
 require(len(calls)==1,'AMBIGUOUS_DEMO_CONSTRAINT_SOURCE')
 cfg={k.arg:ast.literal_eval(k.value) for k in calls[0].keywords}
 require(cfg==dict(min_exposure=.9,max_exposure=.9,max_weight=.1,max_turnover=.9,turnover_penalty=.0001),'UNREVIEWED_DEMO_CONSTRAINTS')
 return cfg|dict(gamma=10.,l2=.02,previous='ALL_CASH',anchor_rule='Capped minimum variance of the covariance supplied to each solver')

class Source:
 def __init__(self):
  from paper_trading.strategy_demo_api import EvidenceReader
  self.bundle,self.manifest=EvidenceReader().read()
  self.returns=pd.read_parquet(RANK/'screened_returns.parquet')
  self.pred=pd.read_parquet(RANK/'predictions.parquet');self.cal=read(RANK/'calibration.json');self.params=read(RANK/'hmm_diagnostics.json')
  self.states=read(RANK/'state_points.json');self.splits=pd.read_csv(RANK/'walk_forward_splits.csv')
  self.filter={year:pd.read_csv(RANK/f'hmm2_{year}_filtered.csv').set_index('information_through',drop=False) for year in [2021,2022,2023]}
  with np.load(RANK/'covariance_forecasts.npz',allow_pickle=False) as z:self.covs={k:z[k].copy() for k in z.files}
  self.config=source_config()

def audit_pair(source,date,snapshot):
 """Return all paired diagnostics or one exact failure; never silently realign."""
 require(date==snapshot['date'],'SNAPSHOT_DATE_MISMATCH')
 p={p['id']:p for p in snapshot['strategies']};require('S2' in p and 'S3' in p,'S2_OR_S3_MISSING')
 s2,s3=p['S2'],p['S3']
 require(all(p['status']=='EXPLORATORY_ONLY' for p in [s2,s3]),'UNAVAILABLE_S2_OR_S3_TARGET')
 require(s2['evaluation_date']==s3['evaluation_date']==date,'DECISION_DATE_MISMATCH')
 require(s2['information_through']==s3['information_through'],'INFORMATION_CUTOFF_MISMATCH')
 cut=s2['information_through'];index=source.returns.index;pos=index.get_loc(pd.Timestamp(date))
 require(str(index[pos-1].date())==cut and cut<date,'NONCAUSAL_OR_WRONG_PREVIOUS_SESSION')
 assets=s2['universe'];n=len(assets)
 require(n>=15 and len(set(assets))==n and assets==s3['universe'],'UNIVERSE_OR_ORDER_MISMATCH')
 require(assets==source.covs[date+'_symbols'].tolist(),'ARCHIVED_COVARIANCE_ASSET_ORDER_MISMATCH')
 for p in [s2,s3]:
  require([r['symbol'] for r in p['weights']]==assets,'WEIGHT_STOCK_ORDER_MISMATCH')
  require(p['constraints']==s2['constraints'],'CONSTRAINT_OR_REGULARIZATION_MISMATCH')
  require(p['covariance']['symbols']==assets,'COVARIANCE_SYMBOL_ORDER_MISMATCH')
  require(p['origin']=='OFFLINE_NUMERICAL_PREVIEW' and p['genuine'] is False and p['executed'] is False,'UNREVIEWED_TARGET_ORIGIN')
 w2=np.asarray([r['weight'] for r in s2['weights']],float);w3=np.asarray([r['weight'] for r in s3['weights']],float)
 for p,w in [(s2,w2),(s3,w3)]:
  require(np.isfinite(w).all() and w.min()>=-1e-8 and w.max()<=.1+TOL,'INVALID_WEIGHTS_OR_CAP')
  require(abs(w.sum()-.9)<TOL and abs(w.sum()+p['cash_weight']-1)<TOL and abs(p['cash_weight']-.1)<TOL,'WEIGHT_CONSERVATION_OR_CASH_TARGET')
 C=covariance(s2['covariance']['matrix'],n);H=covariance(s3['covariance']['matrix'],n)
 require(np.allclose(C,source.covs[date+'_plain'],atol=1e-14,rtol=0),'WRONG_CONVENTIONAL_COVARIANCE')
 require(np.allclose(H,source.covs[date+'_hmm2'],atol=1e-14,rtol=0),'WRONG_HMM_COVARIANCE')
 # Independently rebuild the exact risk-admission set, without future labels.
 score=source.pred[source.pred.decision.eq(date)].pivot(index='symbol',columns='model',values='score')
 history=source.returns.iloc[:pos].tail(756)
 expected=[s for s in score.index if history[s].count()>=600]
 require(expected==assets,'PAST_RISK_ELIGIBILITY_MISMATCH')
 history=history[assets].dropna();require(len(history)>=126 and history.index.max()<pd.Timestamp(date),'INSUFFICIENT_OR_FUTURE_RISK_HISTORY')
 fold=int(date[:4]);cal=next(c for c in source.cal if c['fold']==fold and c['model']=='ridge')
 split=source.splits[source.splits.fold.eq(fold)].iloc[0]
 require(cal==snapshot['calibration'],'CALIBRATION_RECORD_MISMATCH')
 require(all(str(split[k])<date for k in ['training_label_last','validation_label_last','calibration_label_last']) and cal['calibration_end']<date,'FUTURE_TRAINING_OR_CALIBRATION_LABEL')
 require(cal['units']=='daily_decimal_active_price_return' and cal['horizon']==20,'EXPECTED_RETURN_UNIT_MISMATCH')
 ranks=score.loc[assets,'ridge'].rank(pct=True,method='average').to_numpy()-.5
 mu=np.clip(ranks*cal['slope_20']/20,-.002,.002)
 display=pd.DataFrame(snapshot['rank_rows']).set_index('symbol')
 require(np.allclose(mu,display.loc[assets,'calibrated_daily_active_mean'].to_numpy(float),atol=1e-14,rtol=0),'RIDGE_MEAN_VECTOR_MISMATCH')
 for p,w in [(s2,w2),(s3,w3)]:
  require(abs(float(mu@w)-p['expected_daily_active_return'])<1e-14,'PORTFOLIO_EXPECTED_MEAN_MISMATCH')
 # Model metadata and archived forward-filtered point; no fit/smoothing call.
 param=next(d for d in source.params if d['fold']==fold and d['states']==2)
 actual_training_end=source.returns.index[source.returns.index<=pd.Timestamp(param['training_end'])].max()
 require(param['uses_smoothing'] is False and actual_training_end<=pd.Timestamp(cut) and param['training_end']<date,'HMM_TRAINING_OR_SMOOTHING_LOOKAHEAD')
 record=source.filter[fold].loc[cut];filtered=record[['filtered_0','filtered_1']].to_numpy(float);ent=entropy(filtered)
 require(record['forecast_session']==date and record['information_through']==cut,'HMM_PROBABILITY_DATE_MISMATCH')
 transition=np.asarray(param['transition']);require(np.isfinite(transition).all() and (transition>=0).all() and np.allclose(transition.sum(axis=1),1),'INVALID_HMM_TRANSITION')
 q=filtered@transition;entropy(q)
 require(np.allclose(q,record[['forecast_0','forecast_1']].to_numpy(float),atol=1e-12),'HMM_TRANSITION_FORECAST_MISMATCH')
 point=next(x for x in source.states if x['decision']==date)['states']['2']
 require(np.allclose(filtered,snapshot['hmm']['filtered'],atol=1e-12) and np.allclose(q,point['next_session'],atol=1e-12),'HMM_SNAPSHOT_PROBABILITY_MISMATCH')
 # Independently reconstruct conditional covariances from past returns and
 # existing filtered probabilities; this is arithmetic,not HMM estimation.
 probs=source.filter[fold].loc[history.index.strftime('%Y-%m-%d'),['filtered_0','filtered_1']].to_numpy(float)
 require(np.isfinite(probs).all() and (probs>=0).all() and np.allclose(probs.sum(axis=1),1),'INVALID_PAST_STATE_PROBABILITIES')
 a=history.to_numpy(float);means=[];cs=[];masses=[]
 for weight in probs.T:
  mass=weight.sum();effective=mass*mass/(weight@weight)
  require(min(mass,effective)>=50,'INSUFFICIENT_CONDITIONAL_STATE_SUPPORT')
  mean=weight@a/mass;z=a-mean;state=(z*weight[:,None]).T@z/mass
  means.append(mean);cs.append((mass*state+126*C)/(mass+126));masses.append(float(mass))
 mean=q@np.asarray(means);reconstructed=sum(qk*(ck+np.outer(mk-mean,mk-mean)) for qk,ck,mk in zip(q,cs,means))
 require(np.allclose(reconstructed,H,atol=1e-12,rtol=1e-8),'HMM_COVARIANCE_RECONSTRUCTION_MISMATCH')
 # Objective references depend on covariance in the original solver.
 anchors=[];regularized=[]
 for p,c in [(s2,C),(s3,H)]:
  ridge=float(p['diagnostics']['ridge']);require(ridge>=0,'INVALID_NUMERICAL_RIDGE')
  c=c+np.eye(n)*ridge;regularized.append(c)
  anchors.append(target_weights(np.zeros(n),c,'minimum_variance',budget=.9,max_weight=.1)[0])
 def utility(w,c,anchor):return float(mu@w-10*w@c@w-.02*np.sum((w-anchor)**2)-.0001*.9)
 controls={c['id']:c for c in snapshot['controls']}
 require({'C_EW','C_MINVAR'}.issubset(controls),'MISSING_COMPARABLE_BASELINE')
 baseline=[]
 for ident,c in controls.items():
  require(c['universe']==assets and [x['symbol'] for x in c['weights']]==assets and c['evaluation_date']==date,'CONTROL_PAIRING_MISMATCH')
  w=np.asarray([x['weight'] for x in c['weights']],float)
  require(np.isfinite(w).all() and w.min()>=-1e-8 and w.max()<=.1+TOL and abs(w.sum()+c['cash_weight']-1)<TOL,'CONTROL_WEIGHT_VIOLATION')
  if ident=='C_MINVAR':require(np.allclose(w,anchors[0],atol=1e-7),'MINIMUM_VARIANCE_ANCHOR_MISMATCH')
  baseline.append(dict(date=date,control=ident,plain_risk=risk(w,C),hmm_risk=risk(w,H),expected_daily_active_return=float(mu@w),
   effective_holdings=float(.9**2/(w@w)),s3_minus_control_plain_bp=(risk(w3,C)-risk(w,C))*10000,s3_minus_control_hmm_bp=(risk(w3,H)-risk(w,H))*10000))
 for p,w in [(s2,w2),(s3,w3)]:
  require(abs(risk(w,C)-p['common_plain_risk_daily'])<1e-12,'SAVED_COMMON_RISK_MISMATCH')
 delta=w3-w2;L1=float(abs(delta).sum());positive2=set(np.flatnonzero(w2>TOL));positive3=set(np.flatnonzero(w3>TOL))
 top=lambda w:set(sorted(range(n),key=lambda i:(-w[i],assets[i]))[:5])
 maxid=max(range(n),key=lambda i:(abs(delta[i]),-i));diffplain=risk(w3,C)-risk(w2,C);diffhmm=risk(w3,H)-risk(w2,H)
 row=dict(date=date,status='VALID_ARCHIVED_COMPUTATIONAL_PAIR',scope='HISTORICAL_EXPLORATORY',assets=n,information_through=cut,
  actual_training_observation_end=str(actual_training_end.date()),hmm_parameter_cutoff=param['training_end'],risk_history_rows=len(history),
  strict_historical_PIT_qualified=False,strict_PIT_reason='Original release/version,complete membership/action/identity/unit availability unqualified',
  l1_weight_distance=L1,half_l1_hypothetical_one_way=L1/2,one_way_reallocation_pct_capital=L1*50,
  holdings2=len(positive2),holdings3=len(positive3),different_positive_holdings=len(positive2^positive3),overlap=len(positive2&positive3),
  jaccard=len(positive2&positive3)/len(positive2|positive3),top5_overlap=len(top(w2)&top(w3)),largest_change_stock=assets[maxid],largest_change_pp=float(abs(delta[maxid])*100),
  max_stock_weight2=float(w2.max()),max_stock_weight3=float(w3.max()),cash2=s2['cash_weight'],cash3=s3['cash_weight'],
  hhi2=float(np.sum((w2/.9)**2)),hhi3=float(np.sum((w3/.9)**2)),effective_holdings2=float(.81/(w2@w2)),effective_holdings3=float(.81/(w3@w3)),
  plain_risk2=risk(w2,C),plain_risk3=risk(w3,C),plain_risk_delta_bp=diffplain*10000,plain_risk_delta_percent_of_s2=diffplain/risk(w2,C)*100,
  hmm_risk2=risk(w2,H),hmm_risk3=risk(w3,H),hmm_risk_delta_bp=diffhmm*10000,hmm_risk_delta_percent_of_s2=diffhmm/risk(w2,H)*100,
  expected_daily_active_return2=float(mu@w2),expected_daily_active_return3=float(mu@w3),expected_daily_active_return_delta_bp=float(mu@delta)*10000,
  common_plain_objective2=utility(w2,regularized[0],anchors[0]),common_plain_objective3=utility(w3,regularized[0],anchors[0]),
  common_hmm_objective2=utility(w2,regularized[1],anchors[1]),common_hmm_objective3=utility(w3,regularized[1],anchors[1]),
  anchor_l1_distance=float(abs(anchors[1]-anchors[0]).sum()),anchor_is_shared=False,
  filtered_lower_probability=float(filtered[0]),filtered_higher_probability=float(filtered[1]),filtered_normalized_entropy=ent,
  next_lower_probability=float(q[0]),next_higher_probability=float(q[1]),
  covariance_relative_frobenius=float(np.linalg.norm(H-C,'fro')/np.linalg.norm(C,'fro')),
  binding_lower2=binding(w2,s2['cash_weight'])['lower_count'],binding_lower3=binding(w3,s3['cash_weight'])['lower_count'],
  binding_upper2=binding(w2,s2['cash_weight'])['upper_count'],binding_upper3=binding(w3,s3['cash_weight'])['upper_count'],
  binding_lower_stocks2='|'.join(s for s,w in zip(assets,w2) if w<=TOL),binding_lower_stocks3='|'.join(s for s,w in zip(assets,w3) if w<=TOL),
  binding_upper_stocks2='|'.join(s for s,w in zip(assets,w2) if w>=.1-TOL),binding_upper_stocks3='|'.join(s for s,w in zip(assets,w3) if w>=.1-TOL),
  stock_budget_and_cash_binding=True,initial_turnover_cap_binding=True,
  hypothetical_capital_INR=1000000,one_way_notional_INR=L1/2*1000000,gross_buy_sell_notional_INR=L1*1000000,
  independent_risk_status='NOT_ESTIMABLE',realized_risk_reduction='NOT_ESTIMABLE',predictive_trading_improvement='NOT_ESTABLISHED')
 for bps in [10,25,50]:row[f'illustrative_cost_{bps}bps_capital_bp']=L1*bps;row[f'illustrative_cost_{bps}bps_INR']=L1*bps/10000*1000000
 stocks=[dict(date=date,symbol=s,weight_s2=float(w2[i]),weight_s3=float(w3[i]),delta_percentage_points=float(delta[i])*100,
  positive_s2=bool(i in positive2),positive_s3=bool(i in positive3),addition=bool(i not in positive2 and i in positive3),removal=bool(i in positive2 and i not in positive3),
  identical_Ridge_daily_active_mean=float(mu[i]),reference_anchor2=float(anchors[0][i]),reference_anchor3=float(anchors[1][i])) for i,s in enumerate(assets)]
 inputs=dict(date=date,assets=assets,mu_s2=mu.tolist(),mu_s3=mu.tolist(),mean_vector_sha256=sha(dict(assets=assets,mu=mu)),
  conventional_covariance_sha256=sha(C),HMM_covariance_sha256=sha(H),cutoff=cut,conditional_state_masses=masses,
  common_constraints=source.config,reference_anchor_note='Same rule and coefficient,different covariance-derived anchor vectors;not a pure covariance-term-only ablation',
  probability_class='FILTERED_NOT_SMOOTHED',historical_publication_availability='UNQUALIFIED')
 return clean(row),stocks,baseline,inputs

def calculate(source):
 dates=source.bundle['dates'];require(len(dates)==33 and len(set(dates))==33,'EXPECTED_EXACT33_DATES')
 rows=[];stocks=[];baselines=[];inputs=[]
 for date in dates:
  try:
   row,s,b,i=audit_pair(source,date,source.bundle['snapshots'][date]);rows.append(row);stocks+=s;baselines+=b;inputs.append(i)
  except (ValueError,KeyError,IndexError,TypeError,np.linalg.LinAlgError) as ex:rows.append(dict(date=date,status='INVALID_PAIR',reason=str(ex),scope='EXCLUDED_FROM_PAIRED_NUMERICAL_CONCLUSIONS'))
 valid=[r for r in rows if r['status']=='VALID_ARCHIVED_COMPUTATIONAL_PAIR'];frame=pd.DataFrame(valid)
 require(len(valid)>0,'NO_VALID_ARCHIVED_PAIRS')
 measures=['l1_weight_distance','half_l1_hypothetical_one_way','plain_risk_delta_bp','hmm_risk_delta_bp','jaccard','top5_overlap',
  'expected_daily_active_return_delta_bp','anchor_l1_distance','covariance_relative_frobenius','filtered_normalized_entropy']
 summary=dict(schema='HMM_CONTRIBUTION_DESCRIPTIVE_V1',archived_dates=33,valid_archived_computational_pairs=len(valid),
  invalid_pairs=[r for r in rows if r['status']=='INVALID_PAIR'],date_range=[dates[0],dates[-1]],strict_historical_PIT_qualified_pairs=0,
  fixed_reference_pure_covariance_term_pairs=int(sum(r['anchor_l1_distance']<1e-10 for r in valid)),
  source_label='HISTORICAL_EXPLORATORY_NO_NEW_FITS',new_HMM_fits=0,new_Ridge_fits=0,new_trading_signals=0,
  metrics={key:summarize(frame[key]) for key in measures},
  fraction_lower_plain=float((frame.plain_risk_delta_bp<-1e-8).mean()),fraction_lower_hmm=float((frame.hmm_risk_delta_bp<-1e-8).mean()),
  changed_allocation_dates=int((frame.l1_weight_distance>1e-7).sum()),
  concentration=dict(hhi3_minus_hhi2=summarize(frame.hhi3-frame.hhi2),effective_holdings3_minus2=summarize(frame.effective_holdings3-frame.effective_holdings2)),
  binding_frequencies={k:int((frame[k]>0).sum()) for k in ['binding_lower2','binding_lower3','binding_upper2','binding_upper3','stock_budget_and_cash_binding','initial_turnover_cap_binding']},
  largest_three=frame.nlargest(3,'l1_weight_distance')[['date','l1_weight_distance']].to_dict('records'),
  smallest_three=frame.nsmallest(3,'l1_weight_distance')[['date','l1_weight_distance']].to_dict('records'),
  illustrative_costs={str(bps):summarize(frame[f'illustrative_cost_{bps}bps_capital_bp']) for bps in [10,25,50]},
  states=dict(filtered_low_gt95=int((frame.filtered_lower_probability>.95).sum()),filtered_high_gt95=int((frame.filtered_higher_probability>.95).sum()),
   filtered_low_gt99=int((frame.filtered_lower_probability>.99).sum()),filtered_high_gt99=int((frame.filtered_higher_probability>.99).sum()),
   high_probability_range=[float(frame.filtered_higher_probability.min()),float(frame.filtered_higher_probability.max())],
   dominant_lower_dates=int((frame.filtered_lower_probability>=.5).sum()),dominant_higher_dates=int((frame.filtered_higher_probability>.5).sum()),
   implication='Confidence is not classification accuracy;monthly samples and separate yearly parameters do not measure daily dwell times'),
  associations={f'{x}_vs_{y}':association(frame[x],frame[y]) for x in ['filtered_higher_probability','filtered_normalized_entropy','covariance_relative_frobenius'] for y in ['l1_weight_distance','plain_risk_delta_bp']},
  independent_risk=dict(status='NOT_ESTIMABLE',reason='No independently sourced,held-out admissible risk estimate for these paired holdings;stored volatility covariance derives from the same data/plain estimate'),
  independent_realized_risk_reduction='NOT_ESTIMABLE',proven_predictive_or_trading_improvement='NOT_ESTABLISHED',
  returns_cost_economic_interpretation='Allocation distance is material;one-off illustrative costs are not realized costs and fixed daily active means do not establish a net economic holding-period gain',
  dependence='33 monthly decisions may be dependent and span changing fit parameters/universes;no IID significance or outperformance inference',
  prior_HMM_tests=[t for t in read(RANK/'hypothesis_tests.json') if t['hypothesis'].startswith('hmm')])
 bf=pd.DataFrame(baselines)
 summary['baseline_comparisons']={key:dict(n=len(g),mean_s3_minus_control_plain_bp=float(g.s3_minus_control_plain_bp.mean()),
  mean_s3_minus_control_hmm_bp=float(g.s3_minus_control_hmm_bp.mean()),fraction_s3_lower_plain=float((g.s3_minus_control_plain_bp<0).mean()),fraction_s3_lower_hmm=float((g.s3_minus_control_hmm_bp<0).mean())) for key,g in bf.groupby('control')}
 summary['one_session_model_gain_exceeds_illustrative_cost10bp_dates']=int((frame.expected_daily_active_return_delta_bp>frame.illustrative_cost_10bps_capital_bp).sum())
 sf=pd.DataFrame(stocks)
 additions=sf.groupby('symbol').addition.sum();removals=sf.groupby('symbol').removal.sum()
 summary['top_additions']=additions[additions.gt(0)].sort_values(ascending=False).head(10).to_dict()
 summary['top_removals']=removals[removals.gt(0)].sort_values(ascending=False).head(10).to_dict()
 summary['year_associations']={str(year):dict(n=len(g),high_probability_vs_distance=association(g.filtered_higher_probability,g.l1_weight_distance),entropy_vs_distance=association(g.filtered_normalized_entropy,g.l1_weight_distance)) for year,g in frame.groupby(frame.date.str[:4])}
 summary['verdict']='ALLOCATION_CHANGE_ESTABLISHED_MODEL_RISK_TRADEOFF_NO_INDEPENDENT_BENEFIT_ESTABLISHED'
 return clean(dict(per_date=rows,stock_differences=stocks,controls=baselines,common_inputs=inputs,summary=summary))

def outputs(result):
 tables={'PER_DATE_COMPARISON.csv':result['per_date'],'ALLOCATION_DIFFERENCES.csv':result['stock_differences'],'CONTROL_COMPARISONS.csv':result['controls'],
  'HMM_STATE_DIAGNOSTICS.csv':[{k:r.get(k) for k in ['date','status','filtered_lower_probability','filtered_higher_probability','filtered_normalized_entropy','next_lower_probability','next_higher_probability','covariance_relative_frobenius','l1_weight_distance','plain_risk_delta_bp']} for r in result['per_date']]}
 data={'SUMMARY_METRICS.json':result['summary'],'PAIRED_INPUTS.json':result['common_inputs'],'analysis_payload.json':result}
 encoded={name:json.dumps(clean(value),sort_keys=True,indent=2,allow_nan=False)+'\n' for name,value in data.items()}
 import io
 for name,rows in tables.items():
  keys={k for row in rows for k in row};preferred=[k for k in ['date','status','symbol','control'] if k in keys]
  stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=preferred+sorted(keys-set(preferred)));writer.writeheader();writer.writerows(rows);encoded[name]=stream.getvalue()
 return encoded
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--verify-reproducibility',action='store_true');args=ap.parse_args()
 source=Source();result=calculate(source);encoded=outputs(result)
 if args.verify_reproducibility:
  require(all((OUT/name).read_text(newline='')==body for name,body in encoded.items()),'DETERMINISTIC_ANALYSIS_MISMATCH')
 else:
  for name,body in encoded.items():
   with (OUT/name).open('x',newline='') as f:f.write(body)
 print(canonical(dict(archived=33,valid=result['summary']['valid_archived_computational_pairs'],strict_PIT=0,
  l1=result['summary']['metrics']['l1_weight_distance'],plain_bp=result['summary']['metrics']['plain_risk_delta_bp'],hmm_bp=result['summary']['metrics']['hmm_risk_delta_bp'])))
if __name__=='__main__':main()
