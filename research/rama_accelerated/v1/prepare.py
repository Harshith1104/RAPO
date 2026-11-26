"""Freeze a single inactive design before synthetic evaluator exercises."""
from urllib.request import Request,urlopen
from common import *
def main():
 prior=read(ROOT/'outputs/rama_rank_entrypoint_review/v1/proposed_registration_payload_DRAFT.json')
 save(A/'proposed_inactive_registration_payload.json',prior)
 record=read(ROOT/'outputs/rama_rank_entrypoint_review/v1/external_inactive_registration_record_PROPOSED.json')
 save(A/'external_record_preview_NOT_SUBMITTED.json',record)
 config=dict(schema='RAMA_X_ACCELERATED_WEEKLY_REVERSAL_V1',state='PROPOSED_INACTIVE_AWAITING_REVIEW',
  design_id='AX_FORWARD_REVERSAL5_FIXED_RANK_100_V1',created_at_utc=now(),
  hypothesis='A fixed equal-weight blend of past5-session reversal and older20-session momentum improves next5-session cross-sectional rank IC by >=0.005 versus older20-session momentum alone.',
  separate_from=['strict_AX2','completed_volume_V1','long_horizon_12_2_Ridge_momentum_proposal'],primary_horizon_sessions=5,
  economic_mechanism='Temporary weekly price pressure/liquidity demand may partially reverse; older momentum is a fixed continuation control. Mechanism is a hypothesis, not proven in NSE or net of costs.',
  universe=dict(size=100,rebalance='First actual session of each calendar month',instrument='ORDINARY_FULLY_PAID_EQUITY',series='EQ',
   exclusions=['ETF','fund','REIT','InvIT','SME','partly_paid','preference','warrant','debt'],complete_pool_scope_required=True,
   min_listing_sessions=252,listing_age='Contemporaneously captured authoritative listing/identity history plus canonical252-session count; does not require252 newly captured prices or old availability claims',
   lookback_liquidity_sessions=60,minimum_median_turnover_INR=20000000,positive_actual_shares=True,ties='stable_security_id_ascending',
   daily_status='Remove known effective suspended/delisted/nonEQ states without midmonth replacement; keep original monthly cohort and accounting',
   breadth='100 retained:50 does not reduce full daily-file/master rights burden and worsens concentration/noise; neither chosen using returns'),
  timing=dict(cutoff='09:00 Asia/Kolkata',feature_information_end='d-2',available='max(actual_receiver_first_seen_UTC,durable_manifest_commit_UTC) strictly before cutoff',
   unknown_clock='Deny if receiver uncertainty straddles cutoff',embedded_dates_not_availability=True),
  features=dict(required_TR_levels=26,liquidity_bars_required=60,
   older_momentum='M_i=sum(log(1+r_TR)) over20 intervals ending s-5: levels[s-5]/levels[s-25]',
   reversal='Q_i=-sum(log(1+r_TR)) over last5 intervals ending s: -log(levels[s]/levels[s-5])',
   s='d-2',unit_policy='No incompatible price/volume-era concatenation. Synthetic implementation conservatively denies mixedISIN/unit changes in60-session window; real complete action/no-action scope still required.',
   preprocessing='Cross-sectional average-tie percentile ranks centred at0.5 on the identical pre-outcome admitted cohort; no fitting, scaling training or imputation',
   baseline='R0=rank_pct(M)-0.5',challenger='R1=0.5*(rank_pct(M)-0.5)+0.5*(rank_pct(Q)-0.5)',
   model_architecture='Deterministic fixed rank-score models; no Ridge refit, fitted coefficients, training window,validation calibration or retraining',
   tuning_budget=0,score_model_version='SHA256(protocol+feature_contract+implementation_source_hashes)'),
  forecast=dict(cadence='Every actual session after source-quality and60-session liquidity runway; membership monthly',
   first_decision_rule='First monthly decision after60 captured compatible liquidity sessions throughd-2 and quality review passed; never chosen by outcomes',
   minimum_admitted_names=80,identifier='SHA256(canonical immutable schema,protocol,model,evidence,monthlyuniverse,cutoff and scores)',
   commit='Before09:00 and before any entryOPEN; missed/late forecast cannot be backfilled'),
  outcome=dict(entry='OfficialOPEN on d',endpoint='OfficialCLOSE on d+4',gross_wealth='Supported cash/share entitlement ledger; dividends,split/bonus shares,rights/merger terminal conversions explicit',
   maturity='After endpoint close and receipt of qualified endpoint/cashflow versions',grace_actual_sessions=5,
   censor='After close of d+9 unresolved entitlement becomes primary CENSORED_UNKNOWN; retain in denominators; later amendments are revision sensitivities',
   zero_or_last_price_fallback=False,no_survivor_removal=True),
  milestones=dict(quality='30-90 calendar days; >=20 scheduled capture cycles; >=99% expected object receipts and >=95% complete eligible-scope cycles,0 unresolved provenance/clock/restart defects; not alpha',
   preliminary=dict(scheduled_dates=126,min_usable_dates=110,min_stride5_dates=20,use='One descriptive blind-review report after first126 maturity; no positive/null hypothesis decision,no parameter changes,no termination based on efficacy'),
   final=dict(scheduled_dates=504,min_usable_dates=450,min_each_252_half=200,min_stride5_dates=90,
    min_matched_names=80,minimum_outcome_coverage=.95,maximum_unscorable_scheduled_fraction=.10,
    stopping='Exactly504 scheduled evaluation sessions plus5-session labels/5-session grace; failures giveBLOCKED/insufficient evidence,never extend after results')),
  inference=dict(primary='Mean date-level SpearmanIC(R1,outcome)-SpearmanIC(R0,outcome) on identical observed labels',
   bootstrap_replicates=2000,block_scheduled_sessions=20,seed=49,NaN_gaps_retained=True,two_sided=True,
   nonoverlap='Every5 scheduled sessions offset0; no offset search',minimum_practical_delta=.005,
   positive='All mandatory gates; mean>=.005,CI95lower>0,two-sidedp<.05,both252-session halvespositive; predictive evidence only',
   negative='Gates pass and mean<=0 orCIupper<=0; no claim that all reversal is absent',
   inconclusive='Gates pass but positive/negative conditions unmet; CIupper<.005 separately rules out chosen practical increment',
   blocked='Missing source/access/identity/unit/coverage/sample/model version evidence',
   power='Minimum valid inference window does not guarantee80%power at.005. Planning scenarios use datewiseSD/design effects,never stock-days as independent.',
   multiple_testing='One primary horizon5,onefeatureblend,oneuniverse100,onefixedcoefficient. Horizons10/20 are design-only alternatives never tested. Prior exposed selections disclosed.'),
  costs=dict(diagnostic='Long-only top20 equalweight vs same100 universe; 5 interleaved sleeves each20%capital,each held5sessions; daily new sleeve and maturity of one sleeve',
   reference_capital_INR=1000000,participation_limit_past_ADV20=.01,
   one_way_bps=[10,25,50],cost_rule='Dated fee/spread/impact evidence for net claims; otherwise illustrative sensitivities. Turnover includes exits and entry/exit per sleeve,not assumed free.',
   risks='Sector/market/beta/liquidity concentration diagnostics from past supported data; no adaptive neutralization or borrow-based short-net claim'),
  authority=dict(protocol_registered=False,scientific_approved=False,access_approved=False,capture_authorized=False,prediction_recording_authorized=False,scheduling_authorized=False),
  implementation_scope='Synthetic only; sealed inactive collector reused privately with scratch-root rebinding; genuine forecast/evaluation API disabled',
  essential_pending=['Source-specific entitlement and complete master/status/action/exit delivery feasibility','Human scientific/start/quality/censor review','Separate capture,forecast andscheduler permissions'],
  no_alpha_evidence=True,market_requests_this_mission=0)
 save(B/'protocol_config.json',config)
 save(B/'pre_evaluation_design_receipt.json',dict(created_at_utc=now(),protocol_sha256=digest(B/'protocol_config.json'),protocol_canonical_hash=sha(config),
  future_outcomes_inspected=0,performance_backtests=0,design_frozen_before_synthetic_metrics=True,approved=False))
 sources=[('lehmann.pdf','https://www.nber.org/system/files/working_papers/w2533/w2533.pdf'),('lo_mackinlay.pdf','https://www.nber.org/papers/w2977.pdf'),
  ('nse_terms.html','https://www.nseindia.com/static/nse-terms-of-use'),('nse_disclaimer.html','https://www.nseindia.com/static/nse-disclaimer')]
 receipts=[]
 for name,url in sources:
  r=dict(url=url,attempted_at_utc=now(),purpose='Design mechanism or current permission review only; not market acquisition')
  try:
   with urlopen(Request(url,headers={'User-Agent':'RAMA-Research-Review/1.0'}),timeout=20) as resp:
    raw=resp.read(5000001)
    if len(raw)>5000000:raise ValueError('SOURCE_LIMIT')
    p=B/'sources'/name
    with out(p).open('xb') as f:f.write(raw)
    r.update(http_status=resp.status,url_final=resp.url,file=str(p.relative_to(ROOT)),sha256=digest(p),bytes=len(raw),retrieved_at_utc=now())
  except Exception as e:r.update(error=type(e).__name__+':'+str(e))
  receipts.append(r)
 save(B/'design_source_receipts.json',receipts)
 print(canonical(dict(design_state=config['state'],horizon=5,universe=100,market_acquisition=0,sources=[r.get('http_status') for r in receipts])))
if __name__=='__main__':main()
