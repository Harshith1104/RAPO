"""Frozen-budget chronological rank regression. Run before the risk extension."""
import json, platform
from datetime import datetime, timezone
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import write_new, json_new, digest
from research.b4.validation import hac, holm
from research.b4.pilot import block_ci
from .data import ROOT, OUT, prepare
from .core import FEATURES, training_mask, build_model, calibrate

def csv(name, frame):
    write_new(OUT/name, pd.DataFrame(frame).to_csv(index=False).encode())

def date_loss(frame, prediction):
    return float(pd.Series((prediction-frame.target_rank.to_numpy())**2, index=frame.decision).groupby(level=0).mean().mean())

def stats(values, *, block=40):
    return dict(interval=block_ci(values, block=block), hac=hac(values, lags=40))

def main():
    config = json.loads((Path(__file__).parent/'protocol.json').read_text())
    json_new(OUT/'preregistration.json', dict(config=config, frozen_at=datetime.now(timezone.utc).isoformat(),
        code_sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(Path(__file__).parent.glob('*')) if p.is_file()},
        source_receipts_sha256=digest(ROOT/'outputs/b4_3/v1/source_review/receipts.json'),results_seen=False,
        previous_attempt='v1 stopped after first fold, before comparative scoring: half-year calibration insufficient',
        amendment='earlier y-2 validation; entire y-1 calibration; minimum126 unchanged'))
    json_new(OUT/'environment.json',dict(python=platform.python_version(),packages={p:version(p) for p in ['xgboost-cpu','numpy','pandas','scipy','scikit-learn','hmmlearn','pyarrow']}))
    r, panel, coverage = prepare(config)
    scores=[];predictions=[];splits=[];trials=[];importance=[];calibrations=[];selection=[]
    for year in config['evaluation_years']:
        validation_start = pd.Timestamp(f'{year-2}-01-01')
        calibration_start = pd.Timestamp(f'{year-1}-01-01')
        outer_start = pd.Timestamp(f'{year}-01-01')
        good=panel.eligible_feature & panel.target_rank.notna()
        train=panel[good & training_mask(panel.decision, panel.target_end, validation_start)].copy()
        val=panel[good & panel.decision.ge(validation_start) & panel.decision.lt(calibration_start) & panel.target_end.lt(calibration_start)].copy()
        cal=panel[good & panel.decision.ge(calibration_start) & panel.decision.lt(outer_start) & panel.target_end.lt(outer_start)].copy()
        outer=panel[panel.eligible_feature & panel.decision.dt.year.eq(year)].copy()
        if min(train.decision.nunique(),cal.decision.nunique()) < 126 or len(val)==0:
            raise ValueError('short chronological training/calibration window')
        splits.append(dict(fold=year, train_first=str(train.decision.min().date()),train_last=str(train.decision.max().date()),
                           training_label_last=str(train.target_end.max().date()),validation_first=str(val.decision.min().date()),
                           validation_label_last=str(val.target_end.max().date()),calibration_first=str(cal.decision.min().date()),
                           calibration_label_last=str(cal.target_end.max().date()),outer_first=str(outer.decision.min().date()),
                           train_rows=len(train),train_dates=train.decision.nunique(),validation_rows=len(val),calibration_rows=len(cal),
                           outer_prediction_rows=len(outer),refit='NONE: calibrated model remains frozen for the outer year'))
        # All supervised choices see only the earlier half-year validation labels.
        chosen={}
        for kind, grid in [('ridge',config['ridge_alphas']),('xgb',config['xgb_candidates'])]:
            candidates=[]
            for param in grid:
                model=build_model(kind,param,config['xgb_common'])
                model.fit(train[FEATURES].to_numpy(),train.target_rank.to_numpy())
                loss=date_loss(val,model.predict(val[FEATURES].to_numpy()))
                trials.append(dict(fold=year,kind=kind,params=param,validation_rank_mse=loss,outer_used=False))
                candidates.append((loss,len(candidates),model,param))
            _,_,model,param=min(candidates,key=lambda t:(t[0],t[1]))
            chosen[kind]=model
            selection.append(dict(fold=year,model=kind,params=param,calibration_used_for_selection=False))
            if kind=='xgb':
                write_new(OUT/f'models/xgb_{year}.ubj',model.get_booster().save_raw(raw_format='ubj'))
                importance.extend(dict(fold=year,feature=f,importance=float(v)) for f,v in zip(FEATURES,model.feature_importances_))
            else:
                json_new(OUT/f'models/ridge_{year}.json',dict(coef=model[-1].coef_.tolist(),intercept=float(model[-1].intercept_),
                   imputation=model[0].statistics_.tolist(),scale_mean=model[1].mean_.tolist(),scale=model[1].scale_.tolist(),params=param))
        for kind in ('ridge','xgb'):
            cp=chosen[kind].predict(cal[FEATURES].to_numpy())
            cs=pd.Series(cp,index=cal.index).groupby(cal.decision).rank(pct=True)-.5
            centered=cal.future_return20-cal.groupby('decision').future_return20.transform('mean')
            calibration=calibrate(cs,centered)
            calibration.update(fold=year,model=kind,calibration_dates=int(cal.decision.nunique()),
                               prediction_error_rank_sd=float(np.std(cp-cal.target_rank)),
                               training_end=str(train.target_end.max().date()),calibration_end=str(cal.target_end.max().date()))
            calibrations.append(calibration)
        outer['momentum']=outer.momentum20
        outer['reversal']=-outer.ret5
        outer['volmom']=outer.logsum60/outer.vol60
        for kind in chosen:
            outer[kind]=chosen[kind].predict(outer[FEATURES].to_numpy())
        for date,d in outer.groupby('decision',sort=True):
            # Predicted universe is fixed before inspecting ANY future labels.
            d=d[np.isfinite(d[['momentum','reversal','volmom','ridge','xgb']]).all(axis=1)].sort_values('symbol')
            if len(d)<config['minimum_cross_section']:continue
            label_valid=d.target_rank.notna()
            for name in ('momentum','reversal','volmom','ridge','xgb'):
                pct=d[name].rank(pct=True)
                caldiag=next(c for c in calibrations if c['fold']==year and c['model']==name) if name in chosen else None
                predictions.extend(dict(decision=str(date.date()),information_through=str(z.information_through.date()),
                    target_end=None if pd.isna(z.target_end) else str(z.target_end.date()),symbol=z.symbol,model=name,score=float(z[name]),
                    predicted_percentile=float(pct.loc[i]),future_return20=None if pd.isna(z.future_return20) else float(z.future_return20),
                    target_rank=None if pd.isna(z.target_rank) else float(z.target_rank),fold=year,
                    rank_error_sd=caldiag['prediction_error_rank_sd'] if caldiag else None,executed=False) for i,z in d.iterrows())
                q=d[label_valid]
                if len(q)<config['minimum_cross_section']:continue
                s=q[name].rank();truth=q.future_return20.rank()
                ordered=d.sort_values([name,'symbol'],ascending=[False,True]);top=ordered.head(10);bottom=ordered.tail(10)
                complete=top.future_return20.notna().all() and bottom.future_return20.notna().all()
                scores.append(dict(decision=str(date.date()),fold=year,model=name,n=len(q),eligible_before_label=len(d),
                    rank_ic=float(s.corr(truth)),rank_mse=float(np.mean((d.loc[label_valid,name]-q.target_rank)**2)) if name in chosen else None,
                    top_bottom20_diagnostic=float(top.future_return20.mean()-bottom.future_return20.mean()) if complete else None,
                    complete_top_bottom=bool(complete),top10_label_count=int(top.future_return20.notna().sum()),
                    top10_symbols='|'.join(top.symbol),nonoverlap=bool(r.index.get_loc(date)%20==0)))
        print('Ranking fold complete:',year,'predictions',len(predictions),flush=True)
    csv('walk_forward_splits.csv',splits);csv('trials.csv',trials);csv('feature_importance.csv',importance)
    json_new(OUT/'selected_parameters.json',selection);json_new(OUT/'calibration.json',calibrations)
    write_new(OUT/'predictions.parquet',pd.DataFrame(predictions).to_parquet(index=False))
    f=pd.DataFrame(scores);csv('rank_ic.csv',f)
    csv('fold_metrics.csv',f.groupby(['fold','model'])[['rank_ic','rank_mse','top_bottom20_diagnostic']].mean().reset_index())
    summary=[]
    for name,d in f.groupby('model'):
        summary.append(dict(model=name,dates=len(d),mean_ic=float(d.rank_ic.mean()),median_ic=float(d.rank_ic.median()),
                            ic_variance=float(d.rank_ic.var()),positive_ic_fraction=float(d.rank_ic.gt(0).mean()),
                            nonoverlap_dates=int(d.nonoverlap.sum()),nonoverlap_ic=float(d.loc[d.nonoverlap,'rank_ic'].mean()),
                            top_bottom_complete_dates=int(d.complete_top_bottom.sum()),**stats(d.rank_ic)))
    json_new(OUT/'ranking_summary.json',summary)
    wide=f.pivot(index='decision',columns='model',values='rank_ic')
    tests=[]
    for base in ('momentum','ridge'):
        delta=(wide.xgb-wide[base]).dropna()
        tests.append(dict(hypothesis='xgb_vs_'+base,mean_ic_difference=float(delta.mean()),**stats(delta),
            fold_differences={str(k):float(v) for k,v in delta.groupby(pd.to_datetime(delta.index).year).mean().items()}))
    json_new(OUT/'ranking_tests_pre_risk.json',tests)
    print(pd.DataFrame([{k:v for k,v in s.items() if k not in ('interval','hac')} for s in summary]).to_string(index=False))

if __name__=='__main__':main()
