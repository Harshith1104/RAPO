"""Additive human-decision reports. No state-changing system operations."""
from review_checks import *
import re

TERMS='https://www.nseindia.com/static/nse-terms-of-use'
POLICY='https://nsearchives.nseindia.com/web/sites/default/files/inline-files/NSE_Data_Sharing%26Usage_Policy.pdf'
SEBI='https://www.sebi.gov.in/sebi_data/attachdocs/dec-2024/1734693561713.pdf'
INIT='https://www.nseindia.com/static/research/research-initiatives'
CAT='https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20list%20under%20NSE%20Data%20Sharing%20Policy%20for%20Research%20and%20Analysis_20250728.pdf'
REPORTS='https://www.nseindia.com/all-reports'
MASTER='https://nsearchives.nseindia.com/content/circulars/MSD60315.pdf'
SEC='https://www.nseindia.com/static/market-data/securities-available-for-trading'
ACT='https://www.nseindia.com/companies-listing/corporate-filings-actions'
ANN='https://www.nseindia.com/companies-listing/corporate-filings-announcements'
CIRC='https://www.nseindia.com/resources/exchange-communication-circulars'
CAL='https://www.nseindia.com/resources/exchange-communication-holidays'

def clean_prose(body):
 # Only English prose prefixes; leave hashes, identifiers, paths and units intact.
 words='has about alignment authoritative beyond calibration evaluation for full grace intended least most normal not offset overlapping rounded sealed separate sided stride then around how selected supported current with The and but horizon monthly pre produces recomputes without approximately order paragraph permit section top actual Applying Selecting gives holding imply interleaved median than bounded despite only qualified spending are remains roughly Base'
 body=re.sub(r'\b('+ '|'.join(words.split()) +r')(?=\d)',r'\1 ',body)
 body=re.sub(r'(\d)(years|months|days)\b',r'\1 \2',body)
 return body.replace('SEBI20December2024','SEBI 20 December 2024').replace('discontinued8July2024','discontinued 8 July 2024').replace(']( https://','](https://').replace('nse-terms-of-use )','nse-terms-of-use)')

def report(folder,name,body):
 with (folder/name).open('x') as f:f.write(clean_prose(body.strip())+'\n')

def main():
 binding=read(A/'candidate_binding_review.json');power=read(B/'independent_power_and_timeline.json')
 old=ROOT/'outputs/rama_rank_inactive_authorization_review/v1'
 preview=old/'external_record_preview_NOT_SUBMITTED.json'
 proto=binding['protocol_hash'];processing=binding['processing_hash']
 checks=read(A/'focused_review_checks.json')
 verdictA='READY_TO_REQUEST_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION'
 verdictB='PROTOCOL_REVISION_RECOMMENDED_BEFORE_APPROVAL'
 report(A,'REGISTRATION_DECISION_REVIEW.md',f'''
# {verdictA}

An external administrative INACTIVE record for the unchanged, independently accepted candidate 9 is appropriate for a separate human authorization decision. No registration has been executed. The proposed action is deliberately limited to one exclusive-create record outside every runtime registry, configuration and genuine store. It provides an inventory/audit record, not a working registered genuine entrypoint.

The read-only review revalidates the existing payload through `research/rama_readiness_program/v1/rank_entrypoint.py::review`, exact candidate closure, parent/science/recorder equality, independent acceptance identity and OFF controls. `candidate_binding_review.json` retains all 95 code and 13 data pins. The existing external preview remains an unsigned, unsubmitted proposal with no authority or actual registration date.

The active registry is an immutable data dependency of candidate 9. Replacing it would invalidate the accepted closure. An external record avoids that mutation; it does not make candidate 9 eligible for genuine writes. Its inherited `research/safety_b493/adapter.py::SafetyRecorder._approved` still raises `UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN` after base approval checks for non-QA use. There is no review command that registers or activates it. Search of current runtime source found no consumer of the external preview; this is a bounded static observation, not acceptance of an unspecified future integration.

The proposed record introduces no scientific, feature, model, universe, outcome, censor, calendar or processing change. A future genuine registered-entrypoint closure would require its own explicit authorization, immutable identity and independent acceptance if any pinned dependency changes. No new candidate or guard bypass is proposed here.

Decision materials: `GATE_BY_GATE_APPROVAL_MATRIX.md`, `EXACT_AUTHORIZATION_REQUIRED.md`, `REGISTRATION_RISK_AND_ROLLBACK.md`. Evidence: prior acceptance `outputs/rama_rank_candidate9_acceptance/v1/candidate9_acceptance_verdict.json`, prior operator/guard/entrypoint decisions, and `evidence_manifest.json`. Exact reviewed preview SHA256: `{digest(preview)}`.

Verification: {checks['passed']} focused review assertions pass across both tracks; five synthetic guard probes never construct a recorder or ledger. The QA-flag branch check exercises actual inherited approval parsing with fictional proofs, not real authorization. Old 15 acceptance cases and 82 retained regressions are preserved evidence, not rerun or relabeled as this review's tests. See `focused_review_checks.json` and `PRESERVATION_RECEIPT.md`.
''')
 gates=[
 dict(gate='A Independent engineering acceptance',evidence='Candidate9 independent PASS: 15 mandatory cases,82 retained regressions; exact accepted subject and closure revalidate',prerequisites='Unchanged 95 code/13 data pins, libraries, model and parent/science definitions',satisfied='YES, scoped engineering only',unknown='No unrestricted security/live-source guarantee; unsigned receipts; post-observation changes not covered',role='Independent acceptance reviewer; no named person established',action='No action now; any new processing closure requires separately authorized acceptance',reversal='Keep inactive; supersede acceptance only with retained new evidence',verify='Subject hashes, scope, test evidence, seal and no operational authority'),
 dict(gate='B Inactive processing registration',evidence='Exact external unsubmitted preview; review-only payload validation PASS; action scope fixes a new external file destination',prerequisites='Explicit human instruction for this subject, one-file mechanism, authority reference, actual timestamp, exclusive creation and fresh drift check',satisfied='READY TO REQUEST; NOT REGISTERED',unknown='Human decision, designated executing authority and execution timestamp absent',role='Authorized operator/registration authority per prior approval matrix; individual not identified',action='Exclusively create outputs/rama_rank_external_inactive_registration/v1/registration_record.json as an external INACTIVE administrative record only',reversal='Append withdrawal/supersession retaining original; keep OFF and deny runtime consumption',verify='One new record only; exact subject/evidence/pins; actual authority/time; all operational flags false; registry/config/runtime/ledger unchanged'),
 dict(gate='C Scientific design/protocol approval',evidence='Revision4 scientific definitions and frozen Ridge/recorder match candidate9; current approval flags false',prerequisites='Separate scientific decision on frozen question, cohort, outcome/censor rules, power and real evidence readiness',satisfied='NO approval; compatibility YES',unknown='Scientific acceptance and approval evidence absent; engineering PASS is insufficient',role='Scientific reviewer per existing documentation; no named signer',action='Only after separate authorization, issue scoped scientific approval evidence under its reviewed protocol process',reversal='Withdraw/suspend authority prospectively; retain original approval and observations',verify='Exact protocol/model identity, scope/date/order and revocation status; no activation implied'),
 dict(gate='D Passive/source-data authorization',evidence='No current design/passive/first-signal/review acknowledgment; historical evidence limitations retained',prerequisites='Source-specific use/automation/retention rights plus complete identity/action/unit/status/calendar evidence and clocks',satisfied='NO',unknown='Entitlement, complete delivery, permitted research purpose, eligible user and real-source qualification',role='Data-entitlement owner and authorized operator per existing matrix',action='Separately authorize permitted source route, capture scope, namespace, destination, start and expiry; no capture now',reversal='Stop capture; follow agreed retention/deletion terms while retaining permitted audit evidence',verify='Provider entitlement, complete scopes, availability bounds, no trading grant, independent preflight'),
 dict(gate='E Genuine prospective prediction recording',evidence='Intentional inherited genuine guard denies; active-registry pin prevents simple repointing; no working genuine registered-entrypoint acceptance',prerequisites='A separately authorized registered-entrypoint design/identity and fresh acceptance for changed pins, scientific/passive approvals and exact proof bindings',satisfied='NO; concrete authorization/design barrier',unknown='Future closure, genuine adapter/registry integration and approved real evidence not established',role='Authorized operator plus independent acceptance/scientific roles within their separate scopes',action='Future separately reviewed recording authority only; no candidate9 code or registry change authorized here',reversal='Disable append path and keep OFF; preserve all ledger history',verify='Exact new accepted identity if applicable, denied cases, destination, start/expiry, commit-time proofs and genuine guard semantics'),
 dict(gate='F Recorder activation',evidence='OFF/paused configuration; genuine ledger MODE OFF; no scheduling/activation permission',prerequisites='All preceding relevant gates, explicit final operator instruction, future first signal, expiry, monitored clocks/calendar, restart/disable checks',satisfied='NO',unknown='Future approved activation process and live monitoring evidence',role='Authorized operator per existing documentation',action='Separate final activation only through a later accepted control path; no action now',reversal='Stop scheduling/append capability; apply approved OFF/paused controls; do not rewind ledger',verify='Independent observation of controls/ledger mode and absence of unintended writes; no automatic restart activation'),
 dict(gate='G Trading or deployment',evidence='All supplied missions exclude trading and broker/account operations',prerequisites='Outside this review; no authority or readiness assessed',satisfied='OUT OF SCOPE / PROHIBITED',unknown='No trading-readiness conclusion',role='No trading approver or entitlement established by this package',action='None authorized',reversal='No deployment exists to roll back',verify='No order, broker, account, position or production deployment mutation')]
 save(A/'gate_by_gate_matrix.json',gates)
 header='| Gate | Existing evidence | Prerequisites | Satisfied? | Unknown | Role | Exact state-changing action | Disable/reversal | Independent verification afterward |\n|---|---|---|---|---|---|---|---|---|\n'
 report(A,'GATE_BY_GATE_APPROVAL_MATRIX.md','# Seven separate decisions\n\nNo row grants authority to another. Roles are taken from prior approval matrices; no individual is invented.\n\n'+header+'\n'.join('| '+' | '.join(g.values())+' |' for g in gates))
 report(A,'CANDIDATE_BINDING_AND_SCOPE.md',f'''
# Exact accepted subject

| Binding | Reviewed value |
|---|---|
| Entrypoint | `research.safety_control_capture.adapter.SafetyRecorder` |
| Protocol canonical SHA256 | `{proto}` |
| Processing canonical SHA256 | `{processing}` |
| Protocol file SHA256 | `{binding['protocol_file_sha256']}` |
| Parent8 protocol canonical SHA256 | `{binding['parent_protocol_hash']}` |
| Parent8 processing canonical SHA256 | `{binding['parent_processing_hash']}` |
| Closure | 95 code pins,13 data pins; parent has91 code pins;4 additive control-capture modules |
| Frozen Ridge file SHA256 | `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1` |
| Scientific revision4 file SHA256 | `67e644c53eb5c300ef5c63706fd5292fac8e2186f87dfe3ef66ba03caa43e3d1` |
| Active registry file SHA256 | `3e1a96de89ad5110635e9b3a17942c24d51e9eabe35f3bd3075619f18ebe76af` |
| Candidate9 OFF config file SHA256 | `d18ab6cd166b25585cfc50883304348a71780800424e759f693b0a2e07f44acd` |

`candidate_binding_review.json` contains full source/data pins and current read-only validator results. Byte hashes and canonical hashes identify different representations and are not interchangeable. Candidate proposal `registered_at` is proposal metadata; it is not evidence of a registration event.

The independent verdict covers inactive candidate9 configuration capture, snapshot-receipt consistency and tested return validation/affected regressions. It preserves candidate8 semantics and frozen scientific/recorder definitions. It does not establish authenticated source signatures, future source completeness, live authorization, post-observation integrity, genuine operational approval, economic performance or trading readiness. The review harness is outside candidate9's accepted processing closure.

No scientific or processing definition has been amended. An external administrative record is the only proposed future registration scope; the currently bound active registry and registered scientific reference remain exact. The external record cannot supply the missing genuine registered-entrypoint mechanism.
''')
 report(A,'REGISTRATION_RISK_AND_ROLLBACK.md','''
# Bounded registration risks and disable plan

| Risk | Required constraint for a later authorized action | Disable/rollback and verification |
|---|---|---|
| Draft mistaken for authority | Explicit human instruction identifies subject, target and limited INACTIVE administrative purpose; retain instruction reference and actual event time | Reject unscoped/ambiguous instruction; leave record absent and controls OFF |
| Wrong bytes or stale acceptance | Revalidate full closure, model/science/evidence/config/registry hashes immediately before exclusive create | Abort on drift; do not adapt pins or reuse approval across identities |
| Active registry/config/ledger changed during registration | One fresh external destination; no active-registry replacement, recorder construction, runtime reload, hooks or other side effects | Stop action, retain failure evidence; independently compare preservation baseline; no ledger deletion or rewind |
| Administrative status becomes executable authority | Record must state INACTIVE, no scientific/passive/recording/activation grant; no runtime consumer introduced | Append dated withdrawal if needed; prevent consumption; require separate reviewed integration for any later consumer |
| False registration date or signer | Actual executing authority and actual timestamp from separately authorized event; no reuse of proposal date; no fabricated signature | Record correction by append-only supersession, preserving original provenance |
| Duplicate or conflicting records | Exclusive create; fail if target exists; subject-bound stable ID and exact preview references | Review existing record instead of overwrite; append clearly linked supersession only under later authority |
| Scope expands into genuine writes | Inherited genuine denial and OFF/paused remain; no guard patch or changed processing closure | No activation; future append path must have separately authorized disable controls and independent acceptance |

Before any future execution, a reviewer must confirm that the proposed external path still has no runtime consumer, all preconditions remain exact, and the operator can create precisely one file without callbacks. This mission accepts no unspecified registration service. Afterward, independently verify the new record's bytes/authority/time and compare active registry, configs, model, pins, operational files and genuine ledger to the pre-action state.

Administrative rollback means a retained, dated withdrawal or superseding INACTIVE record. It does not erase history or restore ledger bytes. Operational disable is already in force: recorder OFF/paused and deliberate genuine denial. For a future separately approved deployment, stop scheduler and append capability, use its accepted OFF/paused control path, and verify denial on restart. No current controls are changed by this review.
''')
 report(A,'EXACT_AUTHORIZATION_REQUIRED.md',f'''
# Exact later decision; no authorization executed

The human may separately authorize **exclusive creation of one external administrative INACTIVE candidate9 registration record** at:

`outputs/rama_rank_external_inactive_registration/v1/registration_record.json`

That target is absent at review. It is a proposed new destination, not an existing operational registry or an accepted genuine registration mechanism. The sole subject is protocol `{proto}`, processing `{processing}`, accepted entrypoint `research.safety_control_capture.adapter.SafetyRecorder`.

The later record must bind the unchanged preview at `outputs/rama_rank_inactive_authorization_review/v1/external_record_preview_NOT_SUBMITTED.json` (SHA256 `{digest(preview)}`), all subject/evidence pins and OFF config. The reviewed preview remains unmodified and `do_not_apply=true`. A future executed administrative record must be a distinct record with actual human-instruction reference, designated executing registration authority and actual event timestamp; no such values are supplied now. `proposed_action_scope_NOT_AUTHORIZED.json` describes the scope without executing it.

Suggested decision wording, for human consideration only:

> Authorize only one external INACTIVE administrative registration record for the exact candidate9 subject and preview identified in this review, at the stated new destination, after fresh binding/preservation checks. Record my explicit instruction reference, the designated registration authority and actual execution time. Leave the accepted candidate, active registry, scientific definitions, model, approvals, configs, genuine ledger and runtime unchanged. Grant no scientific, passive/source, genuine-recording, activation, scheduling or trading authority. Abort on any drift or existing destination.

This is a review draft, not an instruction issued by the user. Registration authority has not been identified by name. A later human decision must designate the responsible authority and reference; a later separately authorized executor must verify the single-file mechanism before use. No request for permission is being executed through a tool in this mission.

Scientific design approval, source entitlement/passive authorization, genuine recording authority, a separately accepted genuine registered-entrypoint closure, and final activation remain separate decisions. None is implied by administrative registration.
''')
 report(A,'FINAL_RECOMMENDATION.md',f'''
# {verdictA}

Recommend considering authorization of the exact one-file external INACTIVE administrative registration in `EXACT_AUTHORIZATION_REQUIRED.md`. It is ready as a human decision; it has not been authorized or executed. Candidate9 remains unchanged and unregistered operationally, with its scoped independent engineering PASS retained.

The action cannot replace `active_registry.json`, instantiate a recorder, create approval proofs, remove the deliberate genuine-write guard or activate a registered entrypoint. Scientific approval, source/passive authorization, genuine-entrypoint acceptance/recording authority and activation are absent. Trading remains outside scope.

All preservation and focused verification results are in `PRESERVATION_RECEIPT.md` and `focused_review_checks.json`; complete hashes are in `candidate_binding_review.json`, `evidence_manifest.json` and `completion_receipt.json`. No additional candidate9 engineering changes are justified by this review.
''')

 report(B,'REVERSAL_HYPOTHESIS_REVIEW.md',f'''
# Scientific review: revise before approval

Five-session reversal is a defensible hypothesis about temporary price pressure and liquidity demand; it is not established NSE alpha. [Lehmann's primary working paper](https://www.nber.org/system/files/working_papers/w2533/w2533.pdf) studies weekly reversal. [Lo and MacKinlay](https://www.nber.org/papers/w2977.pdf) show that contrarian profitability can also arise from cross-security lead/lag structure. These motivate rival mechanisms, not an India-specific effect size or net-return promise. Prior retained papers and retrieval receipts are included by hash in `evidence_manifest.json`.

The frozen proposal uses information through s=d−2: older momentum M=log(TR[s−5]/TR[s−25]) and reversal Q=−log(TR[s]/TR[s−5]). These are disjoint 20-interval and5-interval feature components. On the same pre-outcome cohort, baseline R0 is centred percentile rank(M); R1 is 0.5 rank(M)+0.5 rank(Q). Positive rescaling does not affect Spearman ranks, so the extra signal information is Q. No fitted coefficient, calibration or Ridge change is involved. Reversal's sign and equal blend are simple prior choices, not empirically established optimal choices. The older-momentum baseline is a transparent continuation control, but not an accepted learned NSE counterfactual; the study would answer incremental value over this specific weak/simple control only.

This is distinct from retired volume-surprise V1 and the long-horizon12–2 momentum/Ridge proposal in feature, horizon, model and cohort. It is not an undiscovered reversal idea or an independent validation of every past research choice. Prior 2017–2023 retrospective research and the negative V1 comparison are already exposed. No period from them becomes genuine prospective evidence. Only observations after a future approved freeze/start and contemporaneous capture could support the new question. There is one intended horizon, blend and universe, with zero tuning budget; changing them later needs a new version and independent evaluation reservation.

Timing is conservative in the written contract: exact official sessions, pre09:00 commitment before entry OPEN, d−2 features, max(first-seen,durable-commit) availability strictly before cutoff, and no missed-forecast backfill. Those are appropriate anti-look-ahead rules. Current tests are synthetic; they do not demonstrate real feed clocks, complete timely master/status/action scope or immutable human reviews.

Monthly selection must use the complete contemporaneous ordinary fully-paid EQ pool, not today's survivors, with60 compatible positive-volume/INR-turnover sessions and252 supported listing sessions. Current authoritative listing history can establish age without252 newly collected prices, only if its scope/calendar is supported. Known effective status removals without replacements and retaining later exits are sound principles. Missing terminal/action evidence must remain censored in denominators, never zero/last-price fill. Non-random censoring can still bias complete-case IC even at95% coverage; composition, cause and selection/censor sensitivity must be predeclared.

Focused contract review found three approval issues without modifying code:

1. `evaluation.py::make_forecast` recomputes60-session liquidity admission every day, then intersects the monthly100. A selected active QA name falls below the threshold and produces99 admitted names with the identical monthly universe hash. The written protocol explicitly gives daily status removals but leaves this daily liquidity policy unspecified. Decide whether eligibility is frozen monthly except defined safety exclusions or is re-screened daily; specify all daily exclusions and denominators before approval.
2. `evaluation.py::mature` sorts same-date actions by arbitrary event ID, multiplies shares for splits/bonuses and pays dividends against the current share count. Two fictional cases with identical action terms but reordered IDs give different label wealth. Define dividend pre/post-action share basis and economic event precedence, plus entry-day entitlement semantics (currently all entry-day action rows are skipped). This demonstrates an underdefined contract, not an observed market error. Complex rights/merger payoffs remain unsupported and must be censored or explicitly defined.
3. `archive.py::snapshot` hashes the complete scope-review body including `reviewed_at`; the forecast stores the snapshot hash and source-event references but not that review body. `review_for` produces it in memory and the demo does not persist every full snapshot/review. Before genuine use, require immutable retention of the exact approval/snapshot bytes so a hash can be independently reconstructed. This is a documented future readiness requirement; no storage repair is authorized now.

`synthetic_contract_review.json` contains the first two pure-function fictional witnesses: no archive, recorder, market performance metric, training or genuine event. A fourth operational feasibility issue is the legacy bhavcopy decoder versus current UDiFF delivery; see the source matrix. Resolve these in a future explicitly authorized protocol revision, with limited affected verification and a new seal, rather than treating current engineering tests as scientific approval.

The0.005 practical IC threshold has no demonstrated economic break-even mapping here. Label length is mechanism-motivated, but504 dates/sample floors are operational choices rather than a power justification. Keep predictive inference and economic value separate. See the independent power audit and cost/exposure review.
''')
 rows=power['scenarios'];small=[r for r in rows if r['assumed_true_delta']==.005]
 table='| Scenario | SD; design effect; missing | Usable; effective dates | 95% half-width | 80% MDE | Power at .005 / .01 / .02 | Scheduled dates for80% at .005 |\n|---|---|---|---:|---:|---|---:|\n'
 for r in small:
  same=[s for s in rows if s['case']==r['case']]
  table+=f"| {r['case']} | {r['assumed_paired_daily_IC_sd']:.2f}; {r['assumed_design_effect']}; {r['assumed_missing_fraction']:.0%} | {r['expected_usable']:.1f}; {r['expected_effective_dates']:.2f} | {r['CI95_halfwidth']:.4f} | {r['MDE80']:.4f} | "+' / '.join(f"{s['nominal_two_sided_power']:.1%}" for s in same)+f" | {r['required_scheduled_dates_80pct']:,} |\n"
 report(B,'POWER_AND_TIMELINE_AUDIT.md',f'''
# Independent power and timeline audit

**The fixed window is unlikely to answer the intended0.005 IC-increment question.** It can produce imprecise estimates, identify sufficiently large effects, document feasibility or rule out some larger effects. It is not a well-powered small-effect efficacy study. No new market backtest or empirical variance fit was performed.

`review_checks.py` independently computes n_usable=504(1−missing), n_eff=n_usable/D, SE=SD/sqrt(n_eff), normal95% half-width=1.95996 SE and MDE80=(1.95996+0.84162) SE. Nominal two-sided power at δ is Φ(−1.95996−δ/SE)+1−Φ(1.95996−δ/SE). Inputs are the proposal's explicitly assumed date-level paired-IC SD/design-effect scenarios, not future variance estimates. This calculation reconstructs its MDEs and adds precision/power at three effects.

{table}
Normal test power is approximate, not exact power for the sealed20-session circular bootstrap. The compound positive rule additionally requires mean≥.005 and positive halves, so these numbers are optimistic ceilings within this approximation. The conservative scenario also fails coverage and cannot yield a qualified efficacy decision even if its nominal test rejects. Base10% missingness lies on the unscorable-date boundary; random/clustered losses, stride and per-half requirements can make it fail. Actual integer ≥90% usable coverage means at least454 of504 dates; the separate450 floor alone is insufficient.

100 securities affect cross-sectional breadth and the noise of a single date's paired IC.504 scheduled forecast dates yield at most504 paired ICs, with about80–100 matched names/date; up to50,400 stock labels are not50,400 independent experimental observations. Expected effective time observations are79.8/45.36/20.16 under D=6/10/20. Five-session labels overlap, sector/market shocks link securities, adjacent portfolios recur, and regimes can persist beyond20 sessions. Stride5 offset0 reduces overlap but neither eliminates dependence nor supplies five independent sleeve trials. Missing gaps must remain in resampling.20-session blocks and stationarity are unvalidated assumptions; nonstationarity makes extrapolated decades/centuries to achieve power scientifically implausible.

The non-overlapping20/5 feature windows do not eliminate target overlap. Cross-sectional rank IC is a date-level statistic; stock count, label count and n_eff must always be reported separately. No significance does not establish no value. A negative point estimate with a wide interval is not evidence of absence. The sealed `NULL_OR_NEGATIVE` branch can be triggered by mean≤0 alone; a revision should distinguish negative estimates, an upper confidence limit below the practical threshold, and intervals too wide to decide.

Milestones reconstructed from documented assumptions (250 sessions/year; not fixed calendar dates):

| Milestone | Independent reconstruction | Meaning and conditions |
|---|---|---|
| Quality |30–90 calendar days;≥20 scheduled cycles;99% expected object receipts;95% complete cycles;0 unresolved critical defects | Outcome-blind delivery/clock/restart readiness only; no alpha.20 independent zero-failure cycles give only about86.1% one-sided95% lower reliability, not proof of99% future reliability; object/cycle failures may be correlated. |
| First forecast |≈62 session positions for60 liquidity observations through d−2, then0–21 monthly alignment | Quality may overlap warmup;26 feature levels do not dominate. Requires authoritative252-session listing age and complete source scope. |
| Preliminary |(62+125+9)/250=.784 years; +21 alignment=.868 years |≈9.4–10.4 months, appropriately rounded9–11;126 scheduled dates,≥110 usable and≥20 fixed stride5; descriptive only, no tuning/efficacy stop. |
| Formal |(62+503+9)/250=2.296 years; +21=2.380; +63 scenario delay=2.548 |504 scheduled dates plus final maturity/grace.2.55-year conservative outcome may be BLOCKED. No post-result extension. |
| Original long design |528/250+2+3+24/250=7.208;549/250+1+2+3+24/250=8.292 years |255 warmup positions +249 training spacings +19 initial label offset +5 initial grace=528; monthly alignment21, annual alignment0–1, validation/calibration2years, evaluation3years, final labels/grace24. Initial/final label terms concern different cohorts, not material double counting. |

Quality and warmup may run together after a future authorized start; do not automatically add the full90 quality days again. If quality/rights are delayed, take the later valid start plus the actual monthly alignment. Permissions, protocol revisions, absent listing history, late actions and source gaps can delay or prevent every milestone indefinitely. These are conditional earliest planning ranges, not approval or promised completion dates.

For future human consideration: decide whether the objective is a fixed-budget estimation/feasibility study with an explicitly accepted precision target, or a confirmatory test of an economically justified small increment. For the latter, justify the effect size economically, then establish a defensible variance/dependence basis and feasible sample reservation before approval. An authorized, outcome-blinded variance/coverage pilot with a predeclared cap and non-efficacy adaptation could inform a separate version; using it to choose the winning signal or counting exposed pilot results as untouched confirmation would invalidate that separation. Do not merely raise the target effect to manufacture a short study. No revision, pilot or new collection is executed here.

Machine-readable calculations: `independent_power_and_timeline.json` and `independent_power_scenarios.csv`. The sealed prior protocol/runway remains unchanged.
''')
 report(B,'TRANSACTION_COST_AND_EXPOSURE_REVIEW.md','''
# Economic relevance and exposures

A positive incremental rank IC would be predictive evidence, not net alpha. The protocol's0.005 threshold has no established mapping to expected rupee returns, capacity or break-even costs. Five-session horizons concentrate turnover and make gross weekly reversal especially sensitive to entry-price feasibility, spreads, auctions, taxes, fees, impact and corporate-action timing. Official OPEN/CLOSE reference labels are defensible statistical outcomes; they are not guaranteed fills.

Five interleaved20%-capital sleeves, each holding20 equal-weight longs for five sessions, imply1% total-capital weight per stock in one sleeve. At reference capital₹1m, that is₹10,000 per stock/sleeve; duplicate holdings can accumulate across sleeves. A fully replaced sleeve has0.4 total-capital absolute buy/sell turnover. Applying10/25/50bps one way gives4/10/20bps total-capital cost for that replacement, or20/50/100bps round trip relative to the sleeve's own capital. These are arithmetic sensitivities, not measured costs or a full net-performance simulation.

`evaluation.py::sleeve_cost_sensitivity` computes weight turnover only. Its first call from an empty portfolio charges the entry; repeated calls require correctly matched previous sleeve holdings to account for later exits. It does not implement priced fills, consolidated five-sleeve accounting, cash/action entitlements, forced exits, dated charges or impact. No executable cost evidence has been established. A future revised economic diagnostic needs those accounting definitions and dated evidence; otherwise label it illustrative and prohibit net-alpha claims.

The1%-of-past-ADV20 limit is a planning guard, not proof of liquidity. The universe's₹20m median60-session turnover floor differs from actualADV20 and cannot guarantee future participation, fills during suspensions or opening-auction capacity. Unknown volume units or share changes invalidate comparisons. Selecting100 rather than50 can reduce concentration/noise but does not remove the need for full-market source rights or complete pool evidence.

The baseline and challenger share dates, admissions, outcomes and ranking operations. Both can load on market beta, sectors, size, liquidity and volatility; reversal can alter those exposures. A long-only top20 sleeve is market-exposed and does not represent a hedge-neutral realization of IC. Shared market moves need not cancel cross-sectionally when beta differs. Sector leadership, liquidity provision and cross-security lead/lag can explain an increment without stock-specific inefficiency.

Before any economic interpretation, predeclare supported sector/size/beta/liquidity diagnostics using past data, comparisons with the same universe/baseline and censor/exit composition, and the availability of each exposure field. Current synthetic framework does not establish a complete real exposure dataset. Do not add adaptive neutralization, short borrowing, new universes, alternate horizon searches or signal tuning after observing results. A neutralized challenger, if desired, would be a separate future design and test reservation.

The scientific reviewer must decide whether a predictive-only estimation result is worth its cost and time. The current proposal does not justify a claim that the study will establish tradable value.
''')

 matrix=[
 dict(dataset='Daily prices and share volumes',official_url=REPORTS,specification='CM-UDiFF Common Bhavcopy Final(zip); OHLC,traded share quantity,turnover,series,ISIN/instrument identifier,trade date; exact current decoder needed',public_readable='YES catalogue, not verified complete downloadable delivery in this mission',automation_permission='NOT ESTABLISHED; website terms prohibit systematic/automated collection absent separately permitted route',api_license_permission='Obtain provider-approved delivery/use/retention terms; website publication is not an API grant',planned_frequency='One final full-market file per actual session; bounded correction checks only if expressly permitted',resource='Full file plus all retained versions/hash manifests; exact bytes and retry quota UNKNOWN',free_adequacy='Price/volume research catalogue exists; complete free automated route and eligibility NOT DEMONSTRATED',late_revision_rule='No substitute/fabricated bar; strict cutoff deny/abstain; append corrections with first-seen/commit and amendment lineage',unknown='Unit schema,current transport,file-completeness guarantee,release/version SLA,permitted frequency'),
 dict(dataset='Dated EQ master and identity',official_url=REPORTS+' ; '+SEC+' ; '+MASTER,specification='CM-MII-Security File(.gz),NSE-listed scope; circular MSD60315 identifies NSE_CM_security_ddmmyyyy.csv.gz; need dated ID,ISIN,symbol,series,instrument,listing/status/effective intervals',public_readable='YES catalogue and format circular; no market file fetched',automation_permission='NOT ESTABLISHED',api_license_permission='Confirm complete master/change route; paid master product exists but not purchased',planned_frequency='Pre-open current full scope or complete prior snapshot plus verified effective-change bridge, each decision session',resource='Whole relevant pool,versions,change bridge;100 selections do not permit100-name-only master scope',free_adequacy='Current/traded lists do not establish complete historical or pre-open membership; adequate free route UNKNOWN',late_revision_rule='Deny current snapshot if stale/partial; no present-day survivor reconstruction; retain old and new versions',unknown='Instrument exclusions,252-session listing-age support,suspended/nontrading pool,complete no-change attestation'),
 dict(dataset='Actual release/version timestamps',official_url=ANN+' ; '+REPORTS,specification='Announcement received/disseminated metadata where present plus exact attachment/body hash; source release time distinct from receiver first-seen/durable commit',public_readable='YES publication fields/catalogues, not guaranteed timestamps for every raw version',automation_permission='NOT ESTABLISHED',api_license_permission='Request revision identifiers,original/corrected bytes,metadata-retention rights and permitted receiver-clock route',planned_frequency='Timestamp each permitted receipt/commit; bounded amendment checks only as agreed',resource='Immutable manifests,clock uncertainty,original plus amended bytes; exact volume UNKNOWN',free_adequacy='Complete publication history/SLA not demonstrated; forward conservative receipt bounds could suffice where complete',late_revision_rule='Use max(first_seen,commit) for availability; straddled cutoff denies; never infer original publication from download or embedded date',unknown='Backdated replacements,missing old versions,timestamp accuracy,publication completion semantics'),
 dict(dataset='Corporate actions, announcements and amendments',official_url=ACT+' ; '+ANN,specification='Dated cash/share entitlement,ex/effective/record dates,ratios,ISINs,rights/merger terms and amendment parent; complete no-action scope',public_readable='YES public disclosure catalogues; complete normalized economic terms not established',automation_permission='NOT ESTABLISHED',api_license_permission='Provider must identify allowed attachment/export transport and research use; subscription alternative is not free entitlement',planned_frequency='Pre-open effective/action scope plus authorized new/amended disclosure capture and maturity review',resource='Attachments may dominate bytes;complete scope and versions cannot be bounded from observed top100 rows alone',free_adequacy='Free completeness,normalization and eligible use UNKNOWN',late_revision_rule='Retain originals;apply only supported timely versions;unresolved mixed units deny features;unknown payoff pending then censored',unknown='Dividend share basis,same-date action order,entry entitlement,amendment completeness,rights/merger payoff'),
 dict(dataset='Listing,delisting,suspension,identity changes',official_url=CIRC+' ; '+SEC+' ; '+REPORTS,specification='Complete effective status/listing/change coverage,stable ID links including nontraded/suspended/exiting names; symbol/name lists are positive facts only',public_readable='YES circular/current-list catalogues',automation_permission='NOT ESTABLISHED',api_license_permission='Ask for current complete master plus exhaustive effective changes/no-change proof under allowed terms',planned_frequency='Each pre-open decision plus permitted change notices;monthly selection from complete supported pool',resource='Full-pool snapshots/changes,not merely selected survivors;UNKNOWN bytes',free_adequacy='No demonstrated free complete status/identity delivery',late_revision_rule='Known effective suspension/delist/nonEQ removes from admission without replacement;keep existing forecast/exit accounting',unknown='Unannounced/stale status,gaps in notice set,complete negative scope,listing history'),
 dict(dataset='Action adjustments and terminal payoff',official_url=ACT+' ; '+ANN+' ; '+CIRC+' ; '+REPORTS,specification='Raw unadjusted bars plus supported action-entitlement chain and cash/share terminal outcome; close-out prices are not automatically investor terminal payoffs',public_readable='PARTIAL public positive disclosures; no single verified complete terminal-payoff source',automation_permission='NOT ESTABLISHED',api_license_permission='Written scope/entitlement plus complete economic terms;possibly issuer/clearing evidence in an agreed route',planned_frequency='For relevant changes/exits and label endpoint/grace;no unrestricted polling',resource='Manual qualification/reconciliation may dominate;bytes and complete scope UNKNOWN',free_adequacy='NOT DEMONSTRATED;critical completeness barrier independent of automation',late_revision_rule='No incompatible unit concatenation;no zero/last-price fill;after d+9 unresolved becomes primary censored;later versions sensitivity only',unknown='Delisting cash,merger conversion,rights value,settlement timing,all-action/no-action coverage'),
 dict(dataset='Actual trading calendar and special sessions',official_url=CAL+' ; '+CIRC,specification='Actual session IDs,opens/closes,holidays/special sessions and revisions,not assumed weekdays',public_readable='YES official holiday/timing and circular catalogues',automation_permission='NOT ESTABLISHED for automated retrieval',api_license_permission='Confirm permitted calendar retention/change delivery with source route',planned_frequency='Initial supported calendar and authorized amendments;explicit scope review each decision',resource='Small relative to bars/attachments but not measured here',free_adequacy='Public documents exist;automation and full effective revision service UNKNOWN',late_revision_rule='Quarantine conflicting calendar revision;do not shift outcome endpoints silently',unknown='Emergency closure/special session notification SLA and complete revision sequence')]
 save(B/'official_source_permission_matrix.json',matrix)
 mt='| Required source | Exact official catalogue/specification | Public readability | Automation / route | Capture/resource plan | Free adequacy / unknowns | Late or revised |\n|---|---|---|---|---|---|---|\n'
 for r in matrix:
  mt+='| '+r['dataset']+' | '+r['official_url']+' — '+r['specification']+' | '+r['public_readable']+' | '+r['automation_permission']+'; '+r['api_license_permission']+' | '+r['planned_frequency']+'; '+r['resource']+' | '+r['free_adequacy']+'; '+r['unknown']+' | '+r['late_revision_rule']+' |\n'
 report(B,'OFFICIAL_SOURCE_PERMISSION_MATRIX.md',f'''
# Source access remains blocked independently of science

Verified official documentation on2026-10-30. Public catalogues are evidence of published source families, not complete delivery or permission for this collector. No market file/API payload was requested. Seventeen bounded one-off documentation retrieval attempts through local Python timed out/failed without retries or bypass; exact receipts are retained. Primary pages/PDFs were readable through the web verification tool; `sources/web_verification_*.json` retains those extracts with actual capture times. Their hashes cover the retained tool representation, not original NSE response bytes or an authenticated publication clock.

[NSE website terms]( {TERMS} ) section9 prohibits systematic automated collection; section8 restricts copying/storage/distribution and simulation-related uses. A separate provider-approved route and purpose are necessary before collection. These terms do not prove that every negotiated research delivery is impossible. They do prevent assuming this public website is an authorized automated feed.

The [consolidated data policy]({POLICY}) requires scoped agreements/research routing and confidentiality arrangements; its research definition excludes trading/profit purposes. Eligibility of an alpha/predictability study, including hypothetical cost/sleeve diagnostics, therefore needs an explicit provider determination. Merely calling it non-commercial does not settle the issue. This mission grants no legal or contractual permission.

The [SEBI20December2024 circular]({SEBI}) paragraph3.1.2 provides up to2GB per researcher per year for eligible requested voluminous data needing no extra computation; larger or processed requests may attract cost-based fees. This is not a lifetime blanket entitlement or an automation license. The sealed program's2GB aggregate cap remains a stricter internal budget, unchanged here. Academic eligibility, exact applicable purpose, retention, corrections and quota treatment remain unestablished.

The [NSE research catalogue]({CAT}) identifies price/volume, security lists and bhavcopy archives in its public research basket. The [research initiatives page]({INIT}) gives a request-form route for academic/non-commercial research. Neither establishes this user's eligibility or complete future source scope. `DATA_PROVIDER_ENQUIRY_DRAFT.md` is precise and unsent.

{mt}
Current-format issue: the [reports catalogue]({REPORTS}) says legacy CM bhavcopy/common CSV was discontinued8July2024 in favor of CM-UDiFF Common Bhavcopy Final(zip). The sealed inactive validator handles the legacy header/ZIP format; a current-format real transport/normalization route has not been accepted. The [master circular]({MASTER}) documents the daily MII security-file family, but does not itself prove complete pre-open status/history/unit scope.

[Paid master](https://www.nseindia.com/static/market-data/paid-master-data) and [corporate-data products](https://www.nseindia.com/static/market-data/corporate-data-subscription) demonstrate separate delivery products, not free substitutes. No prices were accepted, service connected or subscription purchased. If the only adequate route requires fees or incompatible rights, pause the proposed free program rather than bypass restrictions.

Resource feasibility is unresolved: retained bytes = sum of full raw files and versions + attachments + manifests + any local duplication. Under a2GB whole-program internal cap, an approximately2.55-year program allows only order3MB per trading session before other retained material (decimal GB,≈637 session positions); this is a budget quotient, not an observed payload size. Provider-approved bounded sampling or specifications would be needed before claiming adequacy. Capture schedule/rate/retries must be explicitly permitted; the matrix describes requirements, not an authorized polling job.100 selected securities do not shrink the full-pool completeness burden.

Smallest access blocker: a provider-confirmed, zero-cost route permitting the actual user's stated research purpose, automation, raw/version retention and complete pre-open master/status/action/terminal scope. Public links alone do not close it. Exact current file/API delivery details that are not established are marked unknown; no guessed API endpoint is offered as a verified source.
''')
 report(B,'DATA_PROVIDER_ENQUIRY_DRAFT.md',f'''
# Draft only — not sent, signed or submitted

Intended recipient role: NSE Research / NSE Data & Analytics. The [official research page]({INIT}) lists a research application route and Data Seeking Request Form. User identity, institutional status, credentials and signature must be supplied by the human, if eligible; none is invented here.

Subject: Eligibility and zero-cost permitted delivery for prospective NSE equity predictability research

We seek written clarification before accessing a prospective dataset. Proposed study: one fixed five-session cross-sectional reversal increment against older momentum in a dynamically selected100-name ordinary fully-paid EQ universe. It would evaluate predictive rank correlation and hypothetical transaction-cost/exposure diagnostics. No broker connection, orders or live trading are proposed. Please determine whether this purpose qualifies under your research policy, including its trading/profit and simulation restrictions; we will not assume that a predictability/alpha research objective qualifies merely because no trades are executed.

The contemplated program needs around60 initial liquidity sessions, a supported252-session listing-age history, pre-open complete master/status/action/identity/exit scope, then504 scheduled forecast sessions plus final label/grace. It has an independent scientific revision pending and has not begun capture. Our current internal aggregate raw/version budget is2GB and purchase budget is zero; we understand the referenced SEBI allowance is per researcher per year under specified conditions, not a general automation grant.

Please confirm:

1. Applicant/institution eligibility, permitted project purpose and whether your non-commercial/research route covers these predictive and hypothetical cost analyses. What declaration, agreement or separate permission is required? We are not accepting or signing terms in this enquiry draft.
2. A documented permitted automated transport/API/export route, exact official URLs/specifications, authentication if any, frequency, concurrency/retry limits and authorized bounded correction checks. We need final daily CM-UDiFF OHLC/share volume/INR turnover and complete dated NSE-listed master information; we will not scrape a route whose terms prohibit automation.
3. Pre-open full ordinary-equity pool and effective status/identity/listing changes, including suspended, nontrading and delisted names; supported listing date/history and instrument/series exclusions; complete change/no-change and action/no-action scope. Do supplied masters establish these, or which supplementary source does?
4. Corporate-action announcements, attachment versions/amendments, ex/effective/record dates, dividend share basis, split/bonus units, rights/merger conversions, and verified terminal cash/share payoffs for every relevant exit. Which fields are complete and which require issuer/clearing evidence or manual review?
5. Source release/version/dissemination timestamps, file availability/completion semantics, correction lineage and original-version retention. May we retain exact immutable raw bytes, URLs, hashes, first-seen/commit timestamps, old and amended copies, derived eligibility/ranks and audit manifests? What retention/deletion rules apply? Historical publication times would never be inferred from later receipt dates.
6. Current calendar/special-session and emergency-change delivery, master/bhavcopy format changes, completeness guarantees and what response to use when a required source is unavailable or revised.
7. Whether all required delivery, version storage and internal derived analyses can be provided at zero cost within the applicable research allowance, how2GB is measured/renewed, whether full daily files and amendments count, and representative compressed/uncompressed size specifications. If not, identify the exact missing component; no paid purchase is authorized.
8. Allowed publication of aggregate research results, derived statistics, source hashes and reproducibility descriptions; restrictions on raw or derived redistribution, non-display use, confidentiality and any provider review obligations. Please distinguish public readability from granted automated-use rights.

Please return an explicit source-by-source entitlement and completeness statement or identify an adequate alternative permitted zero-cost route. We will not commence collection, schedule polling, submit a signed form, purchase data or claim permission from silence. The human will decide whether to send an enquiry and, separately, whether any response and revised scientific design justify later authorization.
''')
 report(B,'PROTOCOL_APPROVAL_READINESS.md',f'''
# Separate scientific and access gates

| Gate | Review outcome | Required future decision/evidence |
|---|---|---|
| Mechanism / distinct question | Plausible, distinct fixed-score research concept; no NSE alpha evidence | Scientific reviewer accepts scope versus exposed prior research and specific baseline |
| Power / economic usefulness | REVISION RECOMMENDED;0.005 has only5–12% nominal scenario power; practical threshold lacks cost linkage | Choose an honest estimation/feasibility objective and precision target, or justify a feasible powered confirmatory design; no convenient effect-size inflation |
| Methodological contract | REVISION RECOMMENDED | Define daily admissions; action share basis/precedence/entry entitlements; immutable scope-review/snapshot retention; censor/exposure/cost interpretation and negative-versus-inconclusive labels |
| Source rights | SOURCE_ACCESS_FEASIBILITY_BLOCKED | Written source-specific provider route covering eligibility,purpose,automation,retention,versions and zero cost; enquiry remains unsent |
| Complete delivery / current format | BLOCKED | Complete dated master/status/actions/exit/calendar and current UDiFF schema/decoder feasibility; paper catalogue not completion proof |
| Approval / capture / recording / scheduling | ABSENT | Separate explicit human decisions only after preceding review, exact new freeze and affected verification; no permission inferred from a seal |

Comparison of human options:

| Option | Benefit | Cost/limitation | Recommendation |
|---|---|---|---|
| A Keep as proposed | Fixed simple question; bounded504-date window; may find a large increment | Poor small-effect power, unsettled economic target/methodology and no permitted complete feed | Do not approve unchanged as a0.005 efficacy study |
| B Revise before approval | Clarifies what can be learned and how outcomes are defined, without selecting by historical performance | Requires a distinct reviewed version and rights feasibility before any capture | RECOMMENDED for human consideration |
| C Preserve concept; defer start | Avoids spending2.3–2.55years on a question the window cannot answer | No forward evidence accrues while parked | Appropriate fallback if useful precision/economics and free complete access cannot be justified |

Overall verdict: **{verdictB}**. Science alone requires revision even if rights were granted tomorrow. Access independently remains **SOURCE_ACCESS_FEASIBILITY_BLOCKED** and would prohibit collection even after a scientific revision. The controlling recommendation is to revise before approval; this is not a lesser collection permission.

Proposed future order: human decides whether a revised scientific objective is worth preparing and whether to send the exact unsent provider enquiry; provider confirms entitlement/completeness or program remains parked; human authorizes a bounded new protocol revision addressing the listed questions; review/version-freeze/affected verification; then separately consider source-quality capture, genuine forecast recording and scheduling authority. No revision or enquiry is executed by this review.

Strict AX2 remains historically blocked;128 recovered rows did not supply historical availability/completion/identity/unit continuity. The prior dynamic-universe pilot qualified0/14 dates; the single-date bridge failed despite1784 source rows. No broad historical re-audit is required. Existing negative V1 results remain retired and are not evidence for choosing a winning reversal variant. All original protocols and reports are preserved.
''')
 report(B,'FINAL_RECOMMENDATION.md',f'''
# {verdictB}

Five-session reversal is worth retaining as a scientific concept. The current504-date study is unlikely to resolve its intended0.005 IC increment: independent approximate power is11.6%/6.3%/5.3%, with80% detectable increments around0.019/0.042/0.094 under optimistic/base/conservative assumptions. Conservative coverage also fails. A wide or insignificant estimate cannot prove no value; a sufficiently large effect or feasibility finding could still be informative.

Recommend optionB: decide whether to prepare a new, explicitly scoped estimation/precision or feasible confirmatory design before approval. Settle daily admission policy, same-date action entitlement units/order, snapshot/review retention, cost/exposure/censor interpretation and current-format delivery. Do not tune using exposed returns or silently amend the sealed proposal. If a useful objective or adequate free route cannot be justified, retain the concept and defer.

Access independently remains SOURCE_ACCESS_FEASIBILITY_BLOCKED. [NSE terms]({TERMS}) do not permit assumed website automation; academic/purpose eligibility and a provider-approved complete zero-cost route remain missing. The precise provider enquiry is drafted and unsent. No scientific, data-access, capture, recording or scheduling approval has been granted.

Conditional earliest milestones after a future authorized start are30–90 calendar days for delivery quality, roughly9–11months for one descriptive preliminary assessment, and2.3–2.55years for the formal fixed window, possibly ending BLOCKED. Permission/revision delays are additional and may prevent a start. The original long design remains7.208–8.292years.

**Do not authorize new forward collection yet.** First decide whether to revise the scientific question and send the unsent source enquiry; both require separate future human instructions. No new backtest, model fit or alpha evidence arose from this review. Both systems remain inactive and the review is sealed with exact evidence/config/source hashes and preservation receipts.
''')

 evidence_roots=[
 'outputs/rama_rank_candidate9_acceptance/v1','outputs/rama_rank_operational_readiness/v1',
 'outputs/rama_rank_guard_unblock/v1','outputs/rama_rank_entrypoint_review/v1','outputs/rama_rank_inactive_authorization_review/v1',
 'outputs/rama_x_accelerated_prospective/v1','outputs/rama_x_prospective_program/v1',
 'outputs/rama_x_exploratory_b2_v1/v1','outputs/rama_x_ax2_official_recovery/v2',
 'outputs/rama_x_universe_evidence_pilot/v1','outputs/rama_x_20220103_bridge/v1']
 evidence=[]
 for name in evidence_roots:
  folder=ROOT/name
  for path in sorted(folder.iterdir()):
   if path.is_file() and (path.suffix=='.md' or path.name in ['completion_receipt.json','protocol_config.json','proposal_and_implementation_seal.json','results.json','forward_runway_assumptions.json','single_date_decision.json','scientific_decision.json','candidate9_acceptance_verdict.json','proposed_inactive_registration_payload.json','external_record_preview_NOT_SUBMITTED.json','preservation_receipt.json','long_runway_calculation.json','prospective_momentum_protocol_PROPOSED.json']):evidence.append(path)
 for folder in ['research/safety_control_capture','research/safety_b493','research/rama_accelerated/v1','research/rama_readiness_program/v1']:
  evidence.extend(sorted((ROOT/folder).glob('*.py')))
 for rel in ['outputs/b4_9_1/v1/active_registry.json','outputs/b4_9_1/v1/proposed_protocol_revision4.json','outputs/rama_rank_control_capture_repair/v1/candidate_protocol_revision9.json','outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json','outputs/b4_3/v2/models/ridge_2023.json']:
  evidence.append(ROOT/rel)
 evidence.extend(sorted((ROOT/'outputs/rama_x_accelerated_prospective/v1/sources').glob('*')))
 manifest=dict(recorded_at_utc=now(),primary_evidence_sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(evidence)) if p.is_file()},
  source_document_receipts_sha256=digest(B/'source_document_receipts.json'),
  new_web_extracts_sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted((B/'sources').glob('*'))},
  review_only=True,origin_bytes_not_retained_for_new_web_sources=True)
 for folder in [A,B]:save(folder/'evidence_manifest.json',manifest)
 decision=dict(reviewed_at_utc=now(),rank=verdictA,X=verdictB,X_science='REVISION_RECOMMENDED',X_access='SOURCE_ACCESS_FEASIBILITY_BLOCKED',
  inactive_registration_executed=False,scientific_approvals=0,data_permissions_granted=0,forward_collection=0,genuine_predictions=0,genuine_outcomes=0,
  recorder='OFF',scheduled_jobs=0,market_backtests=0,model_fits=0,trading=0,external_submissions=0,implementation_changes=0,review_assertions_passed=checks['passed'],
  next_rank_decision='Whether to authorize one external INACTIVE administrative candidate9 record at the exact proposed new destination',
  next_X_decision='Whether to request a revised useful scientific objective and separately send the unsent provider entitlement/completeness enquiry',
  alpha_claim=False)
 for folder in [A,B]:save(folder/'combined_decision.json',decision)
 print(json.dumps(dict(reports_written=True,rank=verdictA,X=verdictB,evidence_files=len(manifest['primary_evidence_sha256']))))
if __name__=='__main__':main()
