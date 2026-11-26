"""Additional descriptive diagnostics; never a new selected trading trial."""
import json
import numpy as np
import pandas as pd
from research.b4.pilot import fit_regime
from research.nse_data_recovery.controls import json_new,digest
from .data import ROOT
from .model import residual_experts
OUT=ROOT/'outputs/b4_2/v2'

def main():
    r=pd.read_parquet(OUT/'screened_returns.parquet');_,_,_,_,x=residual_experts(r)
    original=json.loads((OUT/'hmm_diagnostics.json').read_text());rows=[]
    for year in (2021,2022,2023):
        base=next(d for d in original if d['fold']==year and d['states']==2)
        cfg=dict(hmm_minimum_training_rows=500,hmm_iterations=300,seed=42,hmm_minimum_state_mass=50,hmm_state_prior_rows=126)
        try:
            _,_,_,d=fit_regime(x.iloc[63:],r.iloc[63:],pd.Timestamp(f'{year-2}-12-31'),2,cfg)
            rows.append(dict(fold=year,status='CONVERGED',removed_initial_sessions=63,
                transition_frobenius_difference=float(np.linalg.norm(np.array(d['transition'])-np.array(base['transition']))),
                state_mass=d['state_mass'],iterations=d['iterations'],selected=False,diagnostic_only=True))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as e:rows.append(dict(fold=year,status='REJECTED',reason=str(e),selected=False))
    json_new(OUT/'neighbor_window_stability.json',dict(post_result_descriptive=True,not_new_independent_validation=True,extra_fits=3,results=rows))
    files={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'research/rama_x').glob('*.py')}
    json_new(OUT/'postrun_code_binding.json',dict(sha256=files,reason='Publish/falsification added after frozen predictive run; model/run files unchanged from v2 preregistration'))

if __name__=='__main__':main()
