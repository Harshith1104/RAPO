"""Final bounded decision and scientific-design package authoring."""
from common import *
import csv,xml.etree.ElementTree as ET
TERMS='https://www.nseindia.com/static/nse-terms-of-use'
POLICY='https://nsearchives.nseindia.com/web/sites/default/files/inline-files/NSE_Data_Sharing%26Usage_Policy.pdf'
INIT='https://www.nseindia.com/static/research/research-initiatives'
CONTACT='https://www.nseindia.com/static/nse-data-and-analytics/contact-us'
EOD='https://www.nseindia.com/static/market-data/eod-historical-data-subscription'
ANN='https://www.nseindia.com/companies-listing/corporate-filings-announcements'
ACTION='https://www.nseindia.com/companies-listing/corporate-filings-actions'
REPORTS='https://www.nseindia.com/all-reports'
def main():
 cfg=read(OUT/'protocol_config.json');binding=read(RANK/'subject_validation.json');plan=read(OUT/'runway_and_precision.json')
 oldV1=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/results.json')['primary']
 for folder in [RANK,OUT]:
  report(folder,'README.md',f'''# Bounded inactive decision package

Prepared in `{ROOT}`. Rank decision: AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION. RAMA-X design `{cfg['design_id']}`: PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW, protocol canonical hash `{sha(cfg)}`. No registration, scientific approval, genuine capture/recording, schedule, purchase, external submission or trading is authorized by this package.

The two tracks have separate decisions. See the exact Rank authorization brief and RAMA-X final revised research decision. Source/configuration hashes, test commands, preservation and completion seals accompany each package. A proposed design seal is not an approved scientific freeze or source entitlement.
''')
 report(RANK,'EXACT_INACTIVE_REGISTRATION_AUTHORIZATION_BRIEF.md',f'''
# Final exact candidate-9 authorization brief

**Decision: AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION.** The current prompt authorizes preparation only. The proposed external destination does not exist; there is no completed registration record to inspect. `registration_record_PROPOSED.json` here is the concrete new proposal, with null authority, instruction reference and execution time. It does not replace the old preview or active registry.

| Subject | Exact identity |
|---|---|
| Accepted adapter | `research.safety_control_capture.adapter.SafetyRecorder` |
| Protocol canonical hash | `{binding['protocol_hash']}` |
| Processing canonical hash | `{binding['processing_hash']}` |
| Protocol file SHA256 | `{binding['protocol_file_sha256']}` |
| Parent protocol / processing | `{binding['parent_protocol_hash']}` / `{binding['parent_processing_hash']}` |
| Immutable closure |95 code pins,13 data pins; complete pin sets in the proposed record |
| Independent acceptance |Exact candidate9 inactive control capture, snapshot consistency and tested return validation:15 mandatory cases and82 retained regressions; not genuine deployment acceptance |

The sole later action is to publish one immutable **external administrative INACTIVE registration record** at `outputs/rama_rank_external_inactive_registration/v1/registration_record.json`, with actual execution time and a separately issued human instruction/authority reference. Necessary parent directories and a same-directory prepared temporary file may be created. No active registry, scientific protocol, accepted implementation, approval, genuine ledger or runtime file may change. The resulting administrative event records registration in this external inventory; runtime registration remains unchanged and unapproved.

Exact proposed invocation, **not executed**:

```bash
PYTHONPATH=. .venv/bin/python -B outputs/rama_rank_final_registration_decision/v1/REGISTER_INACTIVE_PROPOSED.py.txt --execute-inactive-registration --authorization /absolute/path/to/later-human-issued-inactive-authority.json
```

Run only from the exact repository and only after a later explicit human authorization of this mechanism and subject. The human/operator must independently verify the instruction and identity; the JSON is an attestation, not a cryptographic human signature. `AUTHORIZATION_FIELDS_REQUIRED.json` is deliberately unapproved and contains no fabricated authority. The proposed script was statically parsed only and was never invoked, including in a dry-run mode. Candidate9 independent acceptance covers the unchanged subject, not this new publishing invocation or a future real entrypoint.

The invocation checks its sealed package and all original protected hashes; subject/library/model/science bindings; OFF/paused and null approvals; scope, dates and expiry of the later operator attestation; no target/symlink and no overwriting. It fully writes/fsyncs a temporary file, then publishes by an exclusive hard link and fsyncs the directory. It produces a stdout receipt; it cannot call a recorder, scheduler, network or broker. The operator must still check quiescence and absence of concurrent control changes; this file-level mechanism is not a system-wide lock or source-signature guarantee.

Partial failure before publication leaves no registration target, possibly prepared bytes after a process/OS crash. Inspect and preserve failure evidence; do not treat those bytes as registration. Failure after publication may leave a valid record despite a missing stdout acknowledgment: inspect target hash and bound authority/time before any retry. A retry refuses an existing destination rather than duplicating or overwriting it. If postchecks fail, retain the published record and investigate; never automatically delete or roll back ledger history. Filesystem crash durability depends on the actual filesystem and is not proven by synthetic tests.

Withdrawal/rollback means a later explicitly authorized, dated linked withdrawal or supersession, preserving the immutable original. There is no operational capability to disable because none is enabled. Keep OFF/paused and the deliberate inherited genuine-write denial intact. A future consumer or registered genuine-entrypoint closure needs its own design, immutable identity and independent acceptance if pinned dependencies change; none is introduced now.

Independent post-verification must rehash the record/subject/evidence, check real authority/date and INACTIVE/no-later-grants fields, compare all pre-action protected/runtime bytes and the ledger's47 events/head/zero predictions/outcomes, and observe OFF/paused. The active registry is a candidate9 immutable data pin; repointing it invalidates acceptance. Fresh scientific approval, source/passive entitlement, genuine recording authorization, an accepted genuine registered entrypoint and final activation remain separate gates. Trading/deployment remains outside scope.

**Exact next human decision:** whether to authorize this subject-bound, single-record external administrative action and designate its executing authority. No additional candidate repair is proposed.

AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION
''')
 save(RANK/'AUTHORIZATION_FIELDS_REQUIRED.json',dict(kind='EXPLICIT_EXTERNAL_INACTIVE_CANDIDATE9',approved=None,
  target='outputs/rama_rank_external_inactive_registration/v1/registration_record.json',protocol_hash=binding['protocol_hash'],processing_hash=binding['processing_hash'],
  authority=None,operator_instruction_ref=None,approved_at=None,expires_at=None,
  scientific_approved=False,passive_authorized=False,genuine_recording_authorized=False,activated=False,scheduling_authorized=False,trading_authorized=False,
  draft_only=True,not_human_authority=True))
 report(RANK,'FINAL_RANK_REGISTRATION_DECISION.md','''# AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION

The exact subject and one-record administrative mechanism are ready for the human's separate decision. The proposed invocation is included and unexecuted; the external record remains absent. All scoped candidate9 engineering evidence and the deliberate genuine guard are retained. No scientific/passive/recording/activation grant follows from an inactive inventory event.

See `EXACT_INACTIVE_REGISTRATION_AUTHORIZATION_BRIEF.md`, `registration_record_PROPOSED.json`, `subject_validation.json`, the statically parsed proposed invocation and preservation receipt. Withdrawal would append a linked status event rather than erase history. Partial publication/acknowledgment failures require inspection, not overwrite or automatic reactivation.

AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION
''')
 report(OUT,'SCIENTIFIC_POWER_DIAGNOSIS.md',f'''
# Why the previous accelerated design could not answer its small-effect question

The prior frozen protocol asks whether adding a fixed recent five-session reversal rank to older20-session momentum improves mean paired date-level Spearman IC by0.005. Daily pre-open forecasts use d−2 information; labels run official OPEN(d) to CLOSE(d+4), with five-session overlap. Membership is monthly, admissions daily, and five20%-capital sleeves are an economic diagnostic rather than independent trials. The matched control and challenger share admitted stocks, dates, feature cutoffs and observed labels. There is no fitted model or coefficient search.

At504 scheduled dates, assumed usable/effective dates are478.8/79.8,453.6/45.36 and403.2/20.16 under SD=.06/.10/.15, design effects6/10/20 and missingness5%/10%/20%. Approximate95% half-widths are.0132/.0291/.0655;80% detectable effects are.0188/.0416/.0936. Nominal power at.005 is11.6%/6.3%/5.3%, before compound decision/coverage gates. Base missingness lies at a boundary; conservative missingness fails qualification outright.100 stocks and up to50,400 stock labels are not50,400 independent repetitions. Cross-sectional common exposures affect date-level noise; serial regimes can exceed both label overlap and the old20-session block.

The cause is a small target relative to daily paired-IC variation and the number of effectively independent dates, aggravated by missingness and dependence. Changing daily forecasts to stride5 would remove overlapping positions but also roughly divide observed dates by5; under corresponding design-effect assumptions it supplies approximately the same time information, not a fivefold acceleration. EOD source/corporate-action capture would still be needed.

An efficacy test seeking reliable rejection of zero at.005 needs approximately7,139/34,884/176,600 scheduled dates in those illustrative stationary scenarios. Such decades/centuries are not credible market-stationarity plans. A precision study instead asks how tightly a mean can be bounded for a stated budget; it must accept a wide interval and inconclusive outcome. The new.03 half-width is an explicitly proposed budget/learning tolerance, not a newly invented economically valuable effect or a claim that.005 becomes easy to assess.

Economic break-even IC is **unresolved**. A rank correlation cannot be converted into portfolio return without cross-sectional return dispersion, holdings, turnover, capacity and cost evidence. The illustrative10/25/50bps one-way assumptions imply20/50/100bps round trip per fully replaced five-session sleeve, before any additional dated costs not included in those assumptions. Actual fees/spreads/slippage and exit payoffs are not established. No net-alpha or practical-value threshold is inferred from.005.

Preserved V1: paired ΔIC={oldV1['paired_delta_IC']:.12f},95% CI[{oldV1['uncertainty']['CI95'][0]:.12f},{oldV1['uncertainty']['CI95'][1]:.12f}],p={oldV1['uncertainty']['p_two_sided']:.9f}; no incremental predictive support within its retrospective limitations. Strict AX2 and historical universe qualification remain blocked;128 recovered rows did not restore historical availability/version/action/identity/unit completeness. The original momentum runway remains7.208–8.292years. No old result, model or protocol is repaired here.
''')
 report(OUT,'REVISED_RESEARCH_OBJECTIVE.md','''# Selected objective C: staged qualification and estimation

PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW.

Stage1 would qualify a permitted zero-cost source process and complete evidence/clock/restart/retention scope under a separate future authorization. It is bounded at30–90 calendar days, at least20 cycles,99% expected objects,95% complete eligible-scope cycles and zero unresolved critical defects. Failure at the90-day budget cap stops the stage for human review; no stealth extension or forecasts. These operational thresholds do not prove99% future reliability.

Stage2, only after separate scientific and recording authorization, estimates one fixed question over504 scheduled dates: mean paired datewise IC of the fixed five-session reversal/older-momentum blend minus older momentum alone, conditional on preforecast eligibility and observed supported wealth labels. Target95% interval half-width≤.03, using the prespecified conservative union of20/60-session block intervals; require effective-date proxy≥40 and all coverage/maturity gates. This can bound larger effects or expose infeasibility; it is not a well-powered.005 efficacy test. The.03 precision tolerance requires explicit human acceptance of its limited scientific value before starting.

Stage3 is deliberately unspecified. Only a useful Stage2 precision/coverage result, an economically justified effect target and defensible variance/dependence assumptions could justify proposing a new preregistered confirmation on untouched future dates. Stage2 data may inform planning but cannot be relabeled independent confirmation. No automatic continuation, sample extension, new model, horizon, universe or coefficient search follows any result.

This is worth considering for feasibility and coarse estimation if the human accepts the time/resource budget and NSE permits complete retention and delivery. If the human requires fast proof of small net alpha, the honest decision is not to start this design. No stage is approved or active.
''')
 report(OUT,'REVISED_PROSPECTIVE_PROTOCOL.md',f'''
# {cfg['design_id']}

**PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW.** Configuration hash `{sha(cfg)}`. A distinct proposed revision supersedes the previous accelerated design only for future consideration. It changes no prior freeze, result or genuine operational system.

Primary horizon is five actual sessions; primary estimate is mean paired date-level Spearman IC(R1,wealth)−IC(R0,the identical observed wealth labels). With s=d−2, M=log(TR[s−5]/TR[s−25]) and Q=−log(TR[s]/TR[s−5]); R0 is centred average-tie percentile rank(M), R1=.5 rank(M)+.5 rank(Q), using the same pre-outcome admitted cohort. Twenty older and five recent feature intervals are disjoint. No fit, imputation, coefficient adaptation or operational Ridge change.

At the first actual session of each month, select the top100 complete-pool ordinary fully-paid NSE EQ securities by median60-session INR turnover≥₹20m, stable-security-ID tie break,252 supported listing sessions and compatible positive-share observations through d−2. Daily, reapply current effective master/status, supported listing age, exact60 compatible observations, action/unit safety and the same liquidity threshold, then intersect the immutable monthly100. No midmonth new member or replacement. Original monthly members may re-enter only prospectively when timely gates recover. At least80 admitted names are needed; otherwise that scheduled forecast slot abstains and remains in the denominator.

Source availability is max(actual first-seen,durable validated commit) strictly before09:00 Asia/Kolkata and entry OPEN; uncertain clocks straddling cutoff deny. Complete contemporaneous master/identity/status/action/exit/calendar scope is mandatory. Effective dates do not supply availability. Select the unique latest amendment available before cutoff; freeze raw versions, full scope-review and snapshot bytes, source-prefix head and forecast hashes. No backfilled forecast or backdated correction. Current source terms must permit the required retention.

Label one entry share's supported cash/share wealth from official OPEN(d) to CLOSE(d+4); these are reference outcomes, not guaranteed fills. Explicit unit edges and entitlement bases govern actions. Known terminal payoffs include supported zero; unknown exits/complex actions/endpoint prices remain pending until strictly after close(d+9), then primary censored. Keep missing/exiting names in denominators; no zero/last-price fallback. First terminal assessment stays primary; later corrections are labeled sensitivities. Calendar revisions changing endpoint identity quarantine the assessment. See the detailed admissions, unit and retention policies.

Stage1 must pass under a separately authorized permitted source process before Stage2 can start. Stage2 begins at the first eligible monthly decision after60 fresh compatible sessions and quality acceptance, about62 session positions plus0–21 alignment. Exactly504 scheduled slots are reserved; first and last labels/grace are counted consistently. One descriptive interim after126 matured scheduled slots requires≥110 usable and≥20 fixed stride5 observations. No efficacy stop or adaptation.

Final gates:≥454 usable of504 (at most10% unscorable),≥200 in each252-slot half,≥90 fixed stride5 offset0,≥80 matched stocks and≥95% observed supported outcomes per scored date, plus≥95% aggregate outcome coverage of committed preforecast positions. Report monthly-selection, daily-admission and missing-label denominators separately. At least40 effective dates by the fixed conservative HAC proxy is mandatory. Missingness clustering, sector concentration and informative exits remain limitations even when numerical gates pass.

Primary interval is the union of the95% gap-preserving circular block-bootstrap intervals at20 and60 scheduled sessions,2000 replicates each, seeds49/50. Report both intervals, their union, both halves and fixed stride5 descriptively. HAC Bartlett lags20/60 estimate design effects on the scheduled grid; D=max(5,LRV20/variance,LRV60/variance), n_eff=usable/D. This is a prespecified conservative proxy, not proof of stationarity or independent observations. Degenerate variance is blocked. Target interval half-width≤.03; longer dependence can defeat it.

With every gate met and precision target achieved, interval wholly above zero gives POSITIVE_PREDICTIVE_ESTIMATE_ONLY; wholly below zero gives NEGATIVE_PREDICTIVE_ESTIMATE_ONLY; spanning zero is INCONCLUSIVE. Valid data with precision missed is INCONCLUSIVE_PRECISION_TARGET_MISSED. Failed source/authorization/maturity/coverage/sample/ESS gates give BLOCKED. A negative point estimate alone is inconclusive. Report whether the interval bounds the historical.005 reference, while explicitly declining to treat it as an established economic break-even threshold. Synthetic test decisions are always marked fixtures and never genuine scientific conclusions.

Multiplicity budget: one primary horizon, signal blend, universe and estimand; one descriptive interim, one final estimation report.20/60 blocks are predefined interval robustness, not a signal search. No performance tuning, offset search, optional efficacy stopping, post-result extension or historical backtest. Future changed objectives require a distinct proposal and untouched evaluation reservation.

Economic diagnostics remain secondary: matched-baseline and equalweight-universe comparisons, five distinct20% sleeves/top20 holdings, full entry/exit/cashflow turnover, capital sensitivities and dated cost/exposure evidence. IC is predictive only; economic break-even is unresolved. Unsupported complex payoffs and real UDiFF normalization remain explicit source/implementation blockers. There is no enabled real transport, genuine API or scheduler; all authority flags are false.
''')
 changes=[('Objective','0.005 efficacy claim','Staged quality→precision estimation→separately justified confirmation','Existing small-effect power5–12%;no convenient effect inflation'),
 ('Precision','Sample floor without precision promise','95% union interval half-width≤.03;effective-date proxy≥40','Explicit budgeted learning objective,human acceptance still pending'),
 ('Sample floor','450 usable plus90% coverage','454 usable plus other retained gates','Makes the90% integer requirement explicit'),
 ('Daily admission','Status removal written;liquidity re-screening implicit','Explicit full daily gate intersection with frozen monthly100','Retains actual sealed scoring behavior;no silent source-value edits'),
 ('Actions','Event-ID sorting and implicit dividend share count','Economic order and explicit from/to/entitlement units;entry ex-open evidence','Avoids arbitrary-ID-dependent labels'),
 ('Snapshot','Hash/reference without complete review persistence','Full raw/snapshot/review objects,source-prefix head and independent replay','Reconstructs exact frozen evidence after later amendments/restart'),
 ('Inference','20-session interval and mean≤0 negative branch','Prespecified20/60 union,HAC proxy and interval-based direction','Acknowledges longer dependence;negative point alone is inconclusive'),
 ('Costs','Illustrative turnover helper','Detailed sleeve/cash/forced-exit accounting contract and capital sensitivity;no net implementation claim','IC-to-profit mapping remains unsupported'),
 ('Source stages','Permissions pending under accelerated plan','Source stage separately blocked;90-day cap;no automatic progression','Rights and complete current-format delivery precede real capture'),
 ('Forecast/models/horizon','Fixed ranks,five sessions,100 monthly names','Retained unchanged','No optimization or extra model'),
 ('History','V1negative,AX2blocked,long7.208–8.292yr','Preserved unchanged','No relabeling old evidence or retrospective reuse as prospective')]
 report(OUT,'PROTOCOL_CHANGELOG.md','# Explicit deviations from the sealed predecessor\n\n| Area | Previous | New proposed revision | Reason |\n|---|---|---|---|\n'+'\n'.join('| '+' | '.join(r)+' |' for r in changes)+'\n\nAll changes are new proposed definitions, not amendments to prior artifacts. Exact config/source hashes and a distinct design ID accompany this version. Provider rights, current-format completeness and human acceptance remain unresolved; this is not an approved scientific freeze.')
 report(OUT,'DYNAMIC_ADMISSIONS_AND_EXITS.md','''# Effective admissions, corrections and exits

A new security can enter only at the first actual session of a month, on complete pre09:00 evidence of ordinary fully-paid EQ status, identity/listing history,252 actual supported listing sessions,60 compatible positive-share bars through d−2 and median turnover≥₹20m. Rank the full eligible pool by that median, stable-ID tie break, select exactly100 and retain the monthly evidence/membership hash. Missing complete scope blocks selection; current survivors and traded rows alone cannot substitute.

Each daily decision rechecks the same past gates, current effective master/status and action/unit continuity, then intersects the frozen100. This deliberately retains the old code's daily liquidity re-screening and now makes it a written rule. An original monthly member can recover admission prospectively after a temporary gate failure; a new name waits for a later monthly boundary. There is no replacement that keeps breadth artificially constant. Fewer than80 admitted names produces an abstained scheduled slot. Excluding a preforecast invalid feature is distinct from dropping a later bad return; report both denominators.

An announcement effective today but received after cutoff cannot change that forecast. It informs later eligible decisions only. A correction with an earlier effective date never rewrites old snapshots, admissions or scores. If a missed status/action means a frozen forecast was unsupported, preserve and flag it as a protocol/source defect; do not erase an adverse outcome. Quality/coverage gates and a retained sensitivity report determine whether the result is blocked.

Suspended/delisted/non-EQ names are removed from future admissions when known and effective, without replacing them midmonth. Already committed positions stay in the outcome/censor accounting. Missing official endpoint prices, nontrading periods, unresolved mergers, rights, delisting settlement or terminal cash are pending, then censored strictly after d+9 close. Supported terminal zero is an observed−100% return; missing payoff is never zero. Complex stock conversions require complete original-share equivalent settlement/valuation evidence; current synthetic wrapper supports fully documented terminal cash only and otherwise censors.

The primary IC is conditional on supported observed labels. It is not an unbiased full-cohort estimate when missing payoffs are informative, even at95% coverage. Report censor causes,selected/admitted/committed/matured counts,sector/liquidity composition and retained exit records. A full-population or investable-value claim remains blocked without adequate payoff coverage.
''')
 report(OUT,'ACTION_ENTITLEMENTS_AND_UNITS.md','''# Explicit share units and entitlement evidence

Each raw bar carries stable security identity,ISIN/series,unit ID,actual traded shares and INR turnover. No adjusted volume or post-split share era may be concatenated with earlier units by symbol. Structural changes/ISIN conflicts in the60-session feature window conservatively exclude that security until a complete compatible window exists. The fixed score never silently rescales source values. Authoritative TR/no-action scope remains required for feature levels.

For a five-session outcome, start with one share in the official entry OPEN unit. For each later effective action require supported source/version/effective dates, entitlement evidence and a provider-supported positive economic_order unique within that security/effective date. Apply transformations in economic order, never lexical event ID. A split/bonus edge requires explicit from_unit,to_unit and positive finite factor. Retain holdings in each historical unit basis for subsequent entitlement calculation; an unresolved or reused unit edge is unknown.

Dividends specify cash_per_share and entitlement_unit explicitly. Two post-split shares can receive either cash2 per original share (=2 total) or cash2 per new share (=4 total); these are different contracts. Ordering must agree with the documented entitlement basis. Unknown basis or ambiguous simultaneous transformations blocks that label. Arbitrary event-ID renaming or source row ordering cannot change supported wealth.

Entry-day events are excluded only when evidence explicitly states EXCLUDED_OFFICIAL_EX_OPEN. Structural entry actions must identify the post-action unit matching the official OPEN. Blanket skipping by date alone is forbidden. Ambiguous ex/record/effective timing remains pending/censored; dates and unit meaning are not inferred from announcement text or current adjusted prices.

Rights, mergers and conversion-valued payoffs require full terms and original-share-equivalent cash/valuation evidence; generic automatic rights/merger adjustment is not implemented. The terminal-cash path requires payoff_known,entitlement_supported,basis evidence,original unit and nonnegative finite cash_per_original_share. Multiple terminal claims,unknown units or unsupported terms remain unresolved. Pending labels become primary censored after grace; later amendments are sensitivities.

Feature/action information is limited by the forecast cutoff. Outcome entitlements can use later qualified versions actually received before their assessment; later evidence cannot change frozen predictors or the first terminal assessment. Actual source availability and effective date are distinct. Complete action/no-action scope and current delivery rights remain external qualification blockers; QA evidence labels confer no source authority.
''')
 report(OUT,'SNAPSHOT_RETENTION_POLICY.md','''# Exact immutable snapshot retention and replay

Reuse the sealed inactive raw-object/intent/event/commit archive in a new private scratch root. It remains SYNTHETIC_QA only,forward_enabled=false,with no acquire/schedule implementation. Keep source events separate from synthetic forecast/outcome/snapshot receipts so receipts do not masquerade as complete status exports. Old archive bytes and database schemas are reused, not rebuilt.

Each accepted snapshot retains exact canonical full snapshot bytes,full scope-review bytes (including review time/class/scopes),source event/body hashes,cutoff and a frozen source-manifest prefix length/head. Content-addressed objects publish exclusively using prepared/fsynced bytes and an exclusive link. A separate reused append-only receipt archive binds those objects. Repeated identical retention is idempotent; later source events cannot silently alter an already retained prefix.

Replay verifies object hashes,receipt chain,raw-source archive integrity,prefix head and each referenced event. It reruns the existing amendment resolver and source projection against that frozen prefix and exact scope review; the reconstruction must equal the stored full snapshot. A merely rehashed,forged document body is insufficient. Forecast IDs bind the full snapshot,protocol,monthly cohort,score implementation/library binding and new wrapper hashes. Preserve full forecast and first-terminal outcome receipts; later terminal versions remain separately identifiable.

Publication dates,source version IDs,actual first-seen,durable commit and clock uncertainty must remain distinct. Hashes are unsigned integrity receipts,not provider signatures. A complete-scope assertion must be independently supported; a parsed file,absence of notices or synthetic boolean cannot establish real completeness. Ordinary append-only triggers/checks do not defeat an administrator rewriting an entire store. Full physical crash guarantees require separate evidence.

Provider permission must explicitly cover raw bytes,versions,attachments,derived ranks/reports and required audit retention. If terms prohibit the exact retention necessary for replay,Stage1 is blocked; retaining hashes alone is not an equivalent protocol. Keep the prior2GB aggregate internal budget until a separately reviewed revision changes it; count original/amended bytes,duplicate snapshot/review content,manifests and backups. Synthetic full snapshots may be larger than old per-object ingestion limits because they are retained objects rather than raw-source payloads; current scratch raw archive retains its64MB cap and2MB per-source-object limit. No real production storage budget or delivery size is certified.

Term revocation/deletion obligations require a human/provider resolution before capture. Stop future access on expiry/revocation and retain only evidence permitted by the actual agreement; do not invent perpetual rights. No real license or retention authority is granted here.
''')
 report(OUT,'ECONOMIC_COST_AND_TURNOVER_MODEL.md','''# Predictive estimate versus economic value

Primary IC is a predictive statistic. Economic break-even IC remains unresolved; neither.005 nor the.03 precision target implies profitability. The benchmark is the matched older-momentum baseline,with a same-universe equalweight reference for secondary interpretation. Long-only results carry market,sector,beta,size,liquidity and volatility exposures; no hedge-neutral or short-net claim is supported.

Any future economic diagnostic must account for five distinct sleeves,each20% of capital,holding20 equalweight names for five sessions. Each stock is1% of total capital per sleeve; overlapping sleeve holdings accumulate. At₹0.1m/₹1m/₹10m capital,the per-stock entry is₹1k/₹10k/₹100k. Check each intended order and aggregate same-name orders against supported pastADV20 at1% participation;median60 turnover≥₹20m is not a substitute for ADV20 or auction capacity. Unsupported units or missing ADV prevent a capacity conclusion.

Track separate sleeve cash,holdings,entry/exit quantities,action cash/share transformations and forced exits;aggregate exposures and actual gross turnover after cashflows. Do not assume that buying and selling the same name across sleeves is free or double-count netted turnover as full executable flow. Report both gross instruction turnover and any separately justified netting. Missing fills,spreads,fees or terminal settlement produce unavailable economic results,not zero costs.

One fully replaced sleeve sells.2 and buys.2 of total capital:one-way absolute turnover.4. At10/25/50bps per one-way traded notional,the replacement costs4/10/20bps of total capital,or20/50/100bps round trip of sleeve capital. Those are sensitivities only. A sleeve's gross five-session return must exceed its complete dated round-trip cost to break even absolutely; incremental value versus the baseline additionally depends on the difference in both portfolios' costs and risks. These return thresholds cannot be mapped to IC from current evidence.

A future complete cost model needs dated brokerage/exchange/regulatory charges and taxes,entry/exit spreads,auction/slippage evidence,impact by order/ADV,settlement/forced-exit costs and documented capacity. Avoid double-counting components if a one-way all-in assumption already includes them. Official OPEN/CLOSE reference labels are not executable fills. No net-PnL engine,broker simulator or live orders is implemented by this mission; the retained arithmetic helper is explicitly illustrative.

Before any economic claim,predeclare past-supported market/sector/beta/size/liquidity diagnostics,censor composition and baseline comparisons. No adaptive neutralization,parameter selection or secondary portfolio comparison may replace the single primary IC estimate. Missing dated cost/return evidence blocks net-tradable-alpha interpretation while allowing a qualified predictive-only estimate.
''')
 rows=plan['scenarios'];table='| Scenario | SD / D / missing | Effective dates | Normal95% half-width | Dates for .03 precision +ESS40 | Fixed-stage years |\n|---|---|---:|---:|---:|---:|\n'
 for r in rows:table+=f"| {r['case']} | {r['assumed_daily_paired_SD']} / {r['assumed_design_effect']} / {r['missing_fraction']:.0%} | {r['effective_date_proxy']:.2f} | {r['normal_CI95_halfwidth']:.4f} | {r['scheduled_dates_for_precision_plus_ESS']:,} | {r['fixed_stage2_completion_years']:.3f} |\n"
 report(OUT,'STATISTICAL_RUNWAY_AND_PRECISION.md',f'''
# Reproducible precision and runway scenarios

`planning.py`, `runway_and_precision.json` and CSV contain equations and explicit assumptions,not empirical future variance or simulated alpha. Use250 actual sessions/year;source rights/revision delays are excluded and can prevent a start.

For usable=504(1−missing),n_eff=usable/D,normal95% half-width=1.95996 SD/sqrt(n_eff). To meet both the.03 target and ESS40,required scheduled dates=ceil(max(40,(1.95996 SD/.03)^2)D/(1−missing)). The actual design still reserves504 slots;the shorter arithmetic253/475 cases do not authorize optional stopping. The60-session interval sensitivity may be wider than this planning approximation.

{table}
Optimistic/base assumptions could achieve coarse precision;base is marginal and outage clustering may fail coverage,halves,stride or ESS gates. Conservative assumptions fail missingness/ESS/precision;the2.548-year terminal decision would be BLOCKED or insufficient evidence,not a useful completed estimate. Achieving.03/ESS40 there would require about2401 scheduled dates even if its missingness gate were separately redesigned—roughly a decade from warmup,not an authorized extension or a credible stationarity promise.

Quality milestone:30–90 calendar days,≥20 cycles and specified operational gates. At20 zero-failure independent cycles,the one-sided95% lower reliability bound is only.05^(1/20)≈.861;correlated object/cycle receipts weaken simple interpretations. This is a qualification milestone,not scientific evidence. No failures/source tests have actually been observed prospectively.

First scoring requires about62 session positions for60 fresh bars through d−2,plus0–21 monthly alignment,and quality acceptance. Listing age requires authoritative252-session history;without it the short runway is blocked. Quality can overlap warmup;do not add the full90-day quality period twice. The earliest descriptive126-date estimate is(62+125+9)/250=.784years;with21 alignment=.868years,about9–11months. Require at least110 usable dates and20 fixed stride5 dates;no tuning,efficacy stop or sample adaptation.

A potentially useful estimation assessment is at504 scheduled dates plus maturity:(62+503+9)/250=2.296years;adding21 alignment yields2.380,adding63 scenario delay yields2.548. These are conditional earliest decision ranges and may conclude inconclusive/blocked. Outages remain missing scheduled slots;no backfill,compressing calendar gaps or restarting the clock until success. No post-result extension.

Changing evaluation frequency to every fifth session gives roughly100.8(1−missing) observations with assumed D/5=1.2/2/4;it reproduces approximately79.8/45.36/20.16 effective dates. It reduces overlap and recorder events,not the elapsed information horizon or daily source obligation. Forecast dates,matched securities,matured stock labels and effective time observations must be reported separately.

At assumed effects.005/.01/.02,old fixed-window nominal powers remain11.6/31.9/84.6%,6.3/10.3/27.0% and5.3/6.0/9.2% across scenarios. They are sensitivities to assumed effects,not selected effect targets or power guarantees for the20/60 interval union. A.03 interval cannot generally settle.005. No significance does not prove no value;an upper bound below an economically justified threshold could be informative only after that threshold is justified.

Potential confirmation has no approved horizon. Approximate80%-power sample needs at.005 remain7139/34884/176600 scheduled dates under these stationary assumptions. Stage3 would need a justified useful effect,source/variance/dependence feasibility and an independent future reservation under a new decision. Stage2 cannot convert itself into confirmation. Original long-momentum planning remains7.208–8.292years.
''')
 # Source matrix reuses source-by-source findings, with current verification references.
 matrix=read(ROOT/'outputs/rama_x_scientific_permission_review/v1/official_source_permission_matrix.json')
 save(OUT/'official_source_permission_matrix.json',dict(verified_at_utc=now(),current_verification_files=['source_verification_1.json','source_verification_2.json'],
  prior_source_matrix_sha256=digest(ROOT/'outputs/rama_x_scientific_permission_review/v1/official_source_permission_matrix.json'),sources=matrix,
  entitlement=False,real_transport_and_UDiFF_decoder='NOT_IMPLEMENTED_PENDING_PERMITTED_CURRENT_SCHEMA_SAMPLE',request_cadence_is_proposal_not_permission=True))
 source_table='| Product / exact official source | Manual readability | Automation/license | Planned cadence and resource need | Failure/unknown |\n|---|---|---|---|---|\n'
 for r in matrix:
  source_table+='| '+r['dataset']+' — '+r['official_url']+' | '+r['public_readable']+' | '+r['automation_permission']+'; '+r['api_license_permission']+' | '+r['planned_frequency']+'; '+r['resource']+' | '+r['late_revision_rule']+'; '+r['unknown']+' |\n'
 report(OUT,'OFFICIAL_SOURCE_PERMISSION_MATRIX.md',f'''
# Current official access: not established for this project

Primary documentation/contact/product pages were checked on2026-10-30;two new retained web extract receipts include actual capture times and source URLs. They are documentation representations,not authenticated original response bytes or market observations. Prior detailed policy/master/action/calendar evidence is reused by hash. No market file or API payload was fetched.

[Website terms]({TERMS}) distinguish public access from automated collection and impose copying/storage/use restrictions;the systematic-collection prohibition is not an automation grant. The [data policy]({POLICY}) requires scoped provider arrangements and limits research purpose. Eligibility of a student/academic predictability study with hypothetical cost diagnostics must be confirmed;no institution or commercial-purpose exemption is assumed.

[NSE Data & Analytics contact]({CONTACT}) publishes marketdata@nse.co.in. [NSE Research]({INIT}) lists nseri@nse.co.in for its academic/non-commercial request route. [EOD/historical data]({EOD}) is a separate subscription product. Product existence does not grant access. The official research allowance of up to2GB per researcher per year for eligible requests needing no extra computation is conditional;it does not establish this applicant's eligibility,an API right or lifetime free delivery. Internal aggregate2GB remains unchanged.

{source_table}
Full price/master files are required even though only100 names are selected;status/action/exit completeness also covers missing/nontraded names. Expected source families are at least BARS,MASTER,ACTIONS,STATUS,EXIT,CALENDAR,with potentially many attachments/versions. Daily file sizes and request quotas are unknown;do not invent observed MB/day. At2GB aggregate over roughly637 session positions,the raw budget quotient is about3MB/session before attachments,versions,snapshots or duplication. Provider sizes,retention terms and permitted quotas must establish adequacy before source-quality capture can be approved.

Planned bounded cadence:one final EOD bar file per actual session,one complete pre-open master/change/status/action scope review per decision,and permitted calendar/event/amendment updates. Exact permitted timing,retries and rates must come from the provider;none is scheduled. Future late sources cause abstention/missing slots;immutable versions are retained only if permitted. No anti-bot bypass,retry campaign or paid purchase is authorized.

Current CM-UDiFF differs from the retired legacy bhavcopy decoder. The revision reuses generic synthetic normalized-source validation;it does not claim a production UDiFF transport/decoder or exhaustive real action/payoff normalization. Those remain explicitly blocked pending permitted current specifications/samples and scoped affected verification. Corporate-data/master subscriptions may cover some needs,but free complete scope,rights,revision SLA and terminal payoffs are unproved. Pricing may be requested for information only.
''')
 tech='''# NSE technical requirements — attachment1

Project:AX_STAGED_REVERSAL5_ESTIMATION_100_R1;PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW. Contact/applicant identity and academic eligibility to be supplied by the human. No operational trading,broker connection or collection has begun. Purchase budget currently zero;pricing information is welcome but does not authorize subscription.

Purpose: prospective academic/independent research into five-session cross-sectional predictability,with fixed older-momentum baseline and reversal blend,one descriptive interim and one estimation interval. Please determine whether this purpose and hypothetical turnover/cost diagnostics qualify under research/non-commercial and simulation/profit restrictions.

Required source scope:

| Family | Exact needed fields/scope |
|---|---|
| CM EOD observations |Current CM-UDiFF final daily raw OPEN,HIGH,LOW,CLOSE,actual traded share quantity,INR turnover,stable identifier/symbol/ISIN/series,instrument and canonical session;units and schema/version documentation |
| Current and dated master |Complete NSE-listed/nontrading/suspended pool,ordinary fully-paid EQ classification,SME/fund/ETF/REIT/InvIT/partly-paid exclusions,listing date/history,ISIN/symbol/series/effective intervals and complete dated changes;historical252-session age support without historical availability fabrication |
| Releases/corrections |Source publication/dissemination/version IDs,exact original/amended bytes,correction lineage,completion scope and clock/timing limitations;permission to use conservative receiver first-seen/durable-commit bounds |
| Actions/disclosures |Full cash/share terms,ex/effective/record dates,entitlement unit basis,split/bonus economic ordering,rights/merger conversions,original and amended announcements/attachments;complete no-action coverage |
| Status/exits |Listing,delisting,suspension,non-EQ/identity changes including nontraded names;terminal cash/share settlement,documented zero versus unknown,original-share equivalent valuation and settlement limitations |
| Calendar |Actual sessions/open/close,special sessions,holidays,emergency revisions and change delivery |

Proposed cadence,subject to explicit permission:one final EOD price file per actual session,one pre-open complete state/change scope,and bounded permitted event/amendment checks. No unrestricted polling. Dataset needs about60 fresh liquidity sessions,then504 scheduled decisions plus label/grace;an initial30–90-day source qualification stage overlaps warmup when possible. Entire pool is needed for monthly top100 selection and completeness,not only successful names.

Please specify permitted transport/API/export URLs/authentication,frequency/rates/retries,compressed and uncompressed sizes,coverage and revision SLA,current schema/sample rights,and source gaps requiring another provider. We do not seek tick/order-level data or redistribution of raw market data. Confirm whether free/reduced academic access can cover the full scope and how any2GB allowance is measured,renewed and applied to amendments.

Required retention/processing rights:exact immutable raw/attachment/old-version bytes,source and receipt hashes,first-seen/commit/clock metadata,source manifests,complete eligibility reviews/snapshots,derived ranks and aggregate statistics. State internal-use and publication/reproducibility restrictions,retention/deletion obligations and any non-display license. If exact replay retention is prohibited,the proposed process cannot qualify.

Unsupported/missing sources cause abstention or pending/censored labels,not fabricated prices/payoffs or backfilled forecasts. Please identify completeness limits explicitly;public download availability alone does not establish automation or complete delivery rights.
'''
 report(OUT,'NSE_TECHNICAL_REQUIREMENTS.md',tech)
 email='''To: marketdata@nse.co.in
Cc: nseri@nse.co.in
Subject: Student/academic eligibility and permitted EOD research access — prospective NSE equity study

Dear NSE Data & Analytics and NSE Research teams,

I am seeking eligibility and access guidance before starting a prospective NSE equity research study. The proposed study estimates a fixed five-session reversal increment over older momentum in a dynamically selected100-name ordinary-EQ universe. It includes hypothetical turnover/cost diagnostics;no trading,broker connection or data collection has begun. Please confirm whether this purpose qualifies under your academic/non-commercial research and simulation/profit restrictions.

Could you advise on:

1. Student/academic or independent-research eligibility,and the required institutional evidence,form or agreement.
2. Cost-free or reduced-cost access,including applicable2GB allowance conditions;please provide indicative pricing if free access cannot cover the scope.No purchase is authorized.
3. Explicit permission and a documented route/rate for periodic automated final EOD collection and pre-open master/status checks.
4. Current/historical security masters,ISIN/series/instrument/listing mappings and complete changes covering suspended/nontraded/exiting securities.
5. Original versions,corrections,amendments,publication/completion timestamps and conservative first-seen/commit availability bounds.
6. Complete corporate-action,listing/exit and terminal-payoff coverage,including share units and limitations.
7. Retention of raw and amended bytes,immutable internal audit/snapshot records,derived research processing and publication of aggregate results.
8. Coverage gaps,source sizes,delivery timing and licensing restrictions relevant to the attached requirements.

Attached are NSE_TECHNICAL_REQUIREMENTS.md and REVISED_RESEARCH_OBJECTIVE.md.The current purchase budget is zero;we seek clarification rather than subscription activation or acceptance of commercial terms.Please identify any component that cannot be supplied under an eligible permitted route.

Kind regards,
[Your name]
[Institution / student status,if applicable;do not claim an affiliation that is not held]
[Reply contact]
'''
 email=readable(email).strip()+'\n'
 report(OUT,'NSE_DATA_ACCESS_ENQUIRY.md',f'''# Exact email draft — unsent

The recipient addresses were verified against [NSE Data & Analytics]({CONTACT}) and the [research application route]({INIT}).The human must fill the three identity/contact placeholders and attach the two named files before choosing to send;no student status,institution,signature or permission is invented.This mission sends nothing,submits no form and accepts no terms.

```text
{email.strip()}
```

Attachments prepared in this directory:`NSE_TECHNICAL_REQUIREMENTS.md` and `REVISED_RESEARCH_OBJECTIVE.md`.An exact `.eml` text draft is also supplied for review;it is not an outbox item or a sent message.
''')
 with (OUT/'NSE_DATA_ACCESS_ENQUIRY.eml').open('x') as f:f.write(email)
 report(OUT,'APPROVAL_DEPENDENCY_MATRIX.md','''# Independent human/provider gates

| Gate | Current state | Exact next decision/evidence | Authority implied? |
|---|---|---|---|
| Proposed scientific revision |Prepared distinct identity;not approved |Human decides whether.03 precision/coarse-estimation objective and2.3–2.55-year budget are worth pursuing |None |
| Provider enquiry |Draft/contact/attachments ready for human completion;unsent |Human chooses whether to send and supplies true identity/status |No acceptance of terms or purchase |
| Source entitlement/completeness |BLOCKED |Provider confirms eligible purpose,permitted automation/retention,complete scope,current format and zero-cost feasibility |Public links confer none |
| Source-quality Stage1 |OFF |Separate explicit capture authority after rights and affected current-format qualification;bounded30–90 days |No forecast recording or scheduling grant |
| Stage2 scientific freeze/start |PROPOSED |Human approval of exact design,source qualification,calendar/clock/censor rules and retained bindings |No automatic start after quality |
| Genuine prediction/outcome recording |DISABLED |Separate authorized genuine entrypoint/recording design and acceptance;current framework is QA only |Synthetic flags cannot authorize it |
| Scheduling |DISABLED |Separate explicit reviewed operator instruction after all preceding gates |No job created |
| Economics / Stage3 confirmation |UNRESOLVED/UNSPECIFIED |Dated costs,capacity,meaningful effect and independent future confirmation design if justified |No net-alpha or power claim |
| Trading/deployment |OUT OF SCOPE |Not considered by this mission |Prohibited |

If rights,complete replay retention or a useful scientific objective cannot be justified,preserve the concept and do not start.No gate combines Rank registration with RAMA-X science or access permissions.
''')
 report(OUT,'FINAL_REVISED_RESEARCH_DECISION.md','''# PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW

Select objectiveC:source qualification first,then a fixed precision-focused estimation study,and only a separately justified future confirmatory proposal.The old.005 efficacy question remains underpowered;no effect threshold was inflated to claim quick success.Target95% interval half-width≤.03 and effective-date proxy≥40,with504 fixed scheduled dates and explicit breadth,coverage,maturity and failure gates.This is coarse learning,not reliable detection of small alpha.

The revision resolves the written daily-admission mismatch,defines share-unit/entitlement ordering and entry semantics,retains exact snapshot/review bytes with source-prefix replay,and separates negative intervals from negative point estimates.Focused synthetic wrappers reuse the sealed archive,version resolver,score functions,matched IC and bootstrap.No original collector/model/protocol was changed.No genuine data,fit,backtest or new alpha result was produced.

Current official documents establish public source families and provider enquiry contacts,not this project's automated-use entitlement or complete free feed.Eligibility,purpose,retention,current UDiFF normalization,complete status/action/terminal scope and resource adequacy remain BLOCKED.The enquiry and two attachments are prepared and unsent;identity placeholders require truthful human completion.Pricing information may be requested without authorizing a purchase.

Conditional milestones after future authorization:30–90calendar days for source quality,about9–11months for one descriptive estimate,and2.3–2.55years for a fixed final estimation decision.Optimistic/base half-widths are about.013/.029;conservative about.065 with failed coverage and ESS.A large/informative bound is possible;small-effect confirmation is not promised.Any failed gate or inadequate precision remains blocked/inconclusive without post-result extension.

Worth considering only if the human values feasibility/coarse estimation and accepts its budget.If fast proof of.005 or net tradable alpha is the requirement,do not begin.The next practical human decisions are whether this revised objective is useful enough for scientific review and whether to send the exact provider enquiry.No prospective collection,recording,scheduling or approval is authorized now.
''')
 # Auditable reuse and predecessor evidence manifest.
 refs=[ROOT/'outputs/rama_x_scientific_permission_review/v1/completion_receipt.json',ROOT/'outputs/rama_rank_human_decision_review/v1/completion_receipt.json',
  ROOT/'outputs/rama_x_accelerated_prospective/v1/protocol_config.json',ROOT/'outputs/rama_x_prospective_program/v1/prospective_momentum_protocol_PROPOSED.json',
  ROOT/'outputs/rama_x_prospective_program/v1/forward_runway_assumptions.json',ROOT/'outputs/rama_x_exploratory_b2_v1/v1/results.json',
  ROOT/'outputs/rama_x_ax2_official_recovery/v2/scientific_decision.json',ROOT/'outputs/rama_x_ax2_official_recovery/v2/frozen_gate_reassessment.csv',
  ROOT/'outputs/rama_x_universe_evidence_pilot/v1/pilot_result.json',ROOT/'outputs/rama_x_20220103_bridge/v1/single_date_decision.json']
 for d in ['rama_rank_human_decision_review','rama_rank_inactive_authorization_review','rama_rank_candidate9_acceptance','rama_rank_entrypoint_review','rama_rank_guard_unblock','rama_x_scientific_permission_review','rama_x_accelerated_prospective','rama_x_prospective_program']:
  refs.extend(sorted((ROOT/'outputs'/d/'v1').glob('*.md')))
 for folder in ['research/safety_control_capture','research/rama_accelerated/v1','research/rama_readiness_program/v1']:
  refs.extend(sorted((ROOT/folder).glob('*.py')))
 manifest=dict(recorded_at_utc=now(),sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(refs))},
  new_source_document_extracts={str(p.relative_to(ROOT)):digest(p) for p in sorted(OUT.glob('source_verification_*.json'))},
  reused_without_source_changes=['inactive collector/raw manifest','amendment resolver','feature/scoring model','matched IC','gap-preserving bootstrap'],
  real_UDiFF_transport_normalization='BLOCKED_NOT_IMPLEMENTED',new_proposed_protocol_hash=sha(cfg))
 for folder in [RANK,OUT]:save(folder/'evidence_and_reuse_manifest.json',manifest)
 print(canonical(dict(reports_written=True,required_X_documents=16,rank='AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION',X=cfg['state'])))
if __name__=='__main__':main()
