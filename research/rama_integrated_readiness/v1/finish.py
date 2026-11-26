"""Seal the bounded readiness mission after tests and preservation pass."""
import csv
import xml.etree.ElementTree as ET
from common import *
from verify_evidence import verify


def csvrows(p):
    with Path(p).open(newline='') as f:return list(csv.DictReader(f))


def main():
    cache=verify()
    suite=ET.parse(B/'readiness_tests_final.xml').find('testsuite')
    assert suite is not None and suite.get('tests')=='39'
    assert all(suite.get(k)=='0' for k in ['errors','failures','skipped'])
    tests=dict(xml=str((B/'readiness_tests_final.xml').relative_to(ROOT)),sha256=digest(B/'readiness_tests_final.xml'),
        passed=39,failed=0,errors=0,skipped=0,xfail=0,
        previous_development_run=dict(xml='readiness_tests.xml',passed=33,not_pooled=True),
        scope='Bounded evidence checks and in-memory inherited guard; no real recorder constructor or writes',
        prior_candidate9_tests='15 retained sealed; not rerun',prior_eligibility_tests='22 retained sealed; not rerun',
        command='PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_integrated_readiness/v1/test_readiness.py --basetemp=/tmp/rama_integrated_readiness_v1_final --junitxml=outputs/rama_x_universe_evidence_pilot/v1/readiness_tests_final.xml')
    for out in [A,B]:save(out/'test_receipt.json',tests);save(out/'cache_verification_receipt.json',cache)
    candidates=[
        'outputs/rama_rank_candidate9_acceptance/v1/proposed_registration_record_DRAFT.json',
        'outputs/rama_rank_candidate9_acceptance/v1/candidate9_acceptance_verdict.json',
        'outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json',
        'outputs/rama_rank_control_capture_repair/v1/candidate_protocol_revision9.json',
        'outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json',
        'outputs/b4_9_1/v1/active_registry.json',
        'outputs/b4_9_1/v1/proposed_protocol_revision4.json',
        'research/safety_b493/adapter.py','research/monthly_b491/adapter.py',
        'research/safety_control_capture/adapter.py','research/safety_control_capture/binding.py']
    save(A/'registration_review_inputs.json',dict(recorded_at_utc=now(),inputs=[dict(file=p,sha256=digest(ROOT/p)) for p in candidates],
        use='Review only; exact accepted source references, not a registry update',
        accepted_candidate_protocol_hash=read(A/'binding_and_guard_trace.json')['candidate_protocol_hash'],
        accepted_candidate_processing_hash=read(A/'binding_and_guard_trace.json')['candidate_processing_hash'],
        required_future_actions=['External versioned registration and executing-entrypoint binding','Separate scientific design review',
            'Narrow registered genuine-write path resolution under new identity if code changes','Separate passive operator authorization',
            'Live non-recording readiness preflight','Separate explicit activation instruction'],mutations_performed=[]))
    initial=csvrows(B/'exact_qualification_blockers_by_date.csv');final=[]
    for r in initial:
        r=dict(r)
        # A source-session gap in the annual-only diagnostic has now been closed
        # using the full official archives. Do not carry it as a final blocker.
        r['exact_missing_evidence']=';'.join(x for x in r['exact_missing_evidence'].split(';') if not x.startswith('ALL_SYMBOL_ANNUAL_CONTENT_MISSING_SESSIONS:'))
        r['annual_special_session_gaps_closed_as_content']=True
        r['special_source_manifest']='special_session_reuse_manifest.json'
        r['action_identity_evidence']='retained_split_identity_facts.csv'
        final.append(r)
    table(B/'final_qualification_by_date.csv',final)
    summary=read(B/'pilot_result.json');special=read(B/'special_session_reuse_manifest.json')
    decision=dict(recorded_at_utc=now(),pilot_dates=dates(),qualified_dates=0,total_dates=14,
        historical_dynamic100_memberships_verified=0,dated_bhavcopies=14,dated_PR_archives=14,
        source_content_status='PASS',complete_master_status='UNKNOWN_NOT_ESTABLISHED',
        historical_version_availability_status='UNKNOWN_EXCEPT_ONE_CAPTURE_BOUND',
        complete_action_unit_scope_status='UNKNOWN',complete_exit_payoff_scope_status='UNKNOWN',
        primary_exit_documents=4,explicitly_dated_exit_documents=3,undated_exit_notices=1,
        full_protocol_qualification='FAIL',expansion_to_full_experiment='NO_GO',
        archived_exact_master_payloads=1,archived_master_rows=1784,prior_capture_dates=4,
        prior_capture_is_complete_cutoff_master=False,reused_special_archives=8,
        reused_special_all_series_rows=special['raw_rows'],reused_special_EQ_rows=special['EQ_rows'],
        covered_calendar_content_sessions_2017_2023=1733,full_2010_2023_coverage=False,
        final_date_manifest='final_qualification_by_date.csv',
        smallest_next_checkpoint='2022-01-03: close archived-master-to-cutoff status/instrument completeness bridge first; then exact lookback/version/actions/exits',
        model_fits=0,performance_selection=False,feature_tuning=False,
        protocol_relaxed=False,dates_substituted=0,volume_V1_remains_retired=True,
        scientific_decision='Evidence readiness blocked; no alpha inference, vintage certification, or execution permission')
    save(B/'scientific_decision.json',decision)
    save(B/'pilot_result_metadata_clarification.json',dict(original_file='pilot_result.json',
        original_field='dated_exit_documents',original_value=4,
        clarified_meaning='Four collected primary exit documents; only three carry an explicit date in the retrieved content',
        explicitly_dated=3,undated_notice='DHFL_DELISTING / CML49771',
        original_source_and_early_summary_preserved=True,final_summary='scientific_decision.json'))
    report(B/'PILOT_RESULTS.md','''# Historical universe evidence pilot — 0/14 fully qualified

The predeclared 14 dates were kept exactly. **PASS for dated source-content recovery; FAIL for full proposed-protocol qualification; NO-GO for expansion to the full 100-name experiment.** No historical dynamic100 membership has been verified. Unproved source scopes remain UNKNOWN; this is not evidence that those historical securities did not exist.

| Evidence | Result | Practical limit |
| --- | --- | --- |
| Official daily bhavcopies | 14/14, ZIP CRC/header/date/key checks pass | Post-session traded set, not a pre-open master |
| Official PR bundles | 14/14; 28,073 normal-market positions agree on OHLC, quantity and INR turnover; 0 conflicts | No ISIN/status/instrument completeness or original-release clock |
| Archived security master | 1 verified payload, 1,784 rows; exact bytes match independently indexed SHA1 | Capture bound 2022-01-02 15:49:32 UTC, not original publication time or later status bridge |
| Prior archived bytes before pilot cutoff | 4 dates; 10 without retrieved verified prior payload | No date has a complete capture-to-cutoff change/status bridge |
| Positive action observations | 4,273 rows retained with raw purpose/series and provenance | Repeated series/events are not independent actions; complete scope unproved |
| Historical exit examples | DHFL, LAKSHVILAS, SINTEX; 4 primary documents | Positive suspension/delisting/plan facts, incomplete final payoff coverage |
| Existing special-session archives reused | All 8, 15,745 all-series rows, including 12,799 EQ | Closes annual-file session gaps as content, not historical version qualification |
| Full qualified dates / verified100-name sets | 0/14 / 0 | No estimator constructed or fitted |

The dates are 2017-01-02, 2017-07-03, 2018-01-01, 2018-07-02, 2019-01-01, 2019-07-01, 2020-01-01, 2020-07-01, 2021-01-01, 2021-07-01, 2022-01-03, 2022-07-01, 2023-01-02 and 2023-07-03. Every date is FAIL in [final_qualification_by_date.csv](final_qualification_by_date.csv), with exact unresolved fields and evidence references.

All dates lack a complete eligible ordinary-equity pool with dated instrument/status scope and change evidence, qualified historical bar versions, a complete action/share-unit chain and full exit-payoff coverage. The January2017 cutoff additionally needs earlier canonical calendar and60/252-session history; July2017 and January2018 still lack252 local prior sessions. Available listing-date fields cannot substitute for those requirements or backdate current identity fields.

The annual-only diagnostics initially have59/60 observed sessions at six January cutoffs because their special sessions are missing. [special_session_scope_resolution.json](special_session_scope_resolution.json) records the additive resolution using all rows of the existing official archives. The final content diagnostic is [content_liquidity_with_official_special_sessions_NOT_QUALIFICATION.csv](content_liquidity_with_official_special_sessions_NOT_QUALIFICATION.csv). Its counts are not universe membership: observed history is not proven listing age; turnover remains source content without vintage certification. No top100 was selected. All1,733 permitted2017–2023 session dates now have some source content, which does not prove security-level completeness or the required2010–2023 scope.

The pilot demonstrates a bounded reproducible content route, but fails the full historical-evidence feasibility gate. Full acquisition is stopped. [SMALLEST_ALTERNATIVE_ROUTE.md](SMALLEST_ALTERNATIVE_ROUTE.md) gives one exact next evidence checkpoint. V1 remains retired and all prior protocols remain frozen. This mission supports no alpha, operational-readiness or historical-vintage claim.
''')
    report(B/'MEMBERSHIP_AND_EXIT_COVERAGE.md','''# Membership, exits and unit continuity

**Verified historical100-name memberships: zero.** Daily bhav/PR lists show positive traded facts and include ETFs, debt and non-EQ series. They do not certify the complete ordinary fully paid EQ pool, suspended/nontrading candidates or all admissions/removals known before09:00 IST. `traded_set_changes_NOT_MEMBERSHIP.csv` measures observed changes only. No current-survivor list filters these records.

The1,784-row archived master includes symbols, company, series, listing date, paid-up value, market lot, ISIN and face value. It includes SINTEX in BE and omits DHFL/LAKSHVILAS at that capture. Those are facts about that payload. Full instrument exclusions, cutoff status scope and all intervening changes remain unproved. Its listing date is not an effective-from date for its modern ISIN/series: normalized effective fields remain blank.

| Historical name | Supported positive facts | Unresolved treatment |
| --- | --- | --- |
| DHFL | EQ observed2017. [NSE CML48571](https://nsearchives.nseindia.com/content/circulars/CML48571.pdf), dated2021-06-11, suspends EQ effective2021-06-14 and reports the conditional resolution-plan context. [CML49771](https://nsearchives.nseindia.com/content/circulars/CML49771.pdf) confirms EQ withdrawal/delisting under the plan. Debt series still trade at the July2021 pilot. | Debt presence cannot establish equity eligibility. Retrieved delisting PDF lacks a header/date; do not invent its effective date. Complete final shareholder-payoff timing and entitlement chain not proved. |
| LAKSHVILAS | EQ observed2017. [NSE CML46451](https://archives.nseindia.com/content/circulars/CML46451.pdf), dated2020-11-25, suspends EQ effective2020-11-26 following the government notification. | Gazette/amalgamation and final shareholder entitlement evidence needed; suspension alone is not a cash payoff. |
| SINTEX | EQ observed2017; BE observed2021 and in the archived2022 master. An NSE-hosted newspaper includes the issuer's signed2023-02-16 public announcement under the2023-02-10 approved plan. [Saved filing](https://nsearchives.nseindia.com/corporate/OAL_17022023181946_Intimation.pdf). | Plan provides cancellation without payout on implementation/new issuance; exact final implementation/cancellation and full payoff chronology remain unproved. The cover filing belongs to another issuer; evidence is the embedded signed Sintex announcement, not an issuer-name guess from the URL. |

Each raw PDF, extracted text, source URL, hash and actual2026 retrieval receipt is retained. Three documents carry an explicit date; the retrieved DHFL delisting notice does not. `pilot_result_metadata_clarification.json` corrects the early summary's ambiguous `dated_exit_documents:4` label while preserving it. Later notices support retrospective exit facts; they cannot establish what was available at an earlier selection cutoff. Absence on a sampled trading day is never a delisting certificate. No zero fallback, last-price forced liquidation, future survival filter or inferred cash/share conversion is applied. These three examples test coverage holes; they are not a complete exit register or selected strategy constituents.

Existing dated split/identity evidence is bound in `retained_split_identity_facts.csv`: BRITANNIA ex2018-11-29 (2 shares per old), HDFCBANK ex2019-09-19 (2), EICHERMOT ex2020-08-24 (10), TATASTEEL ex2022-07-28 (10), and JSWSTEEL ex2017-01-04 (10). Ex-date unit changes and reported ISIN changes can occur on different days. Preserve both observed identifiers and dated source scope; no ratio is applied and no incompatible price/volume eras are concatenated. Positive split notices do not prove complete dividends/rights/merger/action scope for the historical universe.

The39 bounded tests cover exact frozen dates, canonical d-2 boundaries including specials, checksum-bound archived bytes, rejection of future/unretrieved/mismatched captures, duplicate trading identities, survivor/series errors, retained unit boundaries and missing full-scope denial. They establish the stated checks, not historical scope that has not been recovered.
''')
    report(B/'SOURCE_PROVENANCE_AND_LIMITATIONS.md','''# Source provenance and bounded acquisition

All new successful retrievals occurred on **2026-10-30 UTC**. `retrieved_source_manifest.json` binds36 saved source files to URL, SHA256, byte count and actual retrieval time. The four acquisition-receipt files retain successful and failed attempts, HTTP status and final URLs. New official dated payloads are modern downloads: their filenames, CSV dates, PDF dates, ZIP member times and local mtimes do not prove original publication or correction completeness.

Confirmed free routes are official NSE historical `content/historical/EQUITIES/YYYY/MON/cmDDMONYYYYbhav.csv.zip` and `archives/equities/bhavcopy/pr/PRddmmyy.zip`. All14 dates work on each confirmed route. Fourteen initially guessed PR paths and14 modern master-route probes returned404; these are route failures, not proof that no historical master exists anywhere. Raw PR archives and196 member hashes are retained; extracted PD/BC/announcement/meeting/readme bytes remain source observations.

The bounded [archive index](https://web.archive.org/cdx/search/cdx?url=www.nseindia.com/content/equities/EQUITY_L.csv&output=json&filter=statuscode:200&from=20160101&to=20230703&collapse=timestamp:6&limit=200) returns7 indexed captures under the saved query parameters, not an exhaustive count of all possible holdings. Four distinct captures are nearest prior to the frozen cutoffs. Three replay attempts returned429; no retry or bypass followed. Metadata alone never counts as retrieved historical bytes.

The [2022 replay](https://web.archive.org/web/20220102154932id_/https://www1.nseindia.com/content/equities/EQUITY_L.csv) succeeds. Its SHA256 is `42fa12e6fa8d073a53ceb359d4dccf11e108350ac7cc68a30056542b5c948a01`; its independently indexed payload SHA1 matches. The capture timestamp2022-01-02T15:49:32Z is an availability upper bound for this exact version,11h40m28s before the2022-01-03 cutoff. Original publication time remains unknown. It precedes four pilot dates, with increasing staleness and no complete change bridge. It does not certify current status at any target cutoff or all source revisions.

`special_session_reuse_manifest.json` binds the existing eight official raw archives and the earlier successful refetch receipt; no repeat download occurred. Actual earlier retrievals are recorded as2026-10-30, separate from reuse time. All15,745 rows are exported additively in `special_session_all_series_source_content.csv`. Annual files remain untouched. `annual_source_scope_receipt.json` describes the annual files alone; `special_session_scope_resolution.json` records closure of their missing-session content using these official sources. Historical release evidence remains absent for those versions.

Checkpoint workflow: the14-date specification, all raw bytes and member hashes, failed-route receipts, capture mapping and explicit gap manifests are the bounded cache. `PYTHONPATH=. .venv/bin/python -B research/rama_integrated_readiness/v1/verify_evidence.py` rechecks cached sources,8 reused archives, PR member hashes, accepted candidate identity and prior seals without networking or writing. Missing/changed content fails; no fallback, automatic retry or universe expansion occurs. A new acquisition must use a new additive version, exact predetermined scope and independent evidence gates. A full2010–2023 workflow was not launched because the mandatory feasibility gate failed.

Producer commands were `rank_readiness.py`, `pilot.py`, `supplement.py`, and `special_scope.py` under `research/rama_integrated_readiness/v1/`, with `PYTHONPATH=. .venv/bin/python -B`. They use exclusive output creation and are not rerun into occupied namespaces. `pilot.py` generated the annual-only diagnostic first; its later canonical-window/cache refactor and optional special-content input preserve the definition. `special_scope.py` supplies the final combined content diagnostic. One initial special-scope invocation raised a duplicate keyword error before emitting any files; fixed only in new research code, then completed. No old source value or report was replaced. Final code is sealed alongside outputs; cache verification is the supported read-only reproduction command. Test command and exact XML hashes are in `test_receipt.json`.
''')
    report(B/'SMALLEST_ALTERNATIVE_ROUTE.md','''# Smallest defensible next evidence route

**Stop the full100-name momentum experiment here.** The free route recovers content, but has not demonstrated complete historical membership/version/action/exit delivery. Do not relax the proposed protocol, replace the14 dates, rank present survivors, treat daily trades as a master or fit on content-only counts.

The smallest next checkpoint is **2022-01-03 at09:00 IST**, already one of the frozen dates. Reuse the independently captured1,784-row master at2022-01-02T15:49:32Z. Seek a documented complete instrument/status scope and all applicable admission, series, suspension, identity and listing changes through2022-01-03T03:30:00Z. This11h40m28s bridge is a narrower question than acquiring2010–2023. An assertion that no change occurred, calendar-weekend reasoning, or lack of trades is insufficient. If this first master-scope bridge cannot be established freely, stop this route before further bulk acquisition.

If the bridge passes, qualify only that checkpoint's exact60-session window ending2021-12-30, its252 supported listing sessions and momentum warmup, with historical version bounds tied to exact bytes. The2021-11-04 full official archive is already available and integrated as content: do not buy or redownload it. Complete the relevant action/unit chain and historical non-survivor/terminal entitlement scope, then apply the frozen deterministic liquidity/identity rules. No same-day post-session record may enter the09:00 membership decision. This checkpoint is evidence feasibility, not a substitute experiment or training permission.

Only after a fully qualified checkpoint demonstrates a reproducible complete method should a new bounded plan cover the remaining13 dates and then the full required history. Maintain explicit coverage manifests and stop on unknown scopes; never fill an unknown exit with zero or last price. No messages, purchases or subscriptions were initiated in this mission.

If complete free historical versions remain unavailable, a separately preregistered prospective data-capture dataset is the alternative: capture complete master/bar/action versions before future cutoffs in a separate research archive, record hashes and correction chains, and wait for supported history. It would have a new start date and protocol; it cannot certify past vintages, validate this frozen retrospective design or activate RAMA-Rank. No such collection or protocol is implemented here.
''')
    report(A/'REPRODUCTION_COMMANDS.md','''# Read-only reproduction

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_integrated_readiness/v1/verify_evidence.py
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_integrated_readiness/v1/test_readiness.py --basetemp=/tmp/rama_readiness_review
```

The verifier checks the immutable accepted candidate binding, original registry, OFF controls, raw-source cache and prior seals. Tests invoke the inherited authorization method on uninitialized in-memory objects only; no genuine recorder constructor or write is called. They do not repair or authorize the operational path. Avoid writing a new JUnit receipt into this sealed directory. Registration-review input files and hashes are in `registration_review_inputs.json`. Producer scripts create outputs exclusively and must not be rerun into occupied versions.
''')
    # Last substantive operation is read-only verification of all protected
    # files, prior seals and operational state; subsequent writes are receipts.
    baseline=read(B/'preservation_baseline.json');wrong=[]
    for p,h in baseline['sha256'].items():
        if not (ROOT/p).is_file() or digest(ROOT/p)!=h:wrong.append(p)
    assert not wrong,wrong
    assert read(A/'preservation_baseline.json')['sha256']==baseline['sha256']
    state=module('final_readonly_preservation',ROOT/'research/ax2_official_recovery/integrate.py').preservation()
    assert state['ledger']==baseline['state']['ledger']
    assert state['model_sha256']==baseline['state']['model_sha256']
    final_receipt=dict(recorded_at_utc=now(),protected_files=len(baseline['sha256']),matched=len(baseline['sha256']),mismatches=[],
        baseline_sha256=digest(B/'preservation_baseline.json'),prior_seals=cache['prior_seals'],state=state,
        additive_namespaces=[str(p.relative_to(ROOT)) for p in [A,B,ROOT/'research/rama_integrated_readiness/v1']],
        accepted_code_changed=False,registry_mutations=0,approvals_created=0,genuine_writes=0,
        orders=0,account_mutations=0,model_fits=0,paid_purchases=0,external_messages=0)
    for out in [A,B]:
        save(out/'preservation_receipt.json',final_receipt)
        report(out/'PRESERVATION_RECEIPT.md',f'''# Preservation PASS

All{len(baseline['sha256']):,} protected baseline files match; no mismatches. The inherited5,917-file preservation set and130 runtime files also match. Prior candidate9 acceptance, momentum proposal and exploratory B2/V1 completion seals verify23/23,23/23 and78/78 files respectively.

Genuine ledger remains47 events, head `{state['ledger']['head']}`; zero genuine predictions/outcomes. Candidate controls remain OFF/paused with null approval/start/review references. Revision4 active registry and all operational/account databases are unchanged. Frozen Ridge SHA256 remains `{state['model_sha256']}`. Environment metadata is unchanged; secret contents were neither read nor hashed.

Work is confined to the two new versioned evidence namespaces and their research code. No accepted candidate implementation, prior protocol, original data or historical report changed. No registration, approval, activation, genuine write, fit, order, execution, account mutation, purchase or external message occurred. `preservation_receipt.json` contains checks and exact hashes; `completion_receipt.json` seals the new artifacts and code.
''')
        save(out/'combined_handoff.json',dict(recorded_at_utc=now(),rank='NO_GO_PROSPECTIVE_COLLECTION',
            rank_package_identity='PASS',rank_engineering_acceptance='PASS_RETAINED_SCOPED',
            historical_universe='FAIL_0_OF14',full_expansion='NO_GO',model_fits=0,
            rank_report=str((A/'OPERATOR_READINESS_DECISION.md').relative_to(ROOT)),
            universe_report=str((B/'PILOT_RESULTS.md').relative_to(ROOT)),
            preserved_ledger_head=state['ledger']['head'],recorder='OFF',
            stopping_point='Bounded evidence handoff; no automatic implementation, acceptance, acquisition or training cycle'))
    code=ROOT/'research/rama_integrated_readiness/v1'
    for out in [A,B]:
        files=sorted(p for folder in [out,code] for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json')
        save(out/'completion_receipt.json',dict(sealed_at_utc=now(),scope='Bounded integrated readiness mission',
            sha256={str(p.relative_to(ROOT)):digest(p) for p in files},
            code_and_artifacts_sealed=True,qualified_dates=0,tests_passed=39,recorder='OFF'))
    print(json.dumps(dict(rank='NO_GO',universe='0/14',tests=39,protected_files=len(baseline['sha256']),seals=[verify_seal(p/'completion_receipt.json') for p in [A,B]]),indent=2))


if __name__=='__main__':main()
