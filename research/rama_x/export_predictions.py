"""Deterministic retrospective export from frozen parameters, never forward signals."""
import json
from types import SimpleNamespace
import numpy as np
import pandas as pd
from research.nse_alpha_repair.filtering import SessionClock,forward_filter
from research.nse_data_recovery.controls import write_new,json_new,digest
from .model import residual_experts,regime_statistics,forecast_variants
from .data import ROOT
OUT=ROOT/'outputs/b4_2/v2'

def main():
    r=pd.read_parquet(OUT/'screened_returns.parquet');s,y,beta,c,x=residual_experts(r)
    h=json.loads((OUT/'hmm_diagnostics.json').read_text());models=json.loads((OUT/'calibration_models.json').read_text())
    recorded=pd.read_csv(OUT/'filtered_research_points.csv');score=pd.read_csv(OUT/'forecast_date_metrics.csv');rows=[]
    enddates=pd.Series(r.index,index=r.index).shift(-2)
    for year in (2021,2022,2023):
        d=next(z for z in h if z['fold']==year and z['states']==2)
        model=SimpleNamespace(startprob_=np.array(d['startprob']),transmat_=np.array(d['transition']),means_=np.array(d['means']),covars_=np.array(d['covars']))
        scaler=SimpleNamespace(mean_=np.array(d['scaler_mean']),scale_=np.array(d['scaler_scale']))
        filtered=forward_filter(model,scaler,x,SessionClock(r.index,'Frozen RAMA-X reconstruction'))
        p=filtered[['filtered_0','filtered_1']].to_numpy(float);hazard,entropy=regime_statistics(p,model.transmat_)
        cal=(r.index.year==year-1)&enddates.le(f'{year-1}-12-31').to_numpy()
        saved=next(z for z in models if z['fold']==year)
        forecasts,_,coeff=forecast_variants(s,y.to_numpy(),c.to_numpy(),p,hazard,entropy,cal,saved['penalty'])
        np.testing.assert_allclose(coeff['expert_coefficients'],saved['expert_coefficients'],rtol=0,atol=1e-12)
        for _,point in recorded[recorded.fold.eq(year)].iterrows():
            j=r.index.get_loc(pd.Timestamp(point.information_through));np.testing.assert_allclose(p[j,1],point.p1,atol=1e-12)
            valid=y.iloc[j].notna().to_numpy(copy=True)
            for f in forecasts.values():valid&=np.isfinite(f[j])
            for name,values in forecasts.items():
                old=score[score.decision.eq(point.decision)&score.model.eq(name)].iloc[0]
                np.testing.assert_allclose(np.mean((values[j,valid]-y.iloc[j].to_numpy()[valid])**2),old.mse,rtol=0,atol=1e-12)
                for k in np.flatnonzero(valid):
                    rows.append(dict(decision=point.decision,information_through=point.information_through,target_session=str(r.index[j+2].date()),model=name,symbol=r.columns[k],
                        expected_residual_return=float(values[j,k]),realized_residual_target=float(y.iloc[j,k]),beta_information=float(beta.iloc[j,k]),
                        capability='FREE_SOURCE_EXPLORATORY_RETURN',units='daily_decimal_residual_return',executed=False,prospective=False))
    frame=pd.DataFrame(rows);write_new(OUT/'timestamped_predictions.parquet',frame.to_parquet(index=False))
    json_new(OUT/'prediction_export_receipt.json',dict(rows=len(frame),models=frame.model.nunique(),dates=frame.decision.nunique(),
        sha256=digest(OUT/'timestamped_predictions.parquet'),reconstruction='Frozen parameters; zero HMM refits; all exported main-model MSE/state values checked against original outputs',
        prospective=False,new_trials=0))

if __name__=='__main__':main()
