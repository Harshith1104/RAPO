"""Frozen inference, append-only commitments and delayed analytical labels only."""
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr,rankdata
from .ledger import instant,sha
from .data import DataChain,calendar

class ResearchService:
    def __init__(self,ledger):self.ledger=ledger;self.data=DataChain(ledger)
    def freeze(self,manifest):
        if manifest.get('horizon')!=20 or manifest.get('minimum_stocks')!=15 or manifest.get('minimum_history')!=126 or not manifest.get('artifact') or not manifest.get('code_hashes'):
            raise ValueError('unsupported frozen protocol')
        if manifest.get('price_basis')!='UNADJUSTED_CONSISTENT_PRICE_RETURN':raise ValueError('return basis mismatch')
        if manifest['feature_names']!=__import__('research.rama_rank.core',fromlist=['FEATURES']).FEATURES:raise ValueError('feature schema mismatch')
        self.ledger.append('MODE','OFF_BEFORE_FREEZE:'+sha(manifest),dict(mode='OFF',reason='new experiment requires explicit opt-in'))
        return self.ledger.append('FREEZE','FREEZE:'+sha(manifest),manifest)
    def mode(self,mode,*,operator=False):
        if mode not in ('OFF','DRY_RUN','PASSIVE'):raise ValueError('invalid mode')
        if mode=='DRY_RUN' and not self.ledger.test:raise ValueError('fixtures need separate ledger')
        if mode=='PASSIVE' and (self.ledger.test or not operator or not self.data.latest('FREEZE')):raise ValueError('explicit operator opt-in/freeze required')
        if mode=='PASSIVE':
            f=self.data.latest('FREEZE')['payload'];cal=self.data.latest('CALENDAR')
            sessions=calendar(cal['payload']) if cal else {}
            future=[d for d,r in sessions.items() if instant(r['start'])>instant(self.ledger.now())]
            if not future:raise ValueError('NO_QUALIFIED_NEXT_SESSION')
            self.features(f,future[0])
            if list(sessions).index(future[0])+19>=len(sessions):raise ValueError('OUTCOME_CALENDAR_NOT_YET_QUALIFIED')
            from pathlib import Path
            from research.nse_data_recovery.controls import digest
            if any(digest(Path(p))!=h for p,h in f['code_hashes'].items()) or sha(f['artifact'])!=f['artifact_hash']:raise ValueError('FROZEN_HASH_CHANGED')
        return self.ledger.append('MODE','MODE:'+instant(self.ledger.now()).isoformat()+':'+mode,dict(mode=mode))
    def state(self):
        e=self.data.latest('MODE');return e['payload']['mode'] if e else 'OFF'
    def features(self,freeze,signal_session):
        from research.rama_rank.core import inputs
        now=instant(self.ledger.now());cal=self.data.latest('CALENDAR',as_of=now)
        if not cal:raise ValueError('CALENDAR_MISSING')
        sessions=calendar(cal['payload']);dates=list(sessions)
        if signal_session not in sessions or dates.index(signal_session)<1:raise ValueError('SIGNAL_SESSION_UNSUPPORTED')
        at=dates.index(signal_session);cut=dates[at-1]
        if now>=instant(sessions[signal_session]['start']):raise ValueError('SIGNAL_WINDOW_ALREADY_OPEN_NO_BACKFILL')
        if instant(sessions[cut]['end'])>=now or (now-instant(sessions[cut]['end'])).total_seconds()>7*86400:raise ValueError('CUTOFF_NOT_COMPLETED_OR_STALE')
        if at<128:raise ValueError('INSUFFICIENT_CALENDAR_LOOKBACK')
        history=dates[max(0,at-190):at];last_events={};all_events=self.ledger.events()
        for e in all_events:
            if e['kind']=='BAR' and e['payload']['session_date'] in history:last_events[(e['payload']['instrument_key'],e['payload']['session_date'])]=e
        prices={};used=[];evidence=[];excluded=[]
        for symbol,key in freeze['universe'].items():
            reasons,identity,action=self.data.scoped(key,history[0],cut,now)
            series=[];refs=[]
            for d in history:
                e=last_events.get((key,d));ok=e is not None and e['payload']['completion_status']=='STABLE_COMPLETED' and instant(e['created_at'])<now
                series.append(e['payload']['close'] if ok else np.nan)
                if ok:refs.append(e)
            if np.isfinite(series).sum()<127:reasons.append('INSUFFICIENT_QUALIFIED_LOOKBACK')
            if reasons:excluded.append(dict(symbol=symbol,reasons=reasons));continue
            returns=pd.Series(series,index=pd.to_datetime(history)).pct_change(fill_method=None)
            if returns.abs().gt(.30).any():excluded.append(dict(symbol=symbol,reasons=['UNIT_DISCONTINUITY_OR_UNSUPPORTED_RETURN']));continue
            prices[symbol]=series;used+=refs;evidence+=[identity,action]
        if len(prices)<15:raise ValueError('TOO_FEW_ELIGIBLE_STOCKS:'+str(len(prices)))
        closes=pd.DataFrame(prices,index=pd.to_datetime(history));r=closes.pct_change(fill_method=None)
        # Add an empty next-session slot: production inputs shifts completed features once.
        r=r.reindex(r.index.append(pd.DatetimeIndex([signal_session])))
        x,eligible=inputs(r);names=freeze['feature_names'];assets=[s for s in closes if bool(eligible.loc[signal_session,s])]
        if len(assets)<15:raise ValueError('TOO_FEW_FEATURE_ELIGIBLE_STOCKS')
        matrix=np.array([[x[n].loc[signal_session,s] for n in names] for s in assets])
        if not np.isfinite(matrix).all():raise ValueError('MISSING_OR_NONFINITE_CURRENT_FEATURE')
        allrefs=used+evidence+[cal]
        available=max(instant(e['created_at']) for e in allrefs)
        if available>=now:raise ValueError('FEATURE_NOT_AVAILABLE_BEFORE_PREDICTION')
        return dict(assets=assets,matrix=matrix,excluded=excluded,input_event_hashes=sorted(set(e['record_hash'] for e in allrefs)),
                    feature_cutoff=cut,feature_availability_at=available.isoformat(),calendar=sessions,dates=dates)
    def predict(self,signal_session):
        from pathlib import Path
        from research.nse_data_recovery.controls import digest
        frozen=self.data.latest('FREEZE')
        if not frozen:raise ValueError('MODEL_NOT_FROZEN')
        f=frozen['payload'];now=instant(self.ledger.now())
        if now<=instant(frozen['created_at']):raise ValueError('PREDICTION_MUST_FOLLOW_FREEZE')
        if self.state() not in ('DRY_RUN' if self.ledger.test else 'PASSIVE',):raise ValueError('RECORDING_OFF')
        for path,h in f['code_hashes'].items():
            if digest(Path(path))!=h:raise ValueError('PROCESSING_CODE_CHANGED')
        if sha(f['artifact'])!=f['artifact_hash']:raise ValueError('MODEL_HASH_MISMATCH')
        key='PREDICTION:'+frozen['record_hash']+':'+signal_session+':'+sha(f['universe'])
        old=next((e for e in self.ledger.events() if e['event_key']==key),None)
        if old:return old
        snapshot=self.ledger.events()[-1]['record_hash']
        features=self.features(f,signal_session);dates=features['dates'];at=dates.index(signal_session)
        if at+19>=len(dates):raise ValueError('OUTCOME_CALENDAR_NOT_YET_QUALIFIED')
        a=f['artifact'];matrix=features['matrix'];flags=np.array(a['indicator_indices'],int);med=np.array(a['imputation'])
        z=np.c_[np.where(np.isnan(matrix),med,matrix),np.isnan(matrix)[:,flags]]
        ridge=((z-a['scale_mean'])/a['scale'])@np.array(a['coef'])+a['intercept']
        if not np.isfinite(ridge).all():raise ValueError('INVALID_FORECAST')
        momentum=matrix[:,f['feature_names'].index('momentum20')]
        if not np.isfinite(momentum).all():raise ValueError('MISSING_MOMENTUM')
        scores={s:dict(ridge=float(v),momentum=float(m)) for s,v,m in zip(features['assets'],ridge,momentum)}
        data=dict(experiment_id=frozen['record_hash'],model_hash=f['artifact_hash'],universe_hash=sha(f['universe']),signal_session=signal_session,
            feature_cutoff=features['feature_cutoff'],feature_availability_at=features['feature_availability_at'],generation_at=now.isoformat(),
            feature_input_hash=sha(dict(matrix=matrix.tolist(),assets=features['assets'])),input_event_hashes=features['input_event_hashes'],
            scores=scores,excluded=features['excluded'],horizon=20,outcome_sessions=dates[at:at+20],anchor_session=features['feature_cutoff'],
            outcome_definition='20 consecutive qualified session close price returns; not total returns or fills',synthetic=self.ledger.test)
        # Keep anchor/source revisions in the commitment rather than reading mutable latest state later.
        data['anchor_bars']={s:next(e['payload']|dict(event_hash=e['record_hash']) for e in reversed(self.ledger.events()) if e['kind']=='BAR' and e['payload']['instrument_key']==f['universe'][s] and e['payload']['session_date']==data['anchor_session']) for s in scores}
        return self.ledger.append('PREDICTION',key,data,expected_head=snapshot,reuse_existing=True)
    def attempt(self,signal_session):
        try:return self.predict(signal_session)
        except ValueError as exc:
            # Messages are our finite local validation reasons, never upstream exception strings.
            return self.ledger.append('ABSTAIN','ABSTAIN:'+signal_session+':'+instant(self.ledger.now()).isoformat(),dict(signal_session=signal_session,reason=str(exc)))
    def score(self,prediction_hash):
        now=instant(self.ledger.now());events=self.ledger.events();pred=next((e for e in events if e['record_hash']==prediction_hash and e['kind']=='PREDICTION'),None)
        if not pred:raise ValueError('unknown prediction')
        p=pred['payload'];sessions=p['outcome_sessions'];cal=self.data.latest('CALENDAR',as_of=now)
        if not cal or any(s not in calendar(cal['payload']) for s in sessions):raise ValueError('CALENDAR_UNSUPPORTED')
        schedule=calendar(cal['payload'])
        dates=list(schedule)
        if p['anchor_session'] not in dates or dates[dates.index(p['anchor_session'])+1:dates.index(p['anchor_session'])+21]!=sessions:raise ValueError('OUTCOME_CALENDAR_CHANGED')
        if now<=instant(schedule[sessions[-1]]['end']):raise ValueError('OUTCOME_NOT_MATURE')
        if any(e['kind']=='INVALIDATION' and e['payload'].get('prediction_hash')==prediction_hash for e in events):raise ValueError('PREDICTION_INVALIDATED')
        returns={};refs=[cal['record_hash']]
        for s,anchor in p['anchor_bars'].items():
            key=anchor['instrument_key'];reasons,identity,action=self.data.scoped(key,p['anchor_session'],sessions[-1],now)
            if reasons:raise ValueError('OUTCOME_ACTION_IDENTITY_UNSUPPORTED')
            refs.extend([identity['record_hash'],action['record_hash']])
            bars=[]
            for date in sessions:
                e=next((e for e in reversed(events) if e['kind']=='BAR' and e['payload']['instrument_key']==key and e['payload']['session_date']==date),None)
                if not e or e['payload']['completion_status']!='STABLE_COMPLETED' or instant(e['created_at'])>=now:raise ValueError('OUTCOME_MISSING_OR_NOT_STABLE')
                bars.append(e);refs.append(e['record_hash'])
            prices=np.array([anchor['close']]+[b['payload']['close'] for b in bars]);daily=prices[1:]/prices[:-1]-1
            if abs(daily).max()>.30:raise ValueError('OUTCOME_UNIT_DISCONTINUITY')
            returns[s]=float(prices[-1]/prices[0]-1)
        if len(returns)<15:raise ValueError('TOO_FEW_MATCHED_OUTCOMES')
        # Revisions produce NEW scores referencing old hashes; never rewrite an evaluation.
        lineage=sha(sorted(refs));key='SCORE:'+prediction_hash+':'+lineage
        scores={m:float(spearmanr([p['scores'][s][m] for s in returns],list(returns.values())).statistic) for m in ('ridge','momentum')}
        if not np.isfinite(list(scores.values())).all():raise ValueError('DEGENERATE_RANK_METRIC')
        return self.ledger.append('SCORE',key,dict(prediction_hash=prediction_hash,returns=returns,metrics=scores,outcome_event_hashes=sorted(set(refs)),source_revision_hash=lineage,synthetic=self.ledger.test),expected_head=events[-1]['record_hash'])
    def status(self):
        events=self.ledger.events();pred=[e for e in events if e['kind']=='PREDICTION'];scored={e['payload']['prediction_hash'] for e in events if e['kind']=='SCORE'};invalid={e['payload']['prediction_hash'] for e in events if e['kind']=='INVALIDATION'}
        frozen=self.data.latest('FREEZE');bars=[e['payload'] for e in events if e['kind']=='BAR'];latest=max((b['session_date'] for b in bars if b['completion_status']=='STABLE_COMPLETED'),default=None)
        from .readiness import readiness
        ready=readiness(self.ledger)
        return dict(schema_version='B45_STATUS_V1',mode=self.state(),namespace='DRY_RUN' if self.ledger.test else 'REAL_OBSERVATION',
            genuine_predictions=0 if self.ledger.test else len(pred),dry_run_predictions=len(pred) if self.ledger.test else 0,
            pending=len([e for e in pred if e['record_hash'] not in scored|invalid]),scored=len(scored),invalidated=len(invalid),
            latest_completed_session=latest,source='Upstox daily history, not LTPC',bar_events=len(bars),revisions=sum(e['kind']=='REVISION' for e in events),
            latest_event=events[-1]['created_at'] if events else None,model=None if not frozen else dict(version=frozen['payload']['version'],training_cutoff=frozen['payload']['training_cutoff'],freeze_at=frozen['created_at'],hash=frozen['record_hash'],horizon=20),
            historical_ridge_ic=.0495663359691228,prospective_ic=None if not scored else 'See immutable per-observation scores; too early for inference',
            engineering='IMPLEMENTED',model_input_eligibility='QUALIFIED FOR FROZEN RESEARCH INFERENCE' if ready['eligible_cross_section'] else 'BLOCKED',trading='NOT AUTHORIZED IN B4.5',pnl=None,
            warnings=['Observation only. No automated trading. No brokerage order placement.','Observed availability is not original historical publication time.','No live quote or synthetic replacement for missing completed bars.'])
