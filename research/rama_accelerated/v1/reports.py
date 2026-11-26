"""Exact bounded review handoff; report plans are not operational approvals."""
import inspect,math
import xml.etree.ElementTree as ET
from common import *
from archive import prior as collector
from fixtures import fixture,amended_outcome
from evaluation import make_forecast,mature,paired_ic,record_fixture,sleeve_cost_sensitivity
from runway import long_runway,scenarios
from readable import polished_report as report

def main():
 rank=sealed_private('rank_entrypoint');r=rank.review(A/'proposed_inactive_registration_payload.json')
 save(A/'mechanical_review_receipt.json',r)
 save(A/'scratch_workflow_receipt.json',rank.scratch_checkpoint(B/'scratch/rank_workflow'))
 # Recreate final demonstration with the final model source closure, keeping
 # initial unsealed development fixtures as separately labeled prior attempts.
 fx=fixture(B/'scratch/final_demo_sources');f=make_forecast(fx['snapshot'],fx['day']);s=amended_outcome(fx)
 s['cutoff']=f['calendar_marks'][9]['close'];s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 o=mature(f,s,f['calendar_marks'][9]['close']);a=collector.InactiveCollector(B/'scratch/final_demo_receipts',capture_class='SYNTHETIC_QA')
 fe=record_fixture(a,f,'FORECAST');oe=record_fixture(a,o,'OUTCOME');again=record_fixture(a,f,'FORECAST')
 assert fe['event_hash']==again['event_hash']
 save(B/'final_synthetic_forecast.json',f);save(B/'final_synthetic_outcome.json',o)
 save(B/'synthetic_integration_receipt.json',dict(data_class='SYNTHETIC_QA',synthetic_security_paths=True,synthetic_calendar_not_NSE_calendar=True,
  cohort=len(f['cohort']),matured=len(o['returns']),date_IC=paired_ic(f,o),prediction_event=fe['event_hash'],outcome_event=oe['event_hash'],
  retry_event=again['event_hash'],receipt_count=len(a.events()),model_binding=f['model_binding'],cost_arithmetic=sleeve_cost_sensitivity(f),
  genuine_predictions=0,genuine_outcomes=0,alpha_evidence=False,backtests_on_market_data=0,model_fits=0,
  early_fixture_note='Initial synthetic_forecast_fixture.json/outcome are pre-final dependency-hash development artifacts; final_synthetic_* bind final code. They are not market observations.'))
 source_rows=[]
 for name in ['collector.py','validation.py','common.py','rank_entrypoint.py']:
  p=ROOT/'research/rama_readiness_program/v1'/name;source_rows.append(dict(source=str(p.relative_to(ROOT)),sha256=digest(p),usage='Private unmodified source reuse; output root binding redirected to new scratch only'))
 save(B/'reused_implementation_manifest.json',dict(files=source_rows,sealed_originals_edited=False,new_framework='research/rama_accelerated/v1',
  root_rebinding_is_not_accepted_runtime_identity=True,collector_network_enabled=False,collector_forward_classes_enabled=False))
 gates=[
  ('Engineering acceptance','PASS retained','Independent reviewer: existing scoped acceptance','Exact candidate9 subject,15 independent tests and82 retained regressions; no fresh broad audit'),
  ('Inactive external processing registration','READY for human review; not registered','Authorized operator/registration authority; no named person defined in prior docs','Proposed exact inactive record,subject hashes,external destination,expected registry state; do not modify pinnedactive_registry'),
  ('Scientific design approval','NOT GRANTED','Scientific/design reviewer (role only)','FrozenRank design,cohort,power,outcome,censor/data/calendar/action evidence; separate from engineering'),
  ('Passive source/data authorization','NOT GRANTED','Data entitlement owner and operator; no individual designated','Permitted source/use,version/clock/complete evidence and named nontrading scope'),
  ('Genuine recorder authorization','NO-GO','Explicit operator authority after any new deployment independent acceptance','Accepted adapter deliberately refuses genuine writes. Any changed runtime closure needs distinct identity; no candidate10 here'),
  ('Operational activation','OFF; NO-GO','Separate final operator activation instruction','All earlier gates,future firstsignal,expiry,namespace/destination,safe-disable/monitoring andcommit-time checks')]
 table(A/'human_approval_matrix.csv',[dict(milestone=x,status=y,role=z,requirements=w) for x,y,z,w in gates])
 report(A/'ENTRYPOINT_AND_BINDINGS.md','''# Accepted entrypoint and immutable bindings

Repository `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW` confirmed. No applicableAGENTS.md was found. The accepted subject is `research.safety_control_capture.adapter.SafetyRecorder`, protocol `02ee3bb29a44dbb4c0b7e7c80872221cb7fa4abed8a3c379a4d2bc8749d674b4`, processing `a6c03cde490b5cf0ef9a6d19279d621ca72817c795930cb15539ba9555b979ed`. The exact copied proposed payload enumerates95code/13data pins,originalOFF-config hash and independent acceptance evidence. Parent8 and all91 parent code pins remain unchanged;four candidate9 modules are additive. Frozen registered scientific sections,recorder definitions and Ridge model match the accepted reference. Binding.validate rechecks these identities and installed library versions.

The actual inherited guard remains `research/safety_b493/adapter.py:36`: base approval checks,first-signal equality,then non-QA denial `UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN` atline40. Candidate9 binding rejects self-authorization flags. The active registry itself is an immutable accepteddata pin; changing it yields `IMMUTABLE_PROCESSING_DATA_CHANGED`. External inactive review is feasible; overwriting the active registry or flipping proposalflags cannot enable the accepted adapter. No material genuine-integrity defect was identified and no new candidate/repair was created.

The new review/scratch harness privately loads exact sealed prior source bytes while rebinding only output roots to this new laboratory. That harness is not registered processing or covered by candidate9 acceptance. Its source closure is separately sealed here. It does not expose a genuine register/write operation.

Read-only commands from the repository:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/verify.py
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/review_cli.py rank-preview
```

Expected: acceptedidentityPASS,READY_FOR_INACTIVE_REVIEW,active registry unchanged,recorderOFF,genuine pathNO-GO. Exact payload byteSHA256 and complete pin checks are retained in the manifests/completion seal. Hashes establish content integrity,not an original-source signature or human authority.
''')
 report(A/'INACTIVE_REGISTRATION_PREVIEW.md','''# Non-executing registration preview

Proposed artifact: `external_record_preview_NOT_SUBMITTED.json`. Full subject/pins/evidence: `proposed_inactive_registration_payload.json`. Both are exact copies of the prior reviewed inactive proposals,with current copy hashes sealed here. No registration timestamp,authority or approval is invented.

| Object | Current | Preview only |
| --- | --- | --- |
| Candidate9 immutable proposal/code/model | Accepted inactive identity | Retain unchanged |
| External registration history | No new submitted record | Human may consider a new INACTIVE record binding exact subject and acceptance |
| Pinned active revision4 registry | Current SHA256 `3e1a96de89ad5110635e9b3a17942c24d51e9eabe35f3bd3075619f18ebe76af` | No edit permitted by this preview |
| Scientific approval | Absent | Separate human decision; no auto-grant |
| Passive/genuine authorization | Absent; guard denies | No change |
| Recorder configuration | OFF/paused; null approvals/start/review | No change |
| Genuine ledger/runtime |47 events and protected stores | No change |

Prerequisites for considering the inactive record: exact source/data/model/protocol/OFF hashes;accepted independent scope;unchanged parent/science;expected-old-registry precondition;explicit external inactive destination and authorized registration mechanism. Actual human authorization,scope and execution date would belong to a later separately approved registration event. The current proposal is not a drop-in active registry replacement and this mission submits nothing.

There is no truthful ready-to-run registration/activation command because no authorized mutating mechanism is established. `review_cli.py rank-preview` verifies and prints this non-executing diff. A future changed registered entrypoint or processing closure requires a distinct identity,scoped tests and independent acceptance before deployment consideration;that work is not started here.
''')
 report(A/'HUMAN_APPROVAL_MATRIX.md','''# Distinct human gates

`human_approval_matrix.csv` identifies six separate stages: engineering acceptance,inactive processing registration,scientific design approval,passive source/data authorization,genuine recorder authorization and activation. A pass never grants a later stage. Existing documents define reviewer/operator roles,not named individuals;no signer or authority is invented here.

Mechanical checks can verify exact bindings,scope references,OFF state,proposal restrictions,approval hash/date/order/expiry if later supplied,destination/namespace,source clocks and expected ledger identity. They cannot grant scientific approval,legal/data entitlement,operator authority or missing complete source evidence. Current Rank approval/start/review references remain null.

Human review must decide whether to register the exact accepted identity externally asINACTIVE and separately approve/reject its scientific design. Source use requires its own entitlement/operator scope. Genuine deployment still requires resolution by an independently reviewed authorized registered-entrypoint design,not removal of an intentional guard. Any new pinned runtimecode would need its own identity and fresh independent acceptance;candidate9PASS does not transfer. Passive authorization must separately bind approved processing/model/protocol,namespace/ledger,future firstsignal,ordered approvaltimes,expiry and nontrading scope. Final operational activation is another explicit instruction after live evidence/clock/calendar/monitoring readiness.

NO-GO on drift,missing approval,wrong subject/entrypoint,unqualified source/action/identity/calendar scope,unknown clock,start/destination mismatch,unsafe mode,expiry or unavailable disable controls. No genuine calls with real targets were tested.

Disable/rollback checklist for a future independently approved deployment:stop append capability through its approved control path;applyOFF/paused;retain raw sources,approvals,all ledger/outcome/censor events and prior versionhashes;restore only a reviewed inactive routing/reference;do not rewind/delete/migrate the genuineledger or transfer approvals across identities;require explicit review before restart. No disable/rollback change is executed in this mission because current controls already remainOFF.
''')
 report(A/'SCRATCH_VALIDATION_RESULTS.md','''# Focused scratch validation

New tests verify candidate binding and oldseals,refusal of a genuine-mode request before fixture creation,the unchanged inherited guard with synthetic approvals,and restart/idempotency through the accepted QA write/commit path. Four preserved guard tests also pass unchanged:non-QA denial,control/approval replacement rejection,exact candidate/self-authorization checks,and changed source-pin rejection. Full old suites were not rerun.

`scratch_workflow_receipt.json`:a synthetic START and onecheckpoint;restart/retry returns the samecheckpointhash. No genuine predictions/outcomes or real-target writer is used. `mechanical_review_receipt.json` verifies exact subject/science/config/evidence while leaving all authorization flags false. The retained original15 independent acceptance tests remain scoped historical evidence,not relabeled as new acceptance.

One initialQA invocation under this reportfolder was refused because its path contains the substring `authorization`,which the accepted credential-material scanner rejects inside proof references. That safe path-policy denial is documented in `scratch_path_constraint.json`. Fixtures run instead in a neutral-named newX scratchroot using private output-root binding;the scanner and accepted code remain unchanged. No unsafe fallback or genuine integrity defect was demonstrated. All such fixturefiles are sealed and distinct from operational data.
''')
 report(A/'GO_NO_GO_DECISION.md','''# READY_FOR_INACTIVE_REVIEW

The complete external inactive registration/scientific-design review package is ready for a human decision. Exact candidate9 identity,parent/scientific/model bindings,acceptance references,OFF controls,entrypoint restrictions,non-executing preview,expected-old-state checks and safe-disable plan verify.

This verdict is exclusively readiness to review the inactive record. Genuine collection,registration submission,design approval,passive authorization,genuine recorder authorization and activation remain absent/NO-GO. The deliberate guard and immutable active-registry dependency remain intact. No candidate10 or repair cycle was started.

Next decision:the authorized operator/registration authority and scientific reviewer should consider whether to authorize the exact externalINACTIVE registration and separate design review. No subsequent authority follows automatically. See `HUMAN_APPROVAL_MATRIX.md`.
''')
 report(B/'LONG_HORIZON_RUNWAY_RECONSTRUCTION.md','''# Original runway reproduced without changing its protocol

The original frozen proposal and assumptions reproduce exactly in `long_runway_calculation.json` and `runway.py`:

`255 + 249 + 19 + 5 = 528` sessionpositions before the initial250-date matured training cohort.255 includes253 newly captured pricelevels andd-2 spacing;249 additional decision spacings produce250 trainingdates;19 reaches the20-session labelendpoint;5 is the proposed maturity grace. Add0–21 sessions for monthly alignment,0–1calendar year to the next training-split boundary,one validationyear,one calibrationyear and three evaluationyears. Add24session spacings for the final evaluationlabel/grace:

`minimum = 528/250 + 2 + 3 + 24/250 = 7.208 years`

`maximum = 549/250 + 1 + 2 + 3 + 24/250 = 8.292 years`.

The initial and final maturity terms belong to different cohorts;no material double-counting was found. Monthly universe refresh is not monthly scoring:the proposal specifies daily scoring after runway. Monthly alignment is a conservative allowance,not an additional multiyear evaluation cadence. Zero-based vsinclusive session counting can shift a boundary by onesession;it does not resolve the multiyear delay. Calendar arithmetic assumes250actual sessions/year and is not an invented NSE calendar or guaranteed date.

Annual models train only on labels/versions precedingJanuary1(evalyear-2);validation/calibration periods are chronological reservations with no tuning. Purging follows actual labelendpoint and availability,not a second arbitrary trainingwindow.253levels support252intervals for the231-interval skipped-monthfeature.252listing-age support,complete dynamicuniverse/identity/action scope and terminal entitlements can additionally delay or prevent eligibility. They cannot be waived by elapsed time.

The prior7.2–8.3-year figure is an accumulation/design estimate,not demonstrated80%power.500evaluation dates and20-session overlapping labels imply far fewer independent timeobservations;100stocks/day are not independent replicates. Market/sector dependence and source/exit missingness may reduce precision further. The old protocol/results/configuration and original estimate are preserved byte-for-byte. No old result has been shortened or rebranded as forward evidence.
''')
 report(B/'NEAR_TERM_HORIZON_SELECTION.md','''# One selected horizon: five actual sessions

The new study asks whether a fixed weekly reversal component improves a slower continuation rankscore. Temporary liquidity demand/pricepressure offers a plausible weekly mechanism. It is a hypothesis requiring forward evidence;the source literature neither proves this mechanism uniquely nor establishes NSE/net profitability. [Lehmann's original weekly-reversal study](https://www.nber.org/system/files/working_papers/w2533/w2533.pdf) motivates the timescale. [Lo andMacKinlay](https://www.nber.org/papers/w2977.pdf) show that cross-security lead–lag effects can also generate contrarian profits,so an observed increment would not uniquely identify overreaction. Raw primary papers and hashes are retained.

| Horizon considered before results | Mechanism,persistence,cost/dependence assessment | Decision |
| --- | --- | --- |
|5sessions | Matches weekly transient-pressure hypothesis;d-2 lag reduces last-close microstructure exposure but may let reversal decay;highest relative cost burden;overlapping daily labels require block inference | Sole primary |
|10sessions | Could capture slower effects,but dilutes this specified weekly signal;less label independence than5and no evidence-based reason to make it another primary | Design alternative only |
|20sessions | Coherent for longer momentum and lower relative turnover,but overlaps the preserved long-horizon program and is poorly matched to this transient weekly mechanism | Keep old study separate;not tested here |

The original12–2feature is not simply moved to a5-session label. The new deterministic baseline is older20-session log totalreturn ending5sessions before informationsession;the challenger is a fixed equal blend of its cross-sectional rank and the negative last5-session returnrank. It uses26TRlevels,while the unchanged60-session liquidity rule dominates actual warmup. Both arms share past qualification and future observed labels. No coefficients are fitted or compared on real historical performance;none of5/10/20horizons was backtested in this mission.

The purpose is earlier interpretable information about this distinct ranking rule,not guaranteed fastalpha. Removing fitting and long feature/training/split reservations is the main acceleration;merely changing20to5would save little of the old7-yeardesign. Fixedarchitecture sacrifices a learned baseline and tests a narrower question. Negative or near-zero incrementalIC remains fully reportable. High turnover,sector lead–lag,risk exposure and costs are explicit competing explanations/limitations.
''')
 report(B/'PROPOSED_ACCELERATED_PROTOCOL.md','''# Accelerated weekly reversal protocol

**PROPOSED_INACTIVE_AWAITING_REVIEW.** `protocol_config.json` was sealed as a proposeddesign before synthetic evaluation. It is not approved,registered or enabled. It is separate from strictAX2,completed negative volumeV1,the failed historicaldynamic100bridge and the preserved long-horizon Ridge/momentumproposal. There is no new realalpha evidence.

**One question.** Does a fixed equal-weight combination of weekly reversal and older momentum improve mean next5-session paired rankIC by≥0.005 over older momentum alone on an as-of liquid100-name NSEordinaryEQ universe? This is a deterministic two-score comparison,not a fittedRidgechallenger,featuresearch or extension of volumeV1.

At the first actualsession of eachcalendar month,select100 ordinary fullypaidEQ securities from a complete captured master/status/instrument pool known strictly before09:00IST. ExcludeETF/funds,REIT/InvIT,SME,partlypaid,preference,warrants,debt. Require252supported listing sessions and60exact canonical observations endingd-2 with positive actualshares and median rawINRturnover≥₹20million. Sort median descending,stable securityIDascending for ties.252listingseasoning may be established by a contemporaneously captured authoritative listing/identity history and prior actualsessioncalendar;it is not252new pricecaptures and does not certify old vintages. If unavailable,deny rather than substituting issuerage.

Freeze the monthly cohort and its evidencehash. Apply known effective suspension/delisting/nonEQstates daily without midmonth replacement. Do not remove a firm retroactively because it later disappears. Every session after the first prespecified qualifying monthlydecision is a scheduledforecast opportunity. A missing/late forecast remains in scheduled denominators;no outcome-dependent replacement. Start only after sourcequality review and60captured compatible liquidity sessions throughd-2;about62sessionpositions plus0–21monthlyalignment,assuming all other evidence exists.

At informationsessions=d-2,define `M=log(TRlevel[s-5]/TRlevel[s-25])` and `Q=-log(TRlevel[s]/TRlevel[s-5])`.26levels give20older and5recent intervals without overlap. Use same qualifying pre-outcome cohort for botharms. LetR be average-tie percentile rank centered at0.5. BaselineR0=R(M);challengerR1=0.5R(M)+0.5R(Q). No fitting,tuning,traininglabels,imputation,learned scaling,retraining or calibration. Coefficient/modelbinding isSHA256 of protocol,featurecontract,new/reusedcode and numerical-libraryversions. This changes the researchquestion and does not modify the frozen operationalRidge. Missing/ambiguous units/actions/identity deny featureeligibility for botharms.

Capture immutable rawbytes/URL/headers/sourceclock andSHA256. Usable availability is conservativelymax(receiverfirstseen,durablevalidatedcommit),strictly before09:00. Maintain separate effective/version/observation times;clock uncertainty crossingcutoff denies. Future effective listings/series changes never change presentmembership;future announcements/corrections never alter a frozen snapshot. Exact source/complete-scope review is required;sourcecompleteness booleans are not independent proof. ReportedISIN/symbol are not stablelineage. No incompatible share/volumeunits are concatenated. The synthetic implementation conservatively blocks mixedISIN/unit events in the60-sessionwindow;real adjustment/rights/merger qualification remains a prerequisite.

Commit a forecast before09:00 and beforeentryOPEN,binding protocol/model,source hashes,evidencesnapshot,monthlyuniverse,decision/information sessions and scores into an immutablepredictionID. No later label can create an earlierprediction. No genuineforecastAPI is enabled in this mission. Model input versions and bar dates may not exceed theircutoffs;d-1/today values are ignored forfeatures/liquidity.

Outcome is supported gross shareholderwealth from officialOPENond to officialCLOSEond+4actualsessions. Include documented split/bonusshares and entitled dividendcash;do not fabricate reinvestment,rights/mergerconversion or terminalcash. No pre-entry exentitlement,zero fallback or lastprice liquidation. Suspend/delist exit remains in accounting. Endpoint prices are labels,not executablefills. Beforeendpointclose the evaluator must not read outcomevalues. Afterendpoint and qualified sourceavailability,append MATURED orPENDINGassessment;aftercloseond+9unresolvedrights become immutableprimaryCENSORED_UNKNOWN,counted againstcoverage. Firstterminalassessment remainsprimary;later amendments are separately identifiable revisionsensitivities. This new explicitgrace does not amend priorstudies.

**Milestones and inference.** Dataquality at30–90calendardays requires≥20scheduledcycles,≥99%expected objectreceipts,≥95%complete scope cycles and0unresolvedclock/provenance/restartdefects. It is not alpha. First126scheduledevaluationdates plusmaturity permit one predeclared descriptive assessment only if≥110usable dates and≥20offset0stride5observations. No interim efficacystop,hypothesissuccess,tuning orstartchange is permitted.

Formal finalassessment follows exactly504scheduled sessions and finalmaturitygrace;require≥450usabledates,≥200ineach252-sessionhalf,≥90offset0stride5dates,≥80matchednamesperscored date,≥95%outcomecoverage across preselected forecastpositions and≤10%unscorabledatefraction. Every scheduled date remains on thetimegrid. These are a newstudy's gates,not silent relaxation of the old500/annualfoldprotocol. Failing them yieldsBLOCKED/insufficientevidence;do not extend after inspecting results.

Primary statistic:date-averagepairedSpearmanIC(R1,outcome)−IC(R0,outcome),same observedlabel subset for botharms,with originalcohort denominators retained. Use2000circularmovingblock resamples of20scheduledsessions,seed49,retainingNaNgaps;report two-sided centeredbootstrap-p and95%interval. Reportfixedstride5offset0contrast and bothhalves without selecting anoffset. No independentstock-day claim. Positivepredictive result requires allgates,meanΔ≥0.005,CI95lower>0,p<.05andbothhalvespositive. Gatespass plusmean≤0orupper≤0 isNULL/NEGATIVE;other executedresultsINCONCLUSIVE. UpperCIbelow0.005 canruleoutthepracticalminimum. Predictivepositive alone is not netalpha or permissiontotrade.

Costs/risk aresecondary:longonlytop20 vs sameuniverse benchmark,₹1million referencecapital,5interleaved20%-capitalsleeves eachheld5sessions,1%pastADV20participationlimit. Include per-sleeveentry/exit/replacementturnover. Requiredatedfees/spread/impact evidence fornetclaims;otherwise10/25/50bpsoneway scenarios are illustrative. No borrowedshortnetclaim. Diagnose sector,market,beta/liquidity exposures using onlysupportedpastdata;no post-resultneutralization. Reversal'shighercostburden may eliminate anygrossincrement.

Oneprimaryhypothesis/horizon/universesize/weightpair. Exposedhistoricaldata may motivate this fixeddesign or testsoftware;no historicalperformance backtest or optimization was run here. Newly capturedforwardsourcefacts remain distinct from futureprecutoffpredictions and lateroutcomes. Freeze this proposal before anyapplicablefuturedata/performanceaccess;any change requires a newversion and exposuredisclosure,not rewritingpriorhistory. No livecomparativemetricview duringcollection beyond the predeclaredlimitedreview. A nullresult retires thiscandidate;no automaticwindow/modelsearch.

This is ready forhumanmethodologyreview,not scientificoperationalreadiness. Permission,complete sourcedelivery,independent qualification,protocol/start/censor/quality review,separatecapture/forecastrecording andscheduler approvals remain missing. The best interpretation of a2-yearwindow may be an honest,wide uncertaintyinterval;the0.005increment is not realisticallywellpowered under the scenarios.
''')
 report(B/'SOURCE_ACCESS_FEASIBILITY.md','''# Source access: useful routes,unresolved entitlement

Prior sealed receipts establish that NSE bhavcopy/PRarchives,datedcirculars and one datedmastercapture were downloadable. They do not establish unrestricted automation or complete forwardmembership/action/terminaldelivery. The priorhistoricalqualification remainsFAIL. No market/history recovery or genuineautomatedcollection ran here. Four design-only documents(two primarypapers,two currentpolicypages) were downloaded withactualUTCtimes,URLs,rawbytes andSHA256 in `design_source_receipts.json`.

[NSE terms](https://www.nseindia.com/static/nse-terms-of-use) restrict systematic automated websitecollection,copy/storage/distribution and use. The [research disclaimer](https://www.nseindia.com/static/nse-disclaimer) describes conditional freeaccess for eligible institutions/recognizedresearchorganizations,aggregate2GB andpossibleNDA/reporting requirements;research-purpose eligibility for thisprogram isUNKNOWN. Publiclinks/downloadbuttons are not automation/use/redistributionpermission. No rate-limit,login/cookie oraccesscontrolworkaround is proposed. The exact permitted use/delivery/retention,source-specific writtenentitlement and institutionaleligibility must be established first. No unpaidroute is falsely certified complete or legallyentitled.

Needed officialsource documentation:completeinstrument/status master semantics,stabletoken/ISIN/series mapping,publication/correction policy,actualsessioncalendar,actionandamendment scope,listing/suspension/removal notices,share/cashmerger/delist entitlements and finalimplementation receipts. A narrower capturedprice list does not prove a complete candidatepool. Sourceabsence is not complete no-action/no-exitproof. Free access to some documents does not show that allmandatoryfields can be obtainedforzero cost.

100vs50:both require the same fullmaster/statusscope and usually the sameCMdailyfile;halving analyticalnames need not halvebytequota or permissionburden.100 broadenscross-section and reduces concentration;50 may simplify individualactionreview but increasesnoise/sectorconcentration and changes thequestion. Choose100 before anyreturnsanalysis;do not fall back to50aftercoverage/performancefailure. If100complete evidence cannot be secured,block thisstudy and make a newproposal,not a quiet survivor universe.

Proposed futureunapprovedbudget:zero paidpurchases,up to100explicitrequests/session,32MB/session and≤2GBaggregate downloadedbytes (includingduplicates/retries),or the tighter actualentitlement. At~1MB/session,~575sessions through a2.3-yearprogram use~575MB beforemasters/notices/revisions;at4MB/session thebasealreadyexceeds2GB. These are scenarios,not measured delivery sizes orgrantedquota. Allrequests need anapprovedplan;stopbeforebudgetlimits.403/429stop/no retriesorproxybypass. A separatelypermittedinstitutionaldelivery could resolve access,but no sourcecontract,paidaccount or externalmessage was initiated.

Late/missing/partial/malformed responses stayrawandquarantined withactualclocks. Correctedrecords appendversionlinks and cannot rewrite oldforecasts. Source-qualityfailurebeforestart delaysreadiness independentlyofreturns;failureafterstart countsagainstfixedscheduledcoverage. Detailed dataquality monitoring is outcome-blind. There is no activecollector,recurringjob or networkingtransport in theinactiveimplementation.
''')
 report(B/'UNIVERSE_AND_IDENTITY_POLICY.md','''# Dynamic as-of100,identity and exit policy

Use a complete captured ordinaryfullypaidNSEEQpool;never use today's survivors ordrop securities because oflater outcomes. The immutablemonthlyselectionreceipt binds100stableIDs,the selectionsession and evidencehash. Top100 ranks only past60-sessionpositive-sharemedianINRturnover≥₹20million;tiesusestableID. Firstsessionofmonth is determined from reviewedactualNSEsessions,includingspecialsessions,not weekdays.252listingseasoning needs datedauthoritativehistory/canonicalcounts at thefuturedecision;synthetic `listing_sessions`flags are fixtures,not proof forrealstocks.

Withinmonth,the same100selectedIDs stay in accounting. Newlyknown,effective suspensions/delistings/nonEQseries reduce dailyadmission withoutreplacement. A future-effective event doesnot alterearlierstate. Effectiveversions/ties withconflictingidentity,duplicatesymbols/sharedactiveISIN orunreviewedchanges quarantine. Historicalrenames preserve stablelineage. ISIN is a changing security/unitidentifier,not anissuerID;temporaryissuance/partlypaid codes mustnot bemerged with fullypaidshares byname.

RawTRlevels require complete supportedcash/shareactionchains available as-of. Theprototype refuses mixedISIN/unittransitions in the60-sessionwindow rather than rescaling them. Dividend/splitlabelhandling is exercised synthetically;rights/merger/terminalcomplexities stayUNKNOWNunlessqualifiedexplicitentitlements exist. Complete status/action/exit scopes cannot come fromtradeabsence,positive-notices-only orcallerbooleanclaims. A realreview must bind complete rawsourceversions;none is performed here.

Outcomeeligibility is never hindsight selection. ForecastIDs/cohort/scoreversions are frozenbeforeentry. Match baseline/challenger on identicalobservablelabels,retain allpreselecteddenominators,and report omissionsbycause. Unknownterminalpayoff becomespending/censored perthe5-sessiongrace,neverzero/lastprice. An explicitlydocumentedzeroentitlement can be represented aszero;theabsenceofevidence cannot. Lateknowncash/conversion remains a revisionsensitivity afterfirstprimaryterminalassessment. Source/calendarrevisions affecting endpointidentity quarantine ratherthan silently moving thehorizon.

No prioroldlisting/master/priceversion has been certifiedbythisprospective policy. The2022bridgefailures and long-horizonprotocol remain unchanged;only fullypermissionednewcapture could establish futureas-of evidence.
''')
 report(B/'COLLECTOR_AND_EVALUATION_DESIGN.md','''# Reused inactive collector and new synthetic evaluation layer

Reuse exact sealed `research/rama_readiness_program/v1/collector.py`,itsvalidation/common helpers and acceptedRank reviewharness through privately loadedmodules. Only their output-root globals are rebound to thisnew additive laboratory;their sourcebytes and allold stores remainunchanged. `reused_implementation_manifest.json` bindsthehashes. This is an explicit newQAprocessingharness,not inheritedproductionacceptance. No unrelated secondarchive/schema was created.

The reusedcollector persists immutablecontent-addressed rawBLOBs and requestintents,then atomicallycommits hash-linkedmanifest+acknowledgement. OnlySYNTHETIC_QA/RETROSPECTIVE_EXPOSEDclasses are accepted;forwardclasses,operationaldestinations,symlinks,clientclocks,networkacquisition andpredictionrecording APIs are denied. Preparedintent/crashrecovery isbounded;retry preservesfirstobservedtime and eventhash;changedrequestbytesconflict. SQLtriggers and hashchains detectordinarytampering,not allprivilegedrewrites orphysicalmediafailure. No daemon/job/poller exists.

New `archive.snapshot` adds strictas-ofversion projection:allrequiredmaster/bar/action/status/exit/calendar exports and exact synthetic-scope receipts;rawSHA256 verification;currentroot/amendmentlineage;quarantine ofbranches/ambiguous orpartial/staleexports;consistent shards;strictavailabilitybeforecutoff. Large syntheticbatches are explicitsecurityshards belowtheold2MB/filecap. Fullsourcecompetence is notinferred fromsyntax orcompletenessflags. Realentitlement/scope qualification remainsunimplemented/inactive.

New `evaluation.py` implements the fixed26-levelbaseline/reversalcontract,deterministic source/library/modelbinding,monthly100receipts,dailyknownstatusgates andmatchedrankscorecohort. It emits a validated immutableforecast/evidenceschema,refusesrealdata classes and binds sourceevent/bodyhashes. It omitsfuturebarsandneverfitsamodel. Monthlycohorts cannotbe replacedbylaterliquidity. Missingcomplete/identity/unit evidence denies orquarantines beforebotharms.

Syntheticforecast/outcome receipts are stored using the sameinactivearchive as typedQAstatusdocuments,not agenuinepredictionledger. StablepredictionIDandreceiptkeys make retry/restartidempotent. `mature` examines no outcomepricesbeforeendpointclose orlate-sourceavailability;explicitshare/cashentitlements,labelcalendaridentity,pending/censor andfirstterminalprimaryselection preserve corrections. DatepairedSpearmanIC,20-sessionblockuncertainty,fixedstride5 andfinalcoveragegates are implemented. Weightturnover/cost arithmetic counts anentering20%-capitalsleeve;it doesnot executeorders,simulatebrokerfills orclaimnetPnL. Complexrealcash/rights/mergerqualification andfutureapprovedcollectortransport stillblockproductionreadiness.

Syntheticcalendars/prices/securitypaths are invented testfixtures andclearlymarked. They exercise software,not historicalornewforwardperformance. Currentreceiverclocks are preserved inrawQAintents;test-onlyfutureclockinjection checks lateamendment exclusion and nevercreatesreal-observationclasses. Finalmodelbinding hashesinclude newcore,exactreusedcollectorsource andnumerical-libraryversions. Initialdevelopmentfixtures are preservedseparately;final_synthetic_*bind finalcode.

Three immutableclasses of evidence remain distinct:exposedhistoricaldevelopment,permissionednewforwardsourceobservations,and separatelyauthorizedprecutoffpredictions/latermaturedoutcomes. Neitherhistoricalfixtures norcapturedsourcefacts becomeprospectivepredictions automatically. No genuine sourcecapture/prediction/outcome was recorded.
''')
 scenario_rows=[r for r in scenarios() if r['assumed_effect']==.005]
 rows='\n'.join(f"| {r['case']} | {r['assumed_daily_paired_IC_sd']:.2f} | {r['design_effect']} | {r['missing_fraction']:.0%} | {r['effective_date_expectation']:.1f} | {r['normal_approx_MDE80']:.4f} | {r['total_years_to_final_fixed_sample']:.2f} |" for r in scenario_rows)
 report(B/'STATISTICAL_RUNWAY_SCENARIOS.md',f'''# Conditional runway,precision and power

`runway.py` reproduces allcalculations;`runway_scenarios.csv` containsassumptions andoutputs. None is fitted tofuture or newlybacktestedperformance. Assume250actualsessions/year;actualdatesdepend onNSEcalendar,startapproval,sourcepermissions,listing/action/identitycoverage andquality. A fixedscore hasno trainingrunway or annualsplitreservation.26featurelevels fitwithin60liquiditysessions,sofirstdecision isabout62sessionpositionsplus0–21monthlyalignment,not26days. A missing252listinghistory orotherqualification canblock thisentireestimate.

1. **Dataquality:**30–90calendardays ofoutcome-blind capture/scope/correction/restartmonitoring.≥20cycles,≥99%objects,≥95%completescope and0unresolvedcriticaldefects. Passingdoesnotestablishalphaor100qualifiedstocks.
2. **Initialsignalassessment:**after126scheduledforecastdates andfinal5-sessionlabel+5-sessiongrace;about(62+125+9)/250=0.784years beforemonthlyalignment,roughly9–11months afterauthorizedcapture undergoodcoverage. Require110usabledates and20preschedulednonoverlapobservations. Reportwide descriptiveuncertainty only,no efficacystopping ortuning.100stockreturns do notmake12600independent tests.
3. **Formal fixedwindow:**after504scheduleddates plusmaturity,about2.30–2.55years including0/21/63quality/alignmentdelays inthescenarios. Require450usable,200ineachhalf,90stride5,95%outcomecoverage andtheothergates. Conservative20%missingnessfails and yieldsBLOCKED;2.55years isonlywhenaninsufficient-evidencedecisioncouldoccur,notavalidpositiveanalysis. No performance-basedextensionisallowed.

| Scenario | AssumeddatewiseΔICSD | Design effect | Missingdates | Effective dates | Approx80%powerMDE | Fixed-windowyears |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{rows}

TheseSD/dependence values are sensitivity assumptions,not estimatedstandarderrors orconfidencelevels. `n_eff=usable_dates/design_effect`,andnormalapproxMDE=(1.96+0.842)×SD/√n_eff. Design effects6/10/20 allow5-sessionoverlap plusadditionaltemporal/market/sector dependence;actualblockuncertainty may differ orbe unstable. Breadth100/80 andillustrativewithin-datecorrelations.02/.05/.10 give simpleequicorrelationbreadthproxies33.6/16.8/9.0;theseare not multipliedinto timeN or treatedasmeasuredstockindependence. Their impactisalready representedbytheSD/dependencescenarios;double-countingwouldinventprecision.

AtΔ0.005,the requiredschedule counts areapproximately7139,34884and176600dates at80%normalapproxpower. Those mechanicallyimplydecades orcenturiesunderstationarity,which isnotaplausibleresearchpromise. Thecorrectconclusionisthat thissmallincrement isnot wellpowered inthenearterm,andwaitingcenturies isnot adefensibleplan. Theassumed.01/.02effects are reportedasafixedsensitivitygrid,not selectedtoforceashortanswer. EvenoptimisticMDE~.019iswellabove.005;thebaseMDE~.042islargeragain. Aroundtwo years canproduce validlimitedevidence orruleoutlargeeffects,butcannotguaranteemeaningfulprecisionatthechosenminimum. Minimumsamplegatesarenot a powerproof.

The5-sessionlabel lowersoverlaprelative10/20andmatchesweeklyreversal,butdailyforecasts stillsharelabels;rebalancingfivesleeves isnot fiveindependenttimehistories. Costs arealsohigherrelative toshortholdingreturns:10/25/50bpsoneway implies20/50/100bpsroundtripfora fullyturnedoversleeve,beforefeesorimpact. Actualturnover/ADV/sectorconcentration mustbediagnosedwithpastqualifieddata. ICpowerdoesnotdemonstratenetreturnpower;noannualizedreturnisprojectedfromIC.

Oldlong-horizonstudy remains7.208–8.292years. Newstudyaccelerates a distinctfixedscorequestionprimarilybyremovingfitting,longlookbackandchronologicaltrainingreservations;itdoesnotlaundertheoldstudy,givefreeindependenceorsupportneartermalphapromises.
''')
 report(B/'APPROVAL_AND_ACTIVATION_CHECKLIST.md','''# Review is ready; collection and prediction recording are not authorized

Separatehuman decisions are required for:(1)source/institutionaldataentitlement,permittedresearchpurpose,automation/retention/redistribution/delivery andquota;(2)this newscientificprotocol,oneprimaryhorizon100-namepool,fixedscores,start/quality/censor/missingness rules,predeclaredpreliminaryview/finalwindow andexposurehistory;(3)forwardsourcecaptureinstruction binding exact reviewedcode/destination/requestplan/clock/budget/stopconditions;(4)review/testofrealtransportandcomplete-source qualification;(5)separateresearchforecast/outcomerecording authority withprecutoffmodel/evidencebindings andoperator monitoring;(6)anyrecurringschedulerwithanexplicitjobhash,scope,limitsanddisableprocedure. NonegrantsRAMARankregistration/approval/passive/genuineactivation,tradingoraccounts.

Mechanical prerequisites:allproposal/code/library/inputhashes match;OFFunlessseparatelyauthorized;read-onlypriorseals/genuineledger unchanged;receiverclockbounded;allsource/identity/series/units/actions/exitscopesqualified;60d-2liquidityand252listingage;fixedmonthly100 anddailyadmission;immutableprecutoffforecast;properendpoint/maturity/censor;complete scheduledcohortdenominators;idempotentrawandreceipttransactions;recoverywithoutclockbackfill;noambiguousamendmentbranches;budgets/403/429stop. Testsdo notcreatepermissionorcompleteevidence.

No actualcapturestartD0 orforecaststartS0 isfilledin. Thefirstquality/startreviewmustuseonlysourcequality/evidence,notreturns. Sourcefailurebeforestartdelaysreadiness;afterfixedstartitcountsagainstscheduledcoverage. A sourcequalitypassisnot predictionauthorization. Futurefirstobservations cannotbebackdated totodayoroldarchive dates. Oldexposedfilesremainexposed.

Safe-disableforafutureapprovedresearchprogram:stopnetworkattempts/forecastappend;suspendrecurringjobs;preserverawbytes,intents,acks,versionlinks,forecast/outcome/censorrecords andcurrenthead;retaincounter/quota state;resumeonlyafteridentity/clock/scope reviewandexplicitinstruction. Do notrewindprimaryassessment,promoteQAclassesorreuseapprovalsacrosscodeversions. No such liveprogramorjobexistsnow.

Nextdecision:reviewthisdistinctprotocolandthe feasibilityofobtainingcomplete,permissionedforwardevidence,specificallyacceptingthewidepowerlimits,beforeauthorizinganycapture. Areviewdecisionisnotaregistrationoractivationevent.
''')
 report(B/'FINAL_RESEARCH_READINESS_DECISION.md','''# ACCELERATED_PROTOCOL_READY_FOR_HUMAN_REVIEW

The newscientificdesign is fullyspecified asaproposal:one5-sessionreversal increment,fixedrankbaseline/challenger,as-ofdynamic100,no fitting/tuning,immutablecapture/forecast/maturity contracts,matcheddateIC,dependence-awareuncertainty,predeclaredsample/coverage/cost/stoprules andconditionalmilestones. Theconfiguration/sourceclosure issealed inPROPOSED_INACTIVE_AWAITING_REVIEW. Existinglong-horizonprotocol,negativevolumeV1,failedhistoricalbridge andalloldreports remainunchanged.

Thisverdictisreadinessforhumanreview,not scientificprospectiveoperationalreadiness. Source-use/automation/retentionentitlement,completeofficialstatus/action/exitdelivery,independentreal-sourcequalification,scientific/start/censorreview,forwardcaptureauthority,researchpredictionrecordingauthority andschedulingapproval areallmissing. No realcollectortransportorproductionforecastentrypoint isenabled. Do not startfrompublicdownloadability alone.

Dataqualitycouldbeassessedin30–90days;limitedsignalassessmentroughly9–11months;afixedformalwindowroughly2.3–2.55yearsafterafutureauthorizedstartunderassumptions. Datafailuresmaydelay/block. Thewindowdoesnotprovide80%powerfora0.005incrementunderthescenarios;conservativecoveragefailsoutright. Inconclusiveornegativeevidenceisausefulallowedresult,notaprompttotuneorclaimalpha.

Onlysyntheticsoftwareexerciseswereexecuted. Thereare0newgenuineforwardsourceobservations,0genuinepredictions/outcomes,0model fits,0newmarketperformancebacktests and0newalphaevidence. No strictAX2orlong-horizon resultisreplaced. No follow-uprepair/search/acquisitioncycleisstartedautomatically.

Nextpracticaldecision:whetheranindependentscientific/operatorreviewshouldapprove thisexactnewprotocolandpursueanexplicitlypermissionedsourceplan,withthepowerandcoverageconstraintsfullyaccepted. Actualcapture/recording/schedulingneedseparateinstructions.
''')
 # Detailed tests and final preservation are written by seal.py after all
 # scratch executions. No old artifact is updated by this report generation.
 print(canonical(dict(rank='READY_FOR_INACTIVE_REVIEW',X='ACCELERATED_PROTOCOL_READY_FOR_HUMAN_REVIEW',real_alpha_evidence=0)))
if __name__=='__main__':main()
