"""Recalculate archived statistics and risk arithmetic without producing forecasts."""
import csv
import json
from math import isclose, sqrt
from pathlib import Path
from statistics import mean
import numpy as np

EVIDENCE = Path(__file__).resolve().parent
ROOT = EVIDENCE.parents[2]
def load(path): return json.loads((ROOT/path).read_text())
with (ROOT/"outputs/b4_4/v1/independent_ic.csv").open() as stream:
    ridge = [float(r["rank_ic"]) for r in csv.DictReader(stream) if r["model"]=="ridge"]
ranking = load("outputs/b4_3/v2/ranking_summary.json")
entry = next(r for r in ranking if r["model"]=="ridge")
assert len(ridge)==entry["dates"]==544 and isclose(mean(ridge),entry["mean_ic"],abs_tol=1e-12)
assert entry["interval"]["low"]<0<entry["interval"]["high"]

saved = load("outputs/rama_live_s2_final_qualification/v1/CURRENT_S2_CALCULATION.json")
names = list(saved["weights"])
cov = np.asarray(saved["covariance"],dtype=float)
mu = np.asarray(saved["mu"],dtype=float)
s2 = np.asarray([saved["weights"][s] for s in names])
s1 = np.asarray([saved["comparison"]["rank_target_weights"].get(s,0) for s in names])
assert len(names)==15 and cov.shape==(15,15) and saved["covariance_diagnostics"]["training_rows"]==537
assert np.linalg.eigvalsh(cov).min()>0 and np.allclose(cov,cov.T)
assert isclose(float(s2.sum()),.9) and isclose(float(s1.sum()),.9) and isclose(saved["cash"],.1)
assert s2.min()>=-1e-12 and s2.max()<=.1+1e-12
risk=lambda w:sqrt(float(w@cov@w))
assert isclose(risk(s2),saved["risk_daily"],rel_tol=1e-10)
assert isclose(risk(s1),saved["comparison"]["common_covariance_risk_Rank"],rel_tol=1e-10)
assert isclose(float(mu@s2),saved["expected_daily_active_return"],rel_tol=1e-10)
assert isclose(.5*float(np.abs(s1-s2).sum()),saved["comparison"]["half_L1_including_cash"],rel_tol=1e-10)

strict = load("outputs/rama_x_ax2_official_recovery/v1/scientific_decision.json")
assert strict["official_recovered_positions"]==128 and strict["still_missing_content_positions"]==0
assert strict["qualified_stocks"]==strict["model_fits"]==0 and strict["incremental_IC"] is None
assert not strict["B2_executed"] and not strict["V1_executed"]
report = dict(ridge_dates=len(ridge),ridge_mean=mean(ridge),historical_block_interval=entry["interval"],
              covariance_assets=len(names),covariance_rows=537,s2_risk=risk(s2),s1_risk=risk(s1),
              s2_daily_active_bp=float(mu@s2)*10000,shadow_target_date=saved["signal_session"],
              strict_ax2_fits=0,strict_ax2_qualified_stocks=0,new_fits=0,new_predictions=0)
with (EVIDENCE/"research_numeric_receipt.json").open("x") as stream:
    json.dump(report,stream,indent=2)
print(json.dumps(report,indent=2))
