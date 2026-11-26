"""RAMA-X retrospective B2/V1 study v1. No operational interfaces.

All reads resolve from this repository. New writes are exclusive and confined to
outputs/rama_x_exploratory_b2_v1/v1. Strict AX2 evidence is never promoted.
"""
import ast
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'outputs/rama_x_exploratory_b2_v1/v1'
SOURCE = ROOT/'research_data/rama_x_ax2_official_recovery/v1/source_recovery_fact_panel_27728.csv'
ACTION = ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet'


def check(ok,reason):
    if not ok: raise ValueError(reason)


def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()


def canonical(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def now(): return datetime.now(timezone.utc).isoformat()


def save(p,x):
    p=Path(p); check(p.resolve().is_relative_to(OUT),'OUTPUT_NAMESPACE')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f: json.dump(x,f,indent=2,allow_nan=False); f.write('\n')


def frame(p,d):
    p=Path(p); check(p.resolve().is_relative_to(OUT),'OUTPUT_NAMESPACE');check(not p.exists(),'IMMUTABLE_OUTPUT')
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.parquet': d.to_parquet(p)
    else: d.to_csv(p,index=False)


def pure_functions():
    """Reuse exact frozen numerical definitions without its strict-gate fit API."""
    ns=dict(np=np,pd=pd,spearmanr=spearmanr)
    sources={
        'research/rama_rank/core.py':['FEATURES','inputs','labels'],
        'research/rama_x_ax2/core.py':['volume_surprise'],
        'research/rama_x_ax1/research.py':['aligned','paired_ic','block_uncertainty'],
    }
    for path,names in sources.items():
        tree=ast.parse((ROOT/path).read_text()); nodes=[]
        for n in tree.body:
            if isinstance(n,ast.FunctionDef) and n.name in names:nodes.append(n)
            if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id in names for v in n.targets):nodes.append(n)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(ROOT/path),'exec'),ns)
    return ns


NUM = pure_functions()
FEATURES = NUM['FEATURES']


def config():
    c=read(OUT/'protocol_config.json');f=read(OUT/'protocol_freeze_receipt.json')
    check(digest(OUT/'protocol_config.json')==f['config_sha256'],'CONFIG_CHANGED_AFTER_FREEZE')
    check(digest(OUT/'EXPLORATORY_PROTOCOL.md')==f['protocol_sha256'],'PROTOCOL_CHANGED_AFTER_FREEZE')
    for path,h in c['input_sha256'].items():check(digest(ROOT/path)==h,'FROZEN_INPUT_CHANGED:'+path)
    return c


def validate_panel(d,c):
    check(len(d)==c['expected_rows'],'EXPECTED_ROWS')
    check(not d.duplicated(['symbol','session']).any(),'DUPLICATE_KEY')
    check(set(d.symbol)==set(c['pilot']),'FIXED_PILOT')
    check(set(d.series)=={'EQ'},'EQ_REQUIRED')
    sessions=pd.DatetimeIndex(sorted(pd.to_datetime(d.session).unique()))
    check(len(sessions)==c['expected_sessions'],'SESSION_COUNT')
    check(sessions.equals(pd.DatetimeIndex(c['permitted_sessions'])),'FROZEN_SESSION_SET')
    check(set(c['special_sessions'])<=set(d.session),'SPECIAL_SESSIONS_RETAINED')
    check(d.groupby('symbol').size().eq(len(sessions)).all(),'MISSING_CONTENT_POSITION')
    p=d[['open','high','low','close','volume']]
    check(np.isfinite(p).all().all() and p.gt(0).all().all(),'INVALID_BAR')
    check(d.low.le(d[['open','close']].min(axis=1)).all() and d.high.ge(d[['open','close']].max(axis=1)).all(),'OHLC_RANGE')
    check(d.volume.mod(1).eq(0).all(),'VOLUME_INTEGER')
    vwap=d.turnover/d.volume
    check((vwap>=d.low-.02).all() and (vwap<=d.high+.02).all(),'TURNOVER_VOLUME_UNIT_CONFLICT')
    recovery=import_recovery()
    check(d['isin'].map(recovery.isin_valid).all(),'ISIN_CHECKSUM')
    return sessions


def import_recovery():
    spec=importlib.util.spec_from_file_location('readonly_recovery',ROOT/'research/ax2_official_recovery/integrate.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def build_events(d):
    actions=pd.read_parquet(ACTION);actions=actions[actions.symbol.isin(d.symbol.unique())].copy()
    rows=[]
    split=pd.read_csv(ROOT/'outputs/rama_x_ax2_official_recovery/v2/split_identity_evidence.csv',keep_default_na=False)
    for a in actions.to_dict('records'):
        day=str(pd.Timestamp(a['ex_date']).date())
        check(day!='NaT','UNKNOWN_ACTION_DATE')
        t=a['type'];debenture='debenture' in a['raw_subject'].lower()
        knownsplit=split[(split.symbol==a['symbol'])&(split.ex_date==day)]
        factor=None
        if len(knownsplit):factor=float(knownsplit.iloc[0].shares_per_old)
        elif t=='bonus' and not debenture and pd.notna(a['ratio_num']) and pd.notna(a['ratio_den']):factor=1+float(a['ratio_num'])/float(a['ratio_den'])
        q=d[(d.symbol==a['symbol'])&(d.session==day)]
        rows.append(dict(symbol=a['symbol'],effective_session=day,event_type='debenture_distribution' if debenture else t,
            original_type=t,raw_subject=a['raw_subject'],source_action_isin=a['isin'],
            reported_quote_isin=q.iloc[0]['isin'] if len(q) else '',
            identity_matches=bool(len(q) and q.iloc[0]['isin']==a['isin']),
            action_source_sha256=a['source_sha256'],documented_share_factor=factor,
            factor_applied=False,primary_exclude=t not in ['dividend','agm'],
            scope='POSITIVE_RETROSPECTIVE_EVENT_NOT_COMPLETE_HISTORY',original_announcement_time=None,
            unit_policy='EXCLUDE_EFFECTIVE_AND_NEXT_INTERVAL; RESET_VOLUME_SPAN' if t not in ['dividend','agm'] else 'RAW_PRICE_RETURN; NO_CASH_OR_PRICE_ADJUSTMENT'))
    return pd.DataFrame(rows)


def masks(d,events,c,mode='structural'):
    sessions=pd.DatetimeIndex(sorted(pd.to_datetime(d.session).unique()))
    def pivot(f):return d.pivot(index='session',columns='symbol',values=f).set_axis(sessions).reindex(columns=c['pilot'])
    close=pivot('close');volume=pivot('volume');ident=pivot('isin');prev=pivot('prev_close')
    rawret=close.pct_change(fill_method=None)
    identity_break=ident.ne(ident.shift())&ident.shift().notna()
    mismatch=(prev-close.shift()).abs().gt(c['previous_close_tolerance'])&close.shift().notna()
    extreme=rawret.abs().gt(c['max_absolute_daily_return'])
    ev=pd.DataFrame(False,index=sessions,columns=c['pilot'])
    for e in events.to_dict('records'):
        if mode=='all_actions' or e['primary_exclude']:
            day=pd.Timestamp(e['effective_session'])
            if day in ev.index:ev.at[day,e['symbol']]=True
    trigger=ev|identity_break|mismatch|extreme
    excluded=trigger|trigger.shift(1,fill_value=False)
    # Ex-date unit changes can precede the raw reported ISIN change. Both mask.
    unit_ok=~excluded
    returns=rawret.where(~excluded)
    return dict(returns=returns,volume=volume,compatible=unit_ok,excluded=excluded,
        raw_returns=rawret,close=close,identity=ident,events=ev,unexplained_prevclose=mismatch)


def matrices(m,c,lag):
    r=m['returns'];x,eligible=NUM['inputs'](r,minimum=c['minimum_history'])
    eligible.iloc[:c['warmup_closes']]=False
    x={k:v.where(eligible).shift(lag-1) for k,v in x.items()}
    eligible=eligible.shift(lag-1,fill_value=False)
    vs=NUM['volume_surprise'](m['volume'],r,m['compatible']).shift(lag-1)
    # Both arms use the same past-only intersection, before outcome availability.
    shared=eligible&vs.notna()
    x={k:v.where(shared) for k,v in x.items()};vs=vs.where(shared)
    y,rank,end=NUM['labels'](r,shared)
    dates=r.index
    cutoff=pd.Series(dates,index=dates)+pd.Timedelta(hours=9)
    information=pd.Series(dates,index=dates).shift(lag)
    check((information.dropna()<cutoff.loc[information.notna()]).all(),'ASOF_GUARD')
    return dict(base=x,volume=vs.where(shared),eligible=shared,target=y,rank=rank,label_end=end,
        information_through=information,cutoff=cutoff)


def fold_masks(p,year):
    index=p['target'].index;assets=p['target'].columns
    dates=np.repeat(index.to_numpy(),len(assets));ends=np.repeat(p['label_end'].to_numpy(),len(assets))
    boundary=np.datetime64(f'{year-2}-01-01')
    train=np.isfinite(p['rank'].to_numpy().ravel())&p['eligible'].to_numpy().ravel()&(dates<boundary)&(ends<boundary)
    predict=np.repeat(index.year==year,len(assets))&p['eligible'].to_numpy().ravel()
    return train,predict,pd.DatetimeIndex(dates),pd.DatetimeIndex(ends)


def coverage(p,c):
    result=[]
    for year in c['evaluation_years']:
        train,predict,dates,ends=fold_masks(p,year)
        evaluable=p['target'].loc[p['target'].index.year==year].count(axis=1).ge(c['minimum_cross_section'])
        result.append(dict(year=year,training_dates=int(dates[train].nunique()),training_rows=int(train.sum()),
            maximum_training_label_end=str(ends[train].max().date()) if train.any() else None,
            training_boundary=f'{year-2}-01-01',past_eligible_predictions=int(predict.sum()),
            evaluable_dates=int(evaluable.sum()),scheduled_dates=len(evaluable)))
    passed=all(r['training_dates']>=c['minimum_training_dates'] and r['evaluable_dates']>=c['minimum_fold_evaluation_dates'] for r in result)
    passed &= sum(r['evaluable_dates'] for r in result)>=c['minimum_evaluation_dates']
    return dict(passed=bool(passed),folds=result,only_content_and_coverage_computed=True)


def prepare():
    c=config();d=pd.read_csv(SOURCE,keep_default_na=False);sessions=validate_panel(d,c)
    rec=import_recovery();archives=[]
    for a in read(OUT/'archive_refetch_receipt.json'):
        check(a['status']==200 and a['matches_staged'],'CURRENT_NSE_AUTHENTICATION')
        path=ROOT/'research_data/rama_x_ax2_official_recovery/v1/raw'/('cm'+pd.Timestamp(a['session']).strftime('%d%b%Y').upper()+'bhav.csv.zip')
        selected,meta=rec.archive(path.read_bytes(),a['session'],c['pilot'])
        for _,row in selected:
            q=d[(d.symbol==row['SYMBOL'])&(d.session==a['session'])].iloc[0]
            for src,dst in rec.FIELDS.items():check(float(row[src])==float(q[dst]),'OFFICIAL_ROW_MISMATCH')
            check(row['ISIN']==q['isin'],'OFFICIAL_ISIN_MISMATCH')
        archives.append(dict(session=a['session'],verified_pilot_rows=len(selected),sha256=digest(path),**meta))
    events=build_events(d);frame(OUT/'event_unit_mapping.csv',events)
    m=masks(d,events,c);p=matrices(m,c,c['primary_lag_sessions']);gate=coverage(p,c)
    # Retain every raw row, including excluded observations and unknown vintage.
    d['exploratory_source_basis']='AS_TRADED_RAW; RETROSPECTIVE_UNVERSIONED'
    d['historical_availability_status']='ASSUMED_LAG_SCENARIO_NOT_HISTORICAL_RELEASE_PROOF'
    d['strict_AX2_qualified']=False
    masklong=m['excluded'].stack().rename('primary_return_excluded').reset_index()
    masklong.columns=['date','symbol','primary_return_excluded'];masklong['session']=masklong.date.dt.strftime('%Y-%m-%d')
    d=d.merge(masklong[['session','symbol','primary_return_excluded']],on=['session','symbol'],validate='one_to_one')
    frame(OUT/'analytical_observations.parquet',d)
    for name,value in [('primary_return_inputs',m['returns']),('primary_past_eligibility',p['eligible']),('primary_outcomes20',p['target'])]:
        frame(OUT/(name+'.parquet'),value)
    manifest=dict(created_at_utc=now(),dataset_rows=len(d),sessions=len(sessions),symbols=len(c['pilot']),
        raw_valid_rows=len(d),primary_excluded_return_intervals=int(m['excluded'].sum().sum()),
        primary_valid_return_intervals=int(m['returns'].count().sum()),
        primary_eligible_feature_positions=int(p['eligible'].sum().sum()),
        primary_valid_outcome_positions=int(p['target'].count().sum()),
        strict_AX2_qualified_rows=0,complete_corporate_action_history=False,
        primary_coverage_gate=gate,official_archive_verification=archives,
        dataset_sha256=digest(OUT/'analytical_observations.parquet'),
        input_sha256=c['input_sha256'],primary_config_hash=canonical(c),
        source_authentication='Current NSE bytes refetched 2026-10-30; historical original vintage unknown',
        performance_calculated=False,model_fits=0)
    save(OUT/'qualified_dataset_manifest.json',manifest)
    print(json.dumps(manifest|dict(input_sha256='See manifest',official_archive_verification='8 archives,128 rows'),indent=2))


def fit_pair(p,c,year):
    train,predict,dates,ends=fold_masks(p,year)
    check(dates[train].nunique()>=c['minimum_training_dates'],'TRAIN_DATE_GATE')
    check(ends[train].max()<pd.Timestamp(f'{year-2}-01-01'),'PURGE_LABEL_BOUNDARY')
    base=np.column_stack([p['base'][k].to_numpy().ravel() for k in FEATURES])
    volume=p['volume'].to_numpy().ravel()
    check(np.isfinite(volume[train|predict]).all(),'VOLUME_MAY_NOT_BE_IMPUTED')
    y=p['rank'].to_numpy().ravel();pred={};artifacts=[]
    for arm,x in [('B2',base),('V1',np.column_stack([base,volume]))]:
        check(np.isfinite(x[train]).any(axis=0).all(),'ENTIRELY_MISSING_TRAIN_FEATURE')
        check(not np.isinf(x[train|predict]).any(),'INFINITE_FEATURE')
        model=make_pipeline(SimpleImputer(strategy='median',add_indicator=True),StandardScaler(),Ridge(alpha=c['ridge_alpha'],fit_intercept=True))
        model.fit(x[train],y[train])
        scores=np.full(len(y),np.nan);scores[predict]=model.predict(x[predict])
        pred[arm]=pd.DataFrame(scores.reshape(p['target'].shape),index=p['target'].index,columns=p['target'].columns)
        imp,scaler,ridge=model
        artifacts.append(dict(arm=arm,year=year,training_rows=int(train.sum()),training_dates=int(dates[train].nunique()),
            train_sample_sha256=hashlib.sha256(np.flatnonzero(train).tobytes()).hexdigest(),
            maximum_label_end=str(ends[train].max().date()),train_boundary=f'{year-2}-01-01',
            preprocessing_fit_scope='TRAINING_ROWS_ONLY',training_feature_means=np.nanmean(x[train],axis=0).tolist(),
            medians=imp.statistics_.tolist(),indicator_indices=imp.indicator_.features_.tolist(),
            scale_mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),coefficients=ridge.coef_.tolist(),intercept=float(ridge.intercept_)))
    check(artifacts[0]['train_sample_sha256']==artifacts[1]['train_sample_sha256'],'PAIR_TRAINING_MISMATCH')
    return pred,artifacts


def summarize(comparison,c):
    delta=comparison.delta_ic
    valid=delta.dropna();folds=[]
    for year,g in comparison.groupby(comparison.index.year):
        folds.append(dict(year=int(year),dates=int(g.delta_ic.count()),B2_IC=float(g.reference_ic.mean()),V1_IC=float(g.challenger_ic.mean()),delta_IC=float(g.delta_ic.mean())))
    if len(valid)>=126:
        uncertainty=NUM['block_uncertainty'](delta,repetitions=c['bootstrap_repetitions'],block=c['bootstrap_block_sessions'],seed=c['seed'])
    else:uncertainty=None
    stride=comparison.iloc[::c['horizon']].delta_ic.dropna()
    return dict(B2_IC=float(comparison.reference_ic.mean()),V1_IC=float(comparison.challenger_ic.mean()),
        paired_delta_IC=float(delta.mean()),uncertainty=uncertainty,scored_dates=int(len(valid)),scheduled_dates=len(comparison),
        prescheduled_nonoverlap_dates=int(len(stride)),nonoverlap_delta_IC=float(stride.mean()) if len(stride) else None,
        conservative_block_count_approx=float(len(valid)/c['bootstrap_block_sessions']),
        effective_sample_note='Scored dates /63 is a rough block-equivalent count, not independent observations. Nonoverlap observations may remain serially dependent.',folds=folds)


def portfolio_proxy(preds,target,c):
    rows=[];previous={arm:pd.Series(0.,index=target.columns) for arm in ('B2','V1')}
    for i in range(0,len(target),c['horizon']):
        day=target.index[i];weights={};costs={};valid=True
        for arm in previous:
            scores=preds[arm].loc[day].dropna().sort_values(kind='stable')
            w=pd.Series(0.,index=target.columns)
            if len(scores)>=c['minimum_cross_section']:
                w.loc[scores.index[:4]]=-.25;w.loc[scores.index[-4:]]=.25
            else:valid=False
            costs[arm]=float((w-previous[arm]).abs().sum());previous[arm]=w;weights[arm]=w
            if target.loc[day,w.ne(0)].isna().any():valid=False
        # Never replace a selected asset because its future outcome is missing.
        if not valid:continue
        row=dict(decision=str(day.date()))
        for arm,w in weights.items():
            spread=float((w*target.loc[day].fillna(0)).sum());row[arm+'_gross_spread']=spread;row[arm+'_turnover']=costs[arm]
            for bps in c['cost_one_way_bps']:row[f'{arm}_net_proxy_{bps}bps']=spread-costs[arm]*bps/10000
        rows.append(row)
    return pd.DataFrame(rows)


def run():
    c=config();gate=read(OUT/'qualified_dataset_manifest.json')
    check(gate['primary_coverage_gate']['passed'],'EXPLORATORY_COVERAGE_GATE_FAILED')
    check(digest(OUT/'analytical_observations.parquet')==gate['dataset_sha256'],'DERIVED_DATA_CHANGED')
    implementation=read(OUT/'implementation_freeze_receipt.json')
    for path,h in implementation['sha256'].items():check(digest(ROOT/path)==h,'IMPLEMENTATION_CHANGED')
    check(read(OUT/'test_receipt.json')['failed']==0,'TEST_GATE')
    save(OUT/'execution_start_receipt.json',dict(started_at_utc=now(),protocol_hash=canonical(c),
        dataset_manifest_sha256=digest(OUT/'qualified_dataset_manifest.json'),implementation_receipt_sha256=digest(OUT/'implementation_freeze_receipt.json'),
        strict_AX2_executed=False,scope=c['study_name']))
    d=pd.read_csv(SOURCE,keep_default_na=False);events=pd.read_csv(OUT/'event_unit_mapping.csv')
    results={};fits=0;primary=None;primarypred=None
    scenarios=[('primary',c['primary_lag_sessions'],'structural'),('lag1',1,'structural'),('lag5',5,'structural'),('all_actions_lag2',2,'all_actions')]
    for name,lag,mode in scenarios:
        m=masks(d,events,c,mode);p=matrices(m,c,lag);g=coverage(p,c)
        if not g['passed']:
            results[name]=dict(status='SENSITIVITY_COVERAGE_BLOCKED',coverage=g);continue
        preds={arm:pd.DataFrame(np.nan,index=p['target'].index,columns=p['target'].columns) for arm in ('B2','V1')};arts=[]
        for year in c['evaluation_years']:
            pair,art=fit_pair(p,c,year);fits+=2;arts.extend(art)
            for arm in preds:preds[arm].loc[preds[arm].index.year==year]=pair[arm].loc[pair[arm].index.year==year]
        evaluation=p['target'].index.year.isin(c['evaluation_years'])
        comp=NUM['paired_ic'](preds['B2'].loc[evaluation],preds['V1'].loc[evaluation],p['target'].loc[evaluation])
        stat=summarize(comp,c);results[name]=dict(status='EXECUTED',lag_sessions=lag,action_mode=mode,coverage=g,**stat)
        folder=OUT/name
        frame(folder/'datewise_paired_IC.csv',comp.reset_index());save(folder/'model_artifacts.json',arts)
        long=[]
        for arm,scores in preds.items():
            q=scores.loc[evaluation].stack().rename('score').reset_index();q.columns=['decision','symbol','score'];q['model']=arm
            q['information_through']=q.decision.map(p['information_through']);q['decision_cutoff']=q.decision+pd.Timedelta(hours=9)
            long.append(q)
        frame(folder/'predictions.parquet',pd.concat(long,ignore_index=True))
        if name=='primary':primary=comp;primarypred={a:preds[a].loc[evaluation] for a in preds};primarytarget=p['target'].loc[evaluation]
    check(primary is not None,'PRIMARY_NOT_EXECUTED')
    frame(OUT/'primary/monthly_paired_IC.csv',primary.groupby(primary.index.to_period('M')).agg(scored_dates=('delta_ic','count'),B2_IC=('reference_ic','mean'),V1_IC=('challenger_ic','mean'),delta_IC=('delta_ic','mean')).reset_index().astype({'decision':str}))
    proxy=portfolio_proxy(primarypred,primarytarget,c)
    if len(proxy):frame(OUT/'primary/portfolio_spread_cost_proxy.csv',proxy)
    # Predetermined price-only regime, using primary information lag, not future performance.
    raw=SOURCE;mm=masks(d,events,c);r=mm['returns'].mean(axis=1);reg=np.expm1(np.log1p(r).rolling(60,min_periods=60).sum()).shift(c['primary_lag_sessions'])
    regimes=[]
    for label,sel in [('positive_past_market60',reg>0),('nonpositive_past_market60',reg<=0)]:
        q=primary.loc[sel.reindex(primary.index,fill_value=False)];regimes.append(dict(regime=label,scored_dates=int(q.delta_ic.count()),delta_IC=float(q.delta_ic.mean()) if q.delta_ic.count()>=42 else None))
    save(OUT/'primary/regime_diagnostics.json',regimes)
    s=results['primary'];u=s['uncertainty'];positive=bool(u and u['CI95'][0]>0 and u['p_two_sided']<.05 and s['prescheduled_nonoverlap_dates']>=26 and sum(f['delta_IC']>0 for f in s['folds'])>=2)
    if s['paired_delta_IC']<=0:decision='EXPLORATORY_NULL_OR_NEGATIVE'
    elif positive:decision='EXPLORATORY_POSITIVE'
    else:decision='EXPLORATORY_INCONCLUSIVE'
    save(OUT/'results.json',dict(finished_at_utc=now(),decision=decision,primary=results['primary'],scenarios=results,
        market_model_fits=fits,model_searches=0,strict_AX2_trained=False,prospective_or_trading=False,
        portfolio_proxy_observations=len(proxy),cost_proxy_means={k:float(proxy[k].mean()) for k in proxy if k!='decision'} if len(proxy) else {},
        inference_scope='Survivor-selected retrospective price-return panel; unknown original vintage; assumed availability; not deployable alpha'))
    print(json.dumps(read(OUT/'results.json'),indent=2))


if __name__=='__main__':
    check(ROOT==Path('/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW'),'WRONG_REPOSITORY')
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='run':run()
    else:raise ValueError('prepare|run')
