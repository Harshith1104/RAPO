"""Assumption-driven planning, never fitted precision or independent stock-days."""
import math
from common import *
def long_runway():
 old=read(ROOT/'outputs/rama_x_prospective_program/v1/forward_runway_assumptions.json')
 first=253+2;train=first+249+19+5
 original=[train/250+2+3+24/250,(train+21)/250+1+2+3+24/250]
 # The first trading decision after253 levels can be labelled as position254
 # or count255 depending on whether indexing counts the initial level. Retain
 # the old conservative count; no material shortening follows that one slot.
 return dict(original_min=original[0],original_max=original[1],matched_saved=abs(original[0]-old['completion_year_offset_min'])<1e-12 and abs(original[1]-old['completion_year_offset_max'])<1e-12,
  warmup_count=255,training_spacing=249,label_offset=19,grace=5,training_runway=528,monthly_alignment=21,annual_alignment_years=[0,1],validation_years=1,calibration_years=1,evaluation_years=3,
  double_counting_found=False,comment='Initial and final label/grace terms belong to different cohorts; both necessary. Monthly alignment is conservative upper bound; not an extra evaluation cadence. Power was never established.')
def scenarios():
 out=[];zsum=1.959963984540054+0.8416212335729143
 for name,missing,sigma,depend,breadth,sector,delay in [('optimistic',.05,.06,6,100,.02,0),('base',.10,.10,10,100,.05,21),('conservative',.20,.15,20,80,.10,63)]:
  n=504*(1-missing);neff=n/depend
  for effect in [.005,.01,.02]:
   required=(zsum*sigma/effect)**2*depend
   out.append(dict(case=name,scheduled_dates=504,missing_fraction=missing,assumed_daily_paired_IC_sd=sigma,design_effect=depend,usable_date_expectation=n,effective_date_expectation=neff,
    assumed_effect=effect,normal_approx_MDE80=zsum*sigma/math.sqrt(neff),required_usable_dates80=math.ceil(required),required_scheduled_dates80=math.ceil(required/(1-missing)),
    total_years_to_final_fixed_sample=(62+delay+503+9)/250,total_years_for_effect_power= (62+delay+math.ceil(required/(1-missing))+9)/250,
    cross_section_breadth=breadth,illustrative_within_date_correlation=sector,breadth_equicorrelation_neff=breadth/(1+(breadth-1)*sector),
    caveat='Illustrative scenario, not an estimated SE/power; sector/market exposure is represented in assumed dailySD/dependence, not counted again as independent observations',
    coverage_gate_expected_pass=missing<=.10))
 return out
def main():
 save(B/'long_runway_calculation.json',long_runway());table(B/'runway_scenarios.csv',scenarios())
 # All three horizon alternatives are planning arithmetic only, never trials.
 table(B/'horizon_design_comparison.csv',[dict(horizon=h,label_overlap_lower_bound=h,design_effect_scenarios='at least horizon; may be much greater',fixed_scheduled_dates=504,nonoverlap_possible=math.ceil(504/h),mechanism_fit='weekly liquidity-demand reversal' if h==5 else 'longer label dilutes selected weekly reversal; not chosen',chosen=h==5) for h in [5,10,20]])
 print(canonical(dict(long=long_runway(),scenarios=scenarios())))
if __name__=='__main__':main()
