"""Bounded final decisions, dependencies, alternative design and preservation."""
import inspect
import xml.etree.ElementTree as ET
from common import *
from research.safety_control_capture import binding
from research.safety_control_capture.adapter import SafetyRecorder
from research.prospective_b45.ledger import sha


def test_receipt(p,expected):
    s=ET.parse(p).find('testsuite')
    assert s is not None and int(s.get('tests'))==expected
    assert all(s.get(k)=='0' for k in ['failures','errors','skipped'])
    return dict(xml=str(p.relative_to(ROOT)),sha256=digest(p),passed=expected,failed=0,errors=0,skipped=0,
        scope='Fresh authored scratch/adversarial tests; not a new external independent-acceptance verdict')


def main():
    tests=dict(rank=test_receipt(A/'guard_tests.xml',18),universe=test_receipt(B/'bridge_tests.xml',22),unique_passed=40)
    for out in [A,B]:save(out/'test_receipt.json',tests)
    p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,sha(p))
    owner=next(c for c in SafetyRecorder.__mro__ if '_approved' in c.__dict__)
    source,line=inspect.getsourcelines(owner._approved);guardpath=Path(inspect.getsourcefile(owner._approved))
    save(A/'guard_binding_receipt.json',dict(checked_at_utc=now(),candidate9_protocol_hash=sha(p),processing_hash=sha(p['processing']),
        code_pins=len(p['processing']['code_hashes']),data_pins=len(p['processing']['data_hashes']),
        method_owner=owner.__module__+'.'+owner.__name__,file=str(guardpath.relative_to(ROOT)),line=line,
        file_sha256=digest(guardpath),source=''.join(source),candidate9_modified=False,new_deployable_code=False,
        recorder_constructor_used=False,production_config_used_for_fixture=False))
    deps=[
        dict(dependency='Accepted candidate9 engineering identity',status='PASS_RETAINED',covered='15 sealed independent tests and accepted inactive processing repairs;95 code/13 data pins remain exact',unverified='Live deployment/data/power-loss completeness beyond accepted scope',needed='Preserve immutable identity',human_authorization=False,fresh_acceptance_if_changed=True),
        dict(dependency='Inherited genuine-write guard',status='DELIBERATE_AUTHORIZATION_BARRIER',covered='Actual base approval parsing and denial reproduced in18 new tests; genuine branch always denies',unverified='No registered genuine path exists in this inactive candidate',needed='Do not remove or bypass; separately authorize registered deployment design if desired',human_authorization=True,fresh_acceptance_if_changed=True),
        dict(dependency='Protocol registration',status='FAIL_NOT_REGISTERED',covered='Existing registry remains revision4 and approval/activation false',unverified='New external registration and actual executing-entrypoint binding',needed='Explicit separate registration authorization with exact expected registry precondition; remain OFF',human_authorization=True,fresh_acceptance_if_changed=False),
        dict(dependency='Scientific design approval',status='FAIL_ABSENT',covered='Frozen scientific sections retained',unverified='Design/power/cohort/real data/calendar/action qualification',needed='Separate human scientific review; tests cannot supply it',human_authorization=True,fresh_acceptance_if_changed=False),
        dict(dependency='Registered adapter or authorization implementation',status='NOT_IMPLEMENTED_NOT_AUTHORIZED',covered='No technical defect conclusively identified; no repair justified here',unverified='Intended registered-entrypoint proof, processing closure and before-append checks',needed='Only after scope authorization: new version/identity, pinned source, safe scratch matrix and fresh independent acceptance before registration/deployment consideration',human_authorization=True,fresh_acceptance_if_changed=True),
        dict(dependency='Passive operator authorization',status='FAIL_ABSENT',covered='OFF config has null approvals/start/review',unverified='Distinct ordered hash-bound design and passive proof, expiry, future signal, nontrading destination/namespace',needed='Separate dated human passive-collection instruction for reviewed immutable identity',human_authorization=True,fresh_acceptance_if_changed=False),
        dict(dependency='Live evidence and disable/restart readiness',status='UNKNOWN',covered='Read-only source-binding checks and scratch fail-closed/retry/concurrent probes',unverified='Actual future source/calendar/identity/actions, monitoring and safe-disable deployment',needed='Non-recording preflight for a separately authorized future slot; retain ledger, approvals and OFF rollback templates',human_authorization=True,fresh_acceptance_if_changed=True),
        dict(dependency='Recorder activation',status='FAIL_OFF_PAUSED',covered='No activation or runtime mutation',unverified='All prior gates and final commit-time approval checks',needed='Separate explicit activation authorization only after all gates and safe-disable readiness; no automatic restart',human_authorization=True,fresh_acceptance_if_changed=False)]
    table(A/'operational_dependency_checklist.csv',deps)
    save(A/'decision.json',dict(recorded_at_utc=now(),decision='DELIBERATELY_BLOCKED_BY_AUTHORIZATION',collection='NO_GO',
        technical_defect_conclusively_identified=False,repair_required_by_evidence=False,repair_implemented=False,
        missing_test_evidence='Registered genuine deployment not tested because no authorized registered implementation exists',
        environmental_limitation='None needed to explain current guard denial',
        approvals_cannot_be_replaced_by_tests=True,accepted_candidate9_changed=False,
        next_milestone='Human decision on a versioned registered-entrypoint and registration/design workflow; no guard-removal authorization inferred',
        independent_acceptance_required_for='Any future new or changed pinned deployment/authorization processing identity; not performed here'))
    report(A/'GENUINE_WRITE_DECISION.md','''# RAMA-Rank — deliberately blocked by authorization

The blocker is the intentional inactive-candidate authorization barrier, not a conclusively demonstrated code defect or an environment failure. No inactive repair or registered overlay is implemented. Candidate9 and its scoped independent engineering PASS remain unchanged. Prospective collection remains **NO-GO**.

The actual method owner is `research/safety_b493/adapter.py:36`. `_approved` first invokes the real base checks in `research/monthly_b491/adapter.py:47`, checks approved first-signal scope at line39, then rejects every non-QA call at line40 with `UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN`. Candidate9 `research/safety_control_capture/binding.py:40` separately rejects self-authorization flags. A registry pointer, fabricated approvals, QA result or task message cannot enable this path.

New scratch fixtures use uninitialized objects, SYNTHETIC_QA files and an absent scratch ledger path. Only settings loading is redirected; actual base approval parsing/hash checks run. Even synthetically correct approvals cannot cross the non-QA branch. The qa=False flag is an in-memory branch test, not a genuine recorder instance or activation. No recorder constructor, record call, account API or real database is used. One `_write` entrypoint test proves denial before its event reader or ledger constructor; no append occurs.

**18 fresh tests pass:** valid base QA proof control; OFF/pause, identity/namespace, order/availability, expiry/trading/start denials; source-pin/self-authorization rejection; changed controls/approval bytes; fresh retries/restarts;12 concurrent isolated denials; and pre-ledger write denial. `guard_reproduction.json` retains six named witnesses plus12 concurrent denials. These calls are not additional unique test counts. Concurrency evidence concerns authorization calls only, not real append durability or an unimplemented deployment route.

Candidate9's earlier15 independent tests cover accepted processing repairs within their sealed scope. They do not grant registration, scientific approval, human collection authority or live evidence qualification. No new independent acceptance cycle was run. The new18 tests are authored engineering probes, not an independent approval substitute.

The exact authorized workflow must first have a human decision defining whether a registered deployment is intended, the executing entrypoint and a versioned external binding. No guard bypass is authorized here. If that future design changes any pinned processing code, it is a new inactive identity and needs source/concurrency/fail-closed/restart testing plus fresh independent acceptance before registration/deployment consideration. Existing candidate9 acceptance cannot transfer to it. Registration itself needs separate explicit authorization. Scientific design approval is another human gate; scoped engineering tests cannot supply it. Fresh, distinct, ordered passive authorization must then bind the exact model/protocol/processing, destination/namespace, future first signal, expiry and nontrading scope. A non-recording live data/calendar/action preflight and separate explicit activation instruction are still required.

The full gate-by-gate checklist is `operational_dependency_checklist.csv`. Disable/rollback remains: retain OFF/paused, stop append capability through an authorized control path if ever deployed, preserve all ledger/approval history, restore only a reviewed inactive reference and require explicit review before restart. Never rewind a ledger or reuse approval across identities.

**Next milestone:** one human scope decision on the registered-entrypoint and registration/design workflow. No technical repair is presently justified, no automatic implementation follows, and all collection controls remain OFF.
''')
    matrix=[
        ('Frozen decision/calendar/window','PASS','09:00 IST3Jan; d-2=30Dec; exact60 sessions5Oct–30Dec including4Nov special','proof_specification.json','No date/lag substitutions'),
        ('Exact archived master version availability','PASS_BOUND_ONLY','1,784 rows; SHA256 and indexed payload SHA1 match; captured2Jan15:49:32UTC','complete_raw_evidence_manifest.json','Bound only for those bytes, not original publication or effective3Jan state'),
        ('Complete master-to-cutoff change scope','UNKNOWN','42,028-second bridge; modern dated index/positive notices do not certify all intervening changes','dated_effective_event_facts.csv','Complete dated status/instrument scope and authenticated version/change coverage needed'),
        ('Stable identity and unique active series','FAIL_UNRESOLVED_ASOF','NATNLSTEEL appears EQ andBE underoneISIN; GULPOLY change found; MICEL other-exchange notice only','security_qualification_matrix.csv','Authoritative NSE series chronology and stable security lineage with pre-cutoff exact-version bounds'),
        ('Ordinary fully paid instrument exclusions','UNKNOWN_COMPLETE_SCOPE','115 daily-only EQ securities classifiedETF;2 masterEQ rows partlypaid; neither seriesEQ nor a name proves full instrument scope','master_vs_daily_EQ_reconciliation.csv','Complete dated instrument/status master; retain positive exclusions'),
        ('252 supported listing sessions','UNKNOWN_QUALIFIED_LINEAGE','Reported dates/local calendar provide content-only counts;721 names pass combined content screens','security_qualification_matrix.csv','Do not backdate currentISIN to issuer listing; qualified lineage/listing history required'),
        ('60 canonical positive-share INR turnover observations','PASS_CONTENT_ONLY','99,590 rows with all60 dates;1,339 masterEQ names have60 positive observations','exact60_source_content_NOT_QUALIFIED.csv','Historical byte/version availability and full unit/action scope remain missing'),
        ('Historical source versions and corrections','UNKNOWN','Annual snapshots and modern official downloads lack exact historical bar availability/correction bounds','artifact_availability_matrix.csv','Archived versions or independently supported bounds tied to exact bytes; no assumed lag'),
        ('Corporate actions/share units','UNKNOWN_COMPLETE_SCOPE','2,243 positive action observations; dated Tata/Reliance conversion and retained split facts','positive_actions_warmup_and_outcome_NOT_QUALIFIED.csv','Complete dividends/rights/bonus/split/merger chain; temporaryISINs and share eras cannot be concatenated'),
        ('Momentum warmup total-return intervals','FAIL_NOT_QUALIFIED','231 intervals24Dec2020–1Dec2021 require starting level23Dec2020; no feature computed','proof_specification.json','Qualify exact versions and compatible unit/cashflows before computing momentum'),
        ('Exit and terminal treatment','UNKNOWN_COMPLETE_PAYOFF_SCOPE','20-session endpoint31Jan; GDL/MANGTIMBER/NTL/GTNTEX/PATSPINLTD events fall within horizon','exit_and_non_survivor_coverage.csv','Entitlements/conversions/cash and implementation dates missing; no zero/last-price fallback'),
        ('Frozen dynamic100 membership','FAIL_NOT_ESTABLISHED','0 fully qualified securities; actual frozen diagnostic denies incomplete full-pool scope','frozen_eligibility_denial.json','Need all mandatory pool/individual gates before deterministic top100; no provisional100 emitted'),
        ('Full study sample/fold/cost gates','NOT_EVALUATED_BLOCKED','Single-date feasibility cannot satisfy full2010–2023 history,500 evaluation dates or fold/outcome gates','outputs/rama_x_next_program/v1/proposed_protocol_config.json','No scaling, fitting, performance selection or alpha inference')]
    table(B/'complete_qualification_matrix.csv',[dict(dependency=a,status=b,evidence=c,artifact=d,remaining_exact_requirement=e) for a,b,c,d,e in matrix])
    counts=read(B/'reconstruction_counts.json')
    save(B/'single_date_decision.json',dict(recorded_at_utc=now(),decision='FAIL',meaning='Mandatory evidence requirements not met; UNKNOWN scopes are not asserted absent',
        cutoff='2022-01-03T09:00:00+05:30',source_master_rows=1784,distinct_source_securities=1783,reported_EQ_rows=1572,
        master_EQ_daily_EQ_matching_symbols=1549,content_only_screen_names=721,fully_qualified_securities=0,
        selected100_verified=False,master_to_cutoff_bridge_complete=False,primary_blocker='Complete dated master/status/instrument change scope and exact pre-cutoff version coverage remain unproved',
        additional_blockers=['Qualified bar versions/correction scope','Stable identity and active series','Complete action/share-unit lineage','Exit conversion/entitlement payoff scope'],
        free_source_limitation='Bounded free sources provide positive facts but not complete authenticated historical versions/change logs',
        logically_unprovable_from_current_bytes='Original release clocks and unseen intervening revisions cannot be deduced from filenames, embedded dates or modern retrieval alone; not claimed impossible with additional historical archives',
        full_expansion='NO_GO',additional_pilot_dates_validated=0,model_fits=0,features_computed=0,
        prior14date_qualified_count_remains=0,prior_scientific_history_unchanged=True,
        next_milestone='Review and preregister one new prospective version-capture data design before any collector is enabled'))
    report(B/'SINGLE_DATE_DECISION.md','''# 2022-01-03 historical universe bridge — FAIL

**0 securities are fully qualified and no100-name membership is certified.** Mandatory evidence is missing; this is not proof that the historical pool did not exist. No momentum, outcome performance or model was computed. The previous14-date qualification remains0/14 and the completed negative volume history is unchanged.

Reconstruction preserves **1,784 archived rows representing1,783 distinct securities**, including1,572 reportedEQ,182BE and30BZ rows. The exact master bytes have an independently indexed capture bound of2022-01-02T15:49:32Z,11h40m28s before the decision cutoff. This proves availability of that version only. Its generation/original release clock, complete eligible-scope semantics and all effective changes through09:00 IST are not thereby certified.

On3January,1,549 archivedEQ symbols also appear as tradedEQ;23 do not. There are117 dailyEQ names outside archivedEQ:115 are in the official post-sessionETF file, while GULPOLY and MICEL are archivedBE. Absence of a trade is not a suspension/delisting proof, and post-session trading is not pre-open eligibility. The master also contains NATNLSTEEL inEQ andBE under the same ISIN, plus partlypaid PATINTPP and VLIFEPP labeledEQ. All raw identifiers/values are retained. No silent deduplication, survivor substitution or paid-up inference admits them.

The exact60-session content window is5October–30December2021, including4November's official special session.99,590 source rows are retained.1,339 masterEQ names have60 positive observations under identical reportedISINs.721 meet the additional content-only reported-listing-date, paid-up and₹20million median-turnover screens. These721 are **not qualified candidates or a top100**: stable lineage, complete master/status scope, historical source versions and full actions/units/payoffs remain unqualified.31December and3January observations were used only for identity reconciliation, never liquidity. Across those dates and30December,4,993 overlapping official/providerEQ positions match OHLC,volume,turnover andISIN, with0 conflicts and no overwrites.

New free evidence is materially useful. The saved29Dec–3Jan NSE index contains90 returned records;20 bounded downloads all succeeded. NSE SURV50857, dated31December, explicitly changes GULPOLY BE→EQ effective3January. SURV50843 contains future4January changes, including SINTEX; they must not be applied a day early. The other-exchange MICEL notice is retained as corroboration, not NSE authority. UNITEDPOLY has a dated main-board migration, while the forthcoming CMSINFO notice explicitly leaves its listing date to another circular. Tata/Reliance fully-paid conversions retain temporary ISIN distinctions. No isolated notice establishes a complete universe-wide action or change history.

Relevant terminal facts now include GDL/MANGTIMBER suspension5January, NTL suspension6January and GTNTEX/PATSPINLTD suspension12January with delisting19January. These dates fall within the frozen20-session outcome horizon ending31January. Notices do not supply complete merger conversions or shareholder entitlement/payoff implementation. The3January notices have no proven release time before09:00. Later exits never erase earlier eligibility; unknown payoffs stay unknown and count against gates. Earlier DHFL/LAKSHVILAS/SINTEX evidence is preserved separately.

The **first exact blocker** remains a complete, historically time-qualified master/status/instrument change scope from the archived version through the cutoff. Individual source bounds, lineage/action/unit chains and terminal payoffs also remain mandatory. `complete_qualification_matrix.csv` states every dependency; `security_qualification_matrix.csv` retains all1,784 source rows and reasons; `frozen_eligibility_denial.json` records rejection by the unchanged diagnostic before ranking.

This is a bounded free-source limitation, not a claim of logical impossibility with genuine historical member/extranet archives or contemporaneous capture logs. However original release clocks and unobserved corrections cannot be reconstructed from present bytes, dates and filenames alone. The2024 NSE circular documents public MII master dissemination effective5February2024; the earlier2022 route probes were anachronistic and do not prove older legacy masters never existed. The2008 security-format notice documents a richer legacy extranet master, but no2022 payload/log was recovered.

**22 new adversarial tests pass.** They exercise future listings, later delistings, series timing, identity/unit mismatch, revised/missing sources, duplicate securities/symbols, future liquidity, exact cutoff/bound logic, specials and unknown exits. These are newly authored tests against unchanged frozen eligibility code; no external independent acceptance is claimed.

Full expansion and additional-date validation are stopped because this single-date bridge did not pass. `PROSPECTIVE_DATA_DESIGN.md` is the one alternative data design, inactive and separately registerable. **Next milestone:** review/preregister that new version-capture design before any data collector is enabled. It grants no RAMA-Rank registration, design approval, activation or trading authority.
''')
    report(B/'PROVENANCE_AND_EFFECTIVE_DATES.md','''# Provenance and effective-date limits

`complete_raw_evidence_manifest.json` verifies42 retained source artifacts; `adjacent_reconciliation_scope_receipt.json` additionally binds both annual provider inputs used in the three-date audit. Every new retrieval has original raw bytes, URL, SHA256, HTTP status and actual2026-10-30 UTC retrieval time. Existing raw files are referenced by protected path/hash and original receipts, not copied with a fabricated historical timestamp. Where an old provider retrieval clock is unavailable it is explicitly UNKNOWN; mtime is not substituted. No paid source or credentials were used.

All20 requests are retained in three bounded plans/receipt files:8 initial,11 indexed circulars and1 targeted GULPOLY ASM follow-up. No retries, Wayback rate-limit bypass, unrestricted scraping or other pilot-date expansion occurred. The current90-record historical circular index provides locatable dated notices, not an authenticated complete2022 release/version log.

Separate effective facts and availability are recorded in `dated_effective_event_facts.csv` and `artifact_availability_matrix.csv`. Only the exact archived master has a supported old availability bound. Modern-downloaded circulars can establish stated effective events, but embedded dates alone do not prove that these exact versions, annexures or corrections were available before the2022 cutoff. No arbitrary lag is used. Recovered3January notices are particularly not assumed available before09:00. A future effective4January notice cannot change3January admission even if announced earlier.

`manual_document_annotations.json` records visual verification of six dated PDF headers, with rendered-page hashes. Original PDFs/ZIPs remain authoritative; extracted text and spreadsheet cells are derived. Tesseract lacks English traineddata in this environment; its errors are retained, and rendered pages were inspected directly. No OCR package or language file was installed. CML50827 actually prints a January03,2021 effective date in a30December2021 notice; the year is retained as written and normalized effective date remains unknown. The prior reports are not silently corrected.

The8-column archived listing file has listing date/paid-up/face/ISIN/series fields, but lacks the legacy instrument/status/token fields and completeness/revision guarantees needed for full membership. NSE's [legacy specification](https://nsearchives.nseindia.com/content/circulars/cmtr11581.htm) describes richer security.gz/nnf_security.gz fields on extranet. The [MII channel notice](https://nsearchives.nseindia.com/content/circulars/MSD60315.pdf) gives a public website start of5February2024; it does not make a2022 modern master path meaningful or certify old files unavailable globally.

Positive action rows cover the required warmup starting level23December2020 through the31January2022 outcome horizon. Their2243 observations are not a complete action scope, unique independent actions or dated announcement/version proof. No factor is applied. Old and new split ISINs, ex-date unit changes, record-date changes, partlypaid conversions and temporary issuance ISINs remain separate. No present adjusted history enters the reconstruction.
''')
    cfg=read(ROOT/'outputs/rama_x_next_program/v1/proposed_protocol_config.json')
    alternative=dict(schema='RAMA_X_PROSPECTIVE_VERSION_CAPTURE_DATA_DESIGN_PROPOSAL_V1',status='INACTIVE_UNREGISTERED_NOT_COLLECTING',
        different_from_original_historical_study=True,prior_scientific_results_preserved=True,
        universe_rules=cfg['universe'],hypothesis_reference=cfg['hypothesis'],model_parameters_not_changed_or_fitted=True,
        activation_requires='Separate review/preregistration and explicit research data-capture authorization; no rank authority implied',
        data_namespace='A new versioned research archive, never a genuine ledger or recorder destination',
        sources='Free official dated instrument/status master plus change/action/exit notices and canonical CM bars; validate completeness scope before use',
        timing='Use actual receiver first-seen UTC for exact response bytes; before09:00 IST cutoff only; bars through d-2',
        versions='Append raw bytes+URL+response headers+SHA256+observed time+embedded date+effective dates; immutable retrieval chain; no historical backfill availability claims',
        identity='Separate stable security lineage from time-varying symbols, ISINs and share units; unknown merges block',
        scope='Complete historical pool from each qualified captured date; keep subsequent disappearances and suspensions',
        warmup='No predictor admission before253 compatible captured daily price levels supporting252 return intervals and required listing/identity/action scopes; no assumed old vintage',
        first_scoring_date='First prespecified monthly universe decision after all warmup/scope gates pass; never choose date using returns',
        exits='Track all held/selected identities forward; unknown terminal entitlement remains unknown and counts against coverage',
        future_experiment='Separate prospective statistical preregistration with fixed matched arms, chronological fit/label availability and sample gates; this dataset proposal authorizes no fitting',
        costs=dict(purchases=0,subscriptions=0,messages=0),capture_jobs_installed=0,collector_run=False,model_fits=0)
    save(B/'prospective_data_design_PROPOSED.json',alternative)
    report(B/'PROSPECTIVE_DATA_DESIGN.md','''# One alternative: prospectively captured versioned NSE research dataset

This is a **new inactive data-design proposal**, not a relaxation or replacement of the frozen2010–2023 momentum study. Its machine-readable specification is `prospective_data_design_PROPOSED.json`. No collector, scheduler, protocol registration, model or genuine recorder is created or enabled.

Before starting, separately review/preregister the capture protocol, complete-source scope and start rule. Use a new research archive independent of the47-event genuine ledger. Capture the full official security/instrument/status master and applicable dated change records, actual-session CM bars/turnover, corporate actions and terminal entitlements. Validate which population each source covers, including nontrading/suspended securities; an incomplete current trading list does not become complete merely because capture is prospective. Use free official routes only and stop on missing mandatory scope.

For every response retain URL, raw bytes, SHA256, actual receiver first-seen UTC, response headers, embedded dates and any independently established publication bounds. Archive versions immutably and keep retrieval/version chains. Never backfill availability for old bytes or let later corrections rewrite a past decision. At09:00 IST, use only versions actually captured before cutoff and raw price/liquidity through d-2. Keep effective time and availability time distinct. Instrument exclusions, status changes and stable lineage must all be known before admission. Symbols, ISINs, share units and temporary issuance identifiers are distinct fields.

Retain the proposed ordinary fullypaidEQ pool,100-name monthly liquidity rule,60 exact sessions,₹20million threshold,252 supported listing sessions and stable-identity tie break. Keep later delisted or renamed issuers in past cohorts. Unknown source/action/status scopes block admission rather than trigger survivor substitution. For a name to enter predictor research, require253 compatible captured price levels supporting the needed252 return intervals and qualified unit/cash/action history. An old downloaded history cannot replace that warmup without independent exact-version evidence. The first scoring date is determined by the preregistered warmup/completeness rule at a monthly decision, never by performance.

Track dividend/rights/merger/delisting entitlement and implementation dates through the frozen20-session outcome horizon and beyond any pending terminal claim. Unknown payoff remains missing and counts against gates; no zero, forced last-price liquidation or future survivor filtering. Labels/revisions may inform a fit only after actually known. A later prospective experiment must separately freeze chronological training/validation/evaluation periods, fixed matched momentum arms, all existing sample/outcome gates and multiplicity/exposure disclosures before any fit. Long warmup and adequate new training/evaluation history are real time costs, not grounds to borrow unsupported vintages.

Audit capture completeness without using returns, checkpoint manifests after each scheduled batch, resume only missing explicit requests, and preserve failed/late responses. Fixed bounded acquisition/cost limits belong in that preregistration; no unrestricted crawler is proposed. The scientific result remains the completed negative volume evidence and a blocked historical momentum proposal. This design creates a route to defensible future observations; it does not certify past alpha or authorize operational collection in RAMA-Rank.

**Next milestone:** review and preregister this exact new data-design/start rule before enabling any capture. No further historical repair/audit cycle or model fitting follows automatically.
''')
    report(B/'REPRODUCTION.md','''# Reproduction and stopping point

Run from `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_unblock/v1/verify.py
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_unblock/v1/test_guard.py research/rama_unblock/v1/test_bridge.py --basetemp=/tmp/rama_unblock_review
```

These read-only/cache and scratch checks do not fetch, activate or train. Do not write new JUnit output into sealed directories. Producer scripts use exclusive creation and should not be rerun into occupied versions. The exact20 requests and URLs are in the three acquisition plans/receipts;42 source artifacts plus the reconciliation-input receipt bind all reused bytes. Derived extraction can resume only when existing extracted bytes are identical. Its initial OCR invocation failed because traineddata is absent; that environment limitation is retained and resolved by direct page inspection, not silently treated as source proof. No production code changed, so no new repair acceptance cycle was justified.

Both track decisions,40 distinct new test results and preservation are sealed. The historical bridge FAIL forbids automatic full acquisition, extra pilot dates or a momentum fit. The guard's deliberate denial forbids prospective recorder use. Future work needs the explicit milestones in the two decisions.
''')
    # Read-only final preservation. No further work is performed on protected
    # sources, databases, controls or prior reports.
    baseline=read(B/'preservation_baseline.json');bad=[n for n,h in baseline['sha256'].items() if not (ROOT/n).is_file() or digest(ROOT/n)!=h]
    assert not bad,bad
    state=module('unblock_final_preservation',ROOT/'research/ax2_official_recovery/integrate.py').preservation()
    assert state['ledger']==baseline['state']['ledger']
    prior=[check_seal(ROOT/n) for n in [
        'outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json',
        'outputs/rama_x_next_program/v1/completion_receipt.json',
        'outputs/rama_rank_operational_readiness/v1/completion_receipt.json',
        'outputs/rama_x_universe_evidence_pilot/v1/completion_receipt.json',
        'outputs/rama_x_exploratory_b2_v1/v1/completion_receipt.json']]
    preservation=dict(recorded_at_utc=now(),protected_files=len(baseline['sha256']),matched=len(baseline['sha256']),mismatches=[],
        baseline_sha256=digest(B/'preservation_baseline.json'),state=state,prior_seals=prior,
        candidate9_source_changes=0,registration_changes=0,approvals=0,activations=0,genuine_appends=0,
        genuine_predictions=0,genuine_outcomes=0,model_fits=0,orders=0,account_actions=0,paid_purchases=0,external_messages=0)
    for out in [A,B]:
        save(out/'preservation_receipt.json',preservation)
        report(out/'PRESERVATION_RECEIPT.md',f'''# Preservation PASS

All {len(baseline['sha256']):,} protected baseline files match exactly. All five referenced prior seals pass. The inherited5,917 protected files and130 runtime files match; operational/account databases, active registry, approvals and environment metadata are unchanged. Secret contents were neither read nor hashed.

The genuine ledger remains47 events with head `{state['ledger']['head']}`, zero genuine predictions/outcomes and OFF mode. Latest candidate controls remain OFF/paused with null approval/start/review references. Frozen Ridge SHA256 remains `{state['model_sha256']}`. Candidate9 and all prior protocols/results are unchanged.

Work is additive in the two new output namespaces and `research/rama_unblock/v1`, with isolated temporary fixtures. No repair to accepted code, registration, approval, activation, genuine append, fit, order, account action, paid purchase or message occurred. Eighteen guard plus22 bridge tests pass. `preservation_receipt.json` retains detailed checks; `completion_receipt.json` seals artifacts and new research code.
''')
        save(out/'combined_handoff.json',dict(recorded_at_utc=now(),rank='DELIBERATELY_BLOCKED_BY_AUTHORIZATION',rank_collection='NO_GO',
            universe_bridge='FAIL',reconstructed_distinct_source_securities=1783,reported_EQ_rows=1572,fully_qualified_securities=0,
            selected100_verified=False,tests_passed=40,model_fits=0,recorder='OFF',
            rank_report=str((A/'GENUINE_WRITE_DECISION.md').relative_to(ROOT)),bridge_report=str((B/'SINGLE_DATE_DECISION.md').relative_to(ROOT)),
            next_rank_milestone='Human registered-entrypoint/registration/design scope decision; fresh independent acceptance only if future processing code changes',
            next_data_milestone='Review/preregister inactive prospective version-capture data design before any collector',
            no_unsolicited_cycles=True))
    code=ROOT/'research/rama_unblock/v1'
    for out in [A,B]:
        files=sorted(p for folder in [out,code] for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json')
        save(out/'completion_receipt.json',dict(sealed_at_utc=now(),sha256={str(p.relative_to(ROOT)):digest(p) for p in files},
            scope='Bounded guard/evidence unblock mission; no deployment or scientific execution authority'))
    print(json.dumps(dict(rank='DELIBERATELY_BLOCKED_BY_AUTHORIZATION',bridge='FAIL',qualified=0,tests_passed=40,
        protected=len(baseline['sha256']),seals=[check_seal(out/'completion_receipt.json') for out in [A,B]]),indent=2))


if __name__=='__main__':main()
