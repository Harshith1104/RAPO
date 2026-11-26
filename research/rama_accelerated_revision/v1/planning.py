"""Assumption-driven planning only; no market estimates, fitting or optimization."""
import math,csv
from statistics import NormalDist
from common import *
def main():
 norm=NormalDist();z=norm.inv_cdf(.975);za=norm.inv_cdf(.8);rows=[]
 for case,sd,D,missing,delay in [('optimistic',.06,6,.05,0),('base',.10,10,.10,21),('conservative',.15,20,.20,63)]:
  usable=504*(1-missing);effective=usable/D;se=sd/math.sqrt(effective)
  target_effective=max(40,(z*sd/.03)**2)
  precision_N=math.ceil(target_effective*D/(1-missing))
  row=dict(case=case,assumed_daily_paired_SD=sd,assumed_design_effect=D,missing_fraction=missing,
   scheduled_dates=504,expected_usable_dates=usable,effective_date_proxy=effective,normal_CI95_halfwidth=z*se,
   target_halfwidth=.03,minimum_effective_dates=40,normal_precision_target_met=z*se<=.03,
   ESS_gate_expected_pass=effective>=40,coverage_gate_expected_pass=missing<=.10,
   scheduled_dates_for_precision_plus_ESS=precision_N,
   minimum_estimation_years_if_all_gates_possible=(62+delay+precision_N-1+9)/250,
   fixed_stage2_completion_years=(62+delay+503+9)/250,
   descriptive126_years=(62+delay+125+9)/250,
   usable_dates_at_stride5=504/5*(1-missing),stride5_assumed_D=max(1,D/5),
   effective_dates_at_stride5=(504/5*(1-missing))/max(1,D/5),
   quality_calendar_days=[30,90],scenario_inputs_not_empirically_estimated=True,
   lower_frequency_does_not_shorten_calendar=True,conservative_outage_scenario_is_blocked=missing>.10)
  row['effects']=[dict(delta=delta,nominal_two_sided_power=norm.cdf(-z-delta/se)+1-norm.cdf(z-delta/se),
    required_scheduled80=math.ceil(((z+za)*sd/delta)**2*D/(1-missing))) for delta in [.005,.01,.02]]
  rows.append(row)
 save(OUT/'runway_and_precision.json',dict(calculated_at_utc=now(),normal_approximation_only=True,
  robust_block_union_can_be_wider=True,quality_overlaps_warmup=True,permissions_delay_excluded=True,
  reference005_not_validated_economic_threshold=True,scenarios=rows,
  stage3=dict(status='UNSPECIFIED_REQUIRES_NEW_HUMAN_DECISION',small_effect_power_not_solved=True),
  inherited_long_runway_years=[7.208,8.292]))
 flat=[{k:v for k,v in r.items() if k not in ['effects','quality_calendar_days']} for r in rows]
 with (OUT/'runway_and_precision.csv').open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
 print(canonical([dict(case=r['case'],halfwidth=r['normal_CI95_halfwidth'],precision_dates=r['scheduled_dates_for_precision_plus_ESS'],years=r['fixed_stage2_completion_years']) for r in rows]))
if __name__=='__main__':main()
