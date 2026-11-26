"""Additive engineering evidence. Self-tests never grant independent acceptance."""
import hashlib
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime,timezone
from .binding import OUT,ROOT,read,validate,SCIENCE
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import sha

FINDINGS=[
 ('B492-F01','HIGH','Maturation rejection propagation','adapter.py, evaluation.py','test_F01_'),
 ('B492-F02','HIGH','Scoped historical correction invalidation','semantics.py, adapter.py, evaluation.py','test_F02_'),
 ('B492-F03','HIGH','Complete five-session deadline coverage','calendar.py, adapter.py','test_F03_'),
 ('B492-F04','MEDIUM','Durable abstentions and review trigger','adapter.py, commit.py, lifecycle.py','test_F04_'),
 ('B492-F05','MEDIUM','Independent and inclusive 180-slot accounting','lifecycle.py, adapter.py','test_F05_'),
 ('B492-F06','MEDIUM','Atomic immutable terminal sample and stop','commit.py, lifecycle.py, evaluation.py','test_F06_'),
 ('B492-F07','MEDIUM','Runtime dependency closure','binding.py','test_F07_')]


def compare(files):
    changed=[f for f,h in files.items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
    return dict(total=len(files),matched=len(files)-len(changed),mismatches=changed)


def ledger():
    path=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    for suffix in ['-wal','-shm','-journal']:
        if Path(str(path)+suffix).exists():raise ValueError('ACTIVE_LEDGER_SIDECAR_REQUIRES_QUIESCENT_READ')
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.row_factory=sqlite3.Row;rows=list(c.execute('select * from events order by seq'))
    previous='0'*64;types={}
    for row in rows:
        d=dict(row);body={k:d[k] for k in ['seq','event_key','kind','created_at']}
        body.update(payload=json.loads(d['payload']),previous_hash=previous)
        assert d['previous_hash']==previous and sha(body)==d['record_hash']
        previous=d['record_hash'];types[d['kind']]=types.get(d['kind'],0)+1
    return dict(events=len(rows),head=previous,types=types,chain_valid=True,
        genuine_predictions=sum(n for k,n in types.items() if k in ['PREDICTION','B491_PREDICTION']),
        genuine_outcomes=sum(n for k,n in types.items() if k in ['OUTCOME','B491_OUTCOME']))


def xml_results(name):
    tree=ET.parse(OUT/name);cases=list(tree.iter('testcase'));fail=[];xfail=[];skip=[];passed=[]
    for c in cases:
        ident=c.get('classname')+'::'+c.get('name')
        if c.find('failure') is not None or c.find('error') is not None:fail.append(ident)
        elif c.find('skipped') is not None:
            (xfail if c.find('skipped').get('type')=='pytest.xfail' else skip).append(ident)
        else:passed.append(ident)
    return dict(xml=name,total=len(cases),passed=len(passed),failed=len(fail),expected_legacy_failures=len(xfail),
        ordinary_skips=len(skip),failures=fail,xfail_cases=xfail,skips=skip,passed_cases=passed)


def publish():
    p=read(OUT/'candidate_protocol_revision5.json');validate(p,sha(p));before=read(OUT/'before.json')
    parent=read(ROOT/'outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    configs={name:read(ROOT/name) for name in ['outputs/b4_9_1/v1/recorder_OFF_revision4.json','outputs/b4_9_3/v1/candidate_recorder_OFF.json']}
    for c in configs.values():
        assert c['mode']=='OFF' and c['paused'] and c['first_signal'] is None and c['design_approval'] is c['passive_approval'] is None
    stats=ledger();assert stats['events']==before['ledger']['events'] and stats['head']==before['ledger']['head']
    assert stats['genuine_predictions']==stats['genuine_outcomes']==0
    env=(ROOT/'.env').stat();env_now=dict(mode=env.st_mode,size=env.st_size,mtime_ns=str(env.st_mtime_ns),inode=env.st_ino)
    preservation=dict(schema_version='B493_PRESERVATION_V1',pre_existing_files=compare(before['files']),
        user_runtime=compare(before['runtime']),runtime_file_set_unchanged=set(before['runtime'])=={str(f.relative_to(ROOT)) for f in (ROOT/'paper_trading/runtime').rglob('*') if f.is_file()},
        env_metadata_unchanged=env_now==before['env_metadata'],env_contents_not_read_or_hashed=True,
        genuine_ledger=stats,ledger_before=before['ledger'],old_registration_and_OFF_files_unchanged=True,
        model_file_sha256=digest(p['model']['file']),model_artifact_hash=p['model']['artifact_hash'],
        seals={name:compare(read(ROOT/f)['sha256']) for name,f in [('B49','outputs/b4_9/v1/completion_receipt.json'),('B491','outputs/b4_9_1/v1/completion_receipt.json'),('B492','outputs/b4_9_2/v1/completion_receipt.json')]})
    assert not preservation['pre_existing_files']['mismatches'] and not preservation['user_runtime']['mismatches']
    assert preservation['runtime_file_set_unchanged'] and preservation['env_metadata_unchanged']
    assert all(not v['mismatches'] for v in preservation['seals'].values())
    json_new(OUT/'preservation_receipt.json',preservation)
    focused=xml_results('targeted_final.xml');full=xml_results('python_full.xml')
    cpp=(OUT/'cpp_release.log').read_text();assert '100% tests passed' in cpp and 'out of 5' in cpp
    known=['test_every_pre_b0_file_preserved','test_real_intake_no_silent_inference_or_protected_rewrite',
        'test_real_source_dry_run_and_global_preservation','test_preservation_and_genuine_recorder_off',
        'test_no_source_review_or_preview_mutated_prior_seals_or_accounts']
    functional=[f for f in full['failures'] if not any(k in f for k in known)]
    regression=dict(schema_version='B493_REGRESSION_V1',focused=focused,full_python=full,
        cpp=dict(passed=5,failed=0,log='cpp_release.log'),frontend='NOT_RERUN_NO_UI_OR_API_CHANGES',
        browser='NOT_RUN_NO_UI_CHANGE',new_functional_failures=functional,
        before_repair=dict(log='legacy_assertion_failures.log',failed=7,expected=True),
        initial_attempt=dict(log='targeted_attempt1.log',passed=47,failed=8,
            explanations=['Seven failures in new fixture helper: receipt reference dict passed instead of its file path',
                'One genuine slot-count defect for valid pre-open attempts before the civil month; repaired without changing180cap']),
        diagnostic_attempt=dict(log='f02_diagnostic.log',failed=1,cause='Same fixture helper path error'),
        intermediate_attempts=[dict(log='targeted_attempt2.log',passed=55,failed=0),dict(log='targeted_attempt3.log',passed=59,failed=0)],
        skips_explained='Seven strict expected failures execute vulnerable sealed legacy code;not skipped repair tests;ordinary skips separately counted',
        full_suite_all_green=not full['failed'],independent_safety_acceptance='PENDING_RE_AUDIT')
    json_new(OUT/'regression_receipt.json',regression)
    matrix=[]
    for ident,severity,title,code,prefix in FINDINGS:
        tests=[t for t in focused['passed_cases'] if prefix in t]
        failed=[t for t in focused['failures'] if prefix in t]
        matrix.append(dict(id=ident,severity=severity,title=title,status='FIXED' if tests and not failed else 'PARTIALLY_FIXED',
            changed_code=['research/safety_b493/'+n.strip() for n in code.split(',')],
            repaired_cases=tests,failed_cases=failed,legacy_reproduction=next(t for t in focused['xfail_cases'] if 'test_'+ident[-3:]+'_legacy' in t),
            before='Reproduced actual failing assertion on sealed code,isolated fixtures',after='Isolated synthetic QA;not real forward observations',
            independent_acceptance='PENDING_RE_AUDIT'))
    json_new(OUT/'finding_to_fix_matrix.json',matrix)
    assert not focused['failed'] and not functional and all(r['status']=='FIXED' for r in matrix)
    binding_assessment=dict(schema_version='B493_BINDING_ASSESSMENT_V1',candidate_revision=5,candidate_protocol_hash=sha(p),
        processing_hash=sha(p['processing']),parent_revision4_hash=sha(parent),
        scientific_sections_unchanged={k:p[k]==parent[k] for k in SCIENCE},
        runtime_code_count=len(p['processing']['code_hashes']),immutable_data_count=len(p['processing']['data_hashes']),
        library_versions=p['processing']['library_versions'],new_registration='REQUIRED',candidate_registered=False,
        active_revision4_not_replaced=True,protocol_approval='NOT_GRANTED',recorder='OFF',paused=True,
        approval_references=None,first_signal=None,real_candidate_writes='UNCONDITIONALLY_REFUSED_UNTIL_A_SEPARATELY_REVIEWED_REGISTERED_RELEASE')
    assert all(binding_assessment['scientific_sections_unchanged'].values());json_new(OUT/'binding_assessment.json',binding_assessment)
    from .calendar import window
    cal=read(ROOT/'outputs/b4_9_1/v1/exchange_calendar_revision4.json')
    cut,decision,horizon,deadline=window(cal,'2026-11-02',now=datetime.now(timezone.utc))
    try:window(cal,'2026-12-01',now=datetime.now(timezone.utc));raise AssertionError('December deadline unexpectedly accepted')
    except ValueError as e:december=str(e)
    json_new(OUT/'calendar_and_dependency_edges.json',dict(method='Calendar-only function checks plus executed synthetic pytest cases;no actual forecast',
        November=dict(anchor=cut['date'],decision=decision['date'],endpoint=horizon[-1]['date'],deadline=deadline['date'],special_session_counted='2026-11-08' in [r['date'] for r in horizon]),
        December=dict(decision='2026-12-01',planned_endpoint='2026-12-29',result=december,unknown2027sessions_not_invented=True),
        semantic_cases=[t for t in focused['passed_cases'] if 'F02' in t],hash_cases=[t for t in focused['passed_cases'] if 'F07' in t]))
    readiness=dict(engineering='COMPLETE',findings={r['id']:r['status'] for r in matrix},
        independent_safety_acceptance='PENDING_RE_AUDIT',protocol_approval='NOT_GRANTED',revision4='UNAPPROVED_PRESERVED',
        candidate_revision5='UNREGISTERED_UNAPPROVED_INACTIVE',new_registration='REQUIRED',recorder='OFF',paused=True,
        genuine_predictions=0,genuine_outcomes=0,November2_operation='BLOCKED',full_regression_all_green=False,
        preserved_pre_existing_files=preservation['pre_existing_files']['matched'],runtime_files=preservation['user_runtime']['matched'])
    json_new(OUT/'engineering_verdict.json',readiness)
    def report(name,title,body):
        # Readable prose without changing code blocks, file paths or hashes.
        parts=re.split(r'(```[\s\S]*?```|`[^`]*`)',body)
        for i in range(0,len(parts),2):
            v=re.sub(r'(?<=[a-z])(?=\d)',' ',parts[i])
            v=re.sub(r'(?<=\d)(?=[A-Za-z])(?!st\b|nd\b|rd\b|th\b)',' ',v)
            parts[i]=re.sub(r'([,;])(?=\S)',r'\1 ',v).replace('C++5','C++ 5')
        write_new(OUT/name,('# '+title+'\n\n'+''.join(parts).strip()+'\n').encode())
    table='\n'.join('| '+r['id']+' | '+r['severity']+' | '+r['status']+' | '+r['title']+' |' for r in matrix)
    report('B4_9_3_REMEDIATION_PLAN.md','B4.9.3 — Executed remediation plan and finding matrix',f'''
This is an authorized engineering repair, not independent safety acceptance. The finding register was checked against actual sealed code and frozen definitions. No Git cleanliness is claimed: this directory is not a usable Git repository.

| Finding | Severity | Engineering result | Repair |
| --- | --- | --- | --- |
{table}

Sequence executed: read B49/B491/B492 protocols and audits; capture5355existing hashes/130runtime hashes and genuine state; reproduce all7legacy failures; implement additive safety layer; run focused adversaries; inspect safety boundaries; bind inactive candidate; run focused/full regression and C++ preservation; publish new evidence. The machine matrix binds exact changed files and executed case IDs. Prior audits and the rejected revision4implementation are not rewritten to appear repaired.

All model mathematics, identities, universe, feature definitions, benchmarks, matched IC,126/180thresholds,20+5session rules and9%each+10%cash convention remain identical. Changes affect enforcement, lineage and lifecycle only. The additional consumed-scope representation and operational receipt schemas require new reviewed processing registration.
''')
    report('B4_9_3_IMPLEMENTATION_CHANGELOG.md','B4.9.3 — Precise additive implementation changes','''
Only `research/safety_b493/`, two new regression-test files, and `outputs/b4_9_3/v1/` were added. No existing implementation, test, registration, evidence file, account or source archive was patched.

- `adapter.py`: subclasses sealed B491 to reuse frozen candidate arithmetic and existing approvals; overrides settings for candidate pins, outcome admission, dependency assessment, receipt persistence and terminal-aware collection. Genuine candidate writes are explicitly forbidden, even with fabricated local approvals. Default configs stay OFF/paused/null references.
- `semantics.py`: binds the original190close scope, normalized bar hashes, action masks, effective events, identity/basis/action coverage and material unit/revision fields. Later interval extensions or unrelated effective dates/securities do not substitute for a relevant correction. A shared-basket correction invalidates the prediction and downstream evaluation without rescoring it.
- `calendar.py`: requires all five reviewed sessions after the20th endpoint before admission AND maturity. Changed horizon/deadline rejects. No invented2027sessions.
- `lifecycle.py`: start independent of prediction success, separate slot counters, inclusive180th opportunity, three-abstention review condition, immutable first stopping-prefix membership/statistics.
- `commit.py`: one BEGIN IMMEDIATE transaction for START, operational/accepted event and terminal latch. Under-lock guard rechecks current code, config, approvals, source bytes and deadline. Crash rolls back all inserts; unique identities support retries/restarts.
- `evaluation.py`: consumes persisted rejections/invalidations, suppresses invalid current metrics, retains a frozen primary snapshot separately from revision diagnostics, and refuses formal primary inference until the terminal marker is durable. Corrections never reopen collection.
- `binding.py`: new candidate, complete75file local import graph,9immutable source products and numerical-library versions; every operation rehashes pins. The graph structure is cached, not its byte checks. Adding imports changes a pinned file and rejects. Dynamic source snapshots remain separately versioned, not code pins.
- `report.py`: exclusive engineering receipts/reports and closed-file seal. It is not a runtime processing dependency or an independent auditor.

No FastAPI/React/C++ redesign, new network collector, live schedule, source download, Ridge fit, HMM/MVO work, strategy simulation, account trade or P&L was performed. Synthetic future dates and long-horizon event structures are test fixtures only.
''')
    report('B4_9_3_REPRODUCTION_AND_REGRESSION.md','B4.9.3 — Before/after evidence',f'''
`legacy_assertion_failures.log` contains **7actual failures** with expected-failure handling disabled. They demonstrate F01unverified outcome provenance still scoring; F02raw-identical historical action correction not invalidating; F03December1missing deadline; F04no durable abstention; F05no empty-experiment cap field; F06terminal sample shrinking after source loss; F07omitted normalizer pin. These were isolated SYNTHETIC_QA or pure calendar/hash checks, not real predictions.

The companion strict-xfail module preserves these executable witnesses against untouched legacy code. The final focused suite has **{focused['passed']}passed,{focused['failed']}failed,{focused['expected_legacy_failures']}expected legacy failures,{focused['ordinary_skips']}ordinary skips**. Exact case names, changed-file links and statuses are in `finding_to_fix_matrix.json`, `targeted_final.xml` and `regression_receipt.json`. A strict unexpected legacy pass would fail, not be counted as successful reproduction.

Repair cases cover every independently rejected provenance/cutoff/key/attribution/support condition and combinations; raw-identical action/unit/identity/basis corrections; unrelated-scope controls; year-end deadline loss; operational receipt retry/restart/crash and review timing; empty/cap boundaries; terminal marker rollback, historical-stop recovery, post-freeze corrections and source loss; omitted-helper/immutable-calendar tamper. General positive matching and exact Top10 convention remain tested.

Initial run:47passed/8failed. Seven were a new fixture helper passing a reference dictionary instead of its file path; one was a real pre-civil-month attempted-slot accounting edge, fixed without changing the180limit. A diagnostic run repeated the fixture error once. Both logs are retained. Subsequent runs55/55and59/59passed. No prior tests or assertions were weakened to make a suite green.
''')
    report('B4_9_3_CALENDAR_AND_DEPENDENCIES.md','B4.9.3 — Calendar and source-dependency edge cases',f'''
November2 remains a planned first-session decision, with October30anchor, November30endpoint and December7deadline. November8special session counts; November10holiday does not. Completion still requires the separate closing mechanisms, post-mechanism floor, stable source pair and substantive finality review. No final candle is inferred from15:30or from the calendar clock alone.

The actual December1example still has planned endpointDecember29 but is now rejected with **{december}**. The saved calendar endsDecember31 and cannot identify the fifth later exchange session. This repair blocks unsupported December operation; it does NOT manufacture a2027calendar or claim the missing coverage was acquired. Any new authorized calendar/processing version needs separate registration/review. Truncated, missing-month, removed-special and inserted-holiday cases reject; interrupted data remains pending/rejected rather than disabling a deadline.

Consumed-input dependencies retain the original full window and basket. A corrected in-window Dividend/BuyBack mask, identity interval, basis/unit assertion or scoped revision invalidates the shared prediction even if every raw payload hash is unchanged. Old prediction/outcome records remain untouched; B493_INVALIDATION adds the affected symbols, changed semantic components, old/new fingerprints, effective review and source lineage. Missing input bytes are an incomplete assessment, not a fabricated correction. They produce durable rejected-assessment receipts and no accepted label.

Corrections must be presented explicitly via a new reviewed snapshot to `review_inputs` or `outcome`; the adapter does not discover arbitrary files or authenticate source claims automatically. Aggregate source URLs or `supported` flags are not independent proof. Scoped row assertions and actual acquisition evidence still require substantive operator review. New files with unchanged relevant semantics are allowed; unsupported references and unexpected old-file mutations fail closed. Re-audit should challenge source-scoping and coverage assumptions independently.

Immutable pins include normalization, registry/control helpers, package initialization, original scoring/screening/ledger code, and consumed calendar/freeze/model products. Mutable provider receipts and scoped reviews are hash-bound per observation, not included in a circular changing-code manifest. No secret contents, filesystem mtimes, caches, logs or output seals are used as runtime processing identity. Version checks are not binary attestation of numerical libraries or protection against a privileged administrator.
''')
    report('B4_9_3_TEST_REPORT.md','B4.9.3 — Executed validation',f'''
- Final focused: **{focused['passed']}passed,{focused['failed']}failed,{focused['expected_legacy_failures']}expected legacy failures,{focused['ordinary_skips']}ordinary skips**.
- Complete Python: **{full['passed']}passed,{full['failed']}failed,{full['expected_legacy_failures']}expected legacy failures,{full['ordinary_skips']}ordinary skips**. This suite is **not all green**.
- C++Release: **5/5passed**. Existing binaries/targets; no C++changes.
- Frontend production build/tests and Firefox application acceptance were not rerun: no UI/API contract changed. Prior87frontend passes are historical evidence, not new validation.
- New functional failures in the final suite: **{len(functional)}**. Initial and diagnostic failures are preserved and explained, not erased.

The five archived exceptions remain separate: one pre-B0`.gitignore`hash mismatch and four old runtime-account baseline assertions on`b0.sqlite3`. The prior user acknowledgment and B492independent hash attribution remain untouched. Current B493before/after account hashes match; no restore, ignore-rule relaxation, old-baseline rebase or test weakening was used. Exact final failure IDs are in `regression_receipt.json` and raw XML/logs.

All mutable tests use pytest temporary files/DRY_RUN ledgers, with namespaceSYNTHETIC_QA and explicit fake-approval labels. No user account DB or genuine research ledger was used as test storage. A real-mode OFF guard was checked without entering a writer; no live recorder/maturation or real score generation was executed. Existing broad-suite numerical fits are old isolated test fixtures, not new research fitting/backtests. Local engineering self-tests do not constitute independent safety acceptance.

Reproduce in the existing virtual environment:

```sh
.venv/bin/python -m pytest -q tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py  # deliberately fails7legacy cases
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
```

Do not rerun one-shot binding/report publishers over this output version. No activation command is provided.
''')
    report('B4_9_3_PRESERVATION.md','B4.9.3 — Preservation and genuine-ledger integrity',f'''
Pre-existing checkpoint: **{preservation['pre_existing_files']['matched']}/{preservation['pre_existing_files']['total']}files unchanged**. Mutable user runtime: **{preservation['user_runtime']['matched']}/{preservation['user_runtime']['total']}files unchanged**, with the file set unchanged. These are current-phase before/after results, not a rewrite of the old B491125/126comparison.

The genuine ledger was opened read-only/immutable for independent canonical chain checks: **{stats['events']}events**, unchanged head`{stats['head']}`, zero genuine predictions/outcomes, no new event types. No schema initialization, cleanup, reset, truncation or account restore was performed. Model file SHA`{preservation['model_file_sha256']}`and artifact`{preservation['model_artifact_hash']}`remain unchanged. Revision4registration/configuration and all sealed source files match.

B49seal66/66, B491seal1496/1496 and B492seal11/11match; their protected nested evidence is covered by the full checkpoint. `.env`metadata remains unchanged; contents were not inspected or hashed by this work. Existing secret-protective ignore rules remain. Git status is unavailable; no invented clean-tree/diff claim. Existing user services were not stopped or manipulated.

`before.json` and `preservation_receipt.json` retain exact hashes, event counts/types and scope. Final completion seal covers only closed new artifacts, code and tests and excludes itself/open stdout. This is local tamper evidence, not external timestamp certification, source authentication or independent safety approval.
''')
    report('B4_9_3_PROCESSING_BINDING.md','B4.9.3 — Processing binding assessment',f'''
**REQUIRES NEW REVISION / SEPARATE APPROVAL.** Revision4protocol hash`{sha(parent)}`and processing hash`{sha(parent['processing'])}`are unchanged. Its registration, OFF config, pointer, old source implementation and prior audit remain immutable. The repaired source is additive, not covertly substituted under revision4.

Proposed inactive candidate revision5: protocol hash`{sha(p)}`; processing hash`{sha(p['processing'])}`. It is NOT registered or approved. All ten scientific sections compare equal to revision4, including complete outcome/analysis definitions. No model, feature, universe, comparator, Top10, hypothesis or numerical inference parameter changed.

New candidate enforcement binds75local import-graph files and9immutable source products plus Python/SQLite/NumPy/pandas/SciPy versions. File-byte hashes and canonical protocol hashes remain distinct. Pinned code validates on each admission/write/evaluation; mutable source receipts remain per-event inputs. Terminal metadata and consumed-scope schema are new processing definitions that must be reviewed; they do not retroactively reinterpret old records.

Candidate and original configs are OFF/paused, both approval references and first_signal null. The new class additionally refuses all REAL_OBSERVATIONwrites while it is unregistered, even if someone fabricated local approval files. Tests use separate fake SYNTHETIC_QAapprovals only. No active pointer, genuine protocol record, approval receipt or operational start was written.

Operational clarifications requiring review: attempts can occur in the prior month’s completed-close window; slot180is inclusive but181never admitted; at the cap collection stops while existing permitted labels resolve; terminal inference is frozen transactionally at the first historical qualifying stop, with post-freeze corrections separately invalidating current validity but never reopening collection. Three consecutive monthly abstentions require a later hash-scoped no-retuning operational review, not a new fit.

The old audit's non-overlap-sensitivity selection ambiguity and interpretation of the generic formal-inference label remain questions for independent design review. This repair does not choose a new outcome-dependent convention or claim the positive-mean/CI/p-value scientific condition passed. No genuine sample exists.
''')
    report('B4_9_3_FINAL_ENGINEERING_VERDICT.md','B4.9.3 — Final engineering verdict',f'''
**Engineering remediation: COMPLETE for the inactive candidate. Independent safety acceptance: PENDING RE-AUDIT.**

| Finding | Severity | Engineering result | Subject |
| --- | --- | --- | --- |
{table}

Executed validation: focused{focused['passed']}passed/{focused['failed']}failed/{focused['expected_legacy_failures']}expected legacy failures; complete Python{full['passed']}passed/{full['failed']}failed/{full['expected_legacy_failures']}expected legacy failures; ordinary skips{full['ordinary_skips']}; C++5/5passed. Full Python is not all green: the five previously explained preservation exceptions remain. New functional failures:0. Actual seven-case pre-repair assertion failures and all intermediate logs are retained.

Preservation: **5355/5355pre-existing files and130/130runtime files unchanged**; genuine ledger47events/head`{stats['head']}`unchanged; genuine predictions/outcomes0/0. Frozen Ridge, all prior research, revision4registration and its OFF config remain untouched. The existing account was neither changed nor restored.

**Protocol approval: NOT GRANTED. Revision4: UNAPPROVED. Candidate5: UNREGISTERED/UNAPPROVED/INACTIVE. Recorder: OFF and paused. November2operation: BLOCKED.** No approval references or first permitted dates were populated in real configs. No genuine record, model refit, trade, historical backtest or new profitability result was produced.

Remaining blockers: independent re-audit; new immutable registration/release binding and separate approvals; genuine October30cutoff/provider/identity/action/basis/calendar evidence at the actual authorized decision window; complete authorized calendars for every future horizon/deadline. No unsupported2027date was inferred. Future evidence is not acquired by a passing synthetic test. Scope and source authenticity still require substantive independent review.

Recommended **B4.9.4**: independently challenge every F01–F07case against this exact candidate hash; inspect original-window source/semantic correction scoping; full20+5calendar boundaries; slot180admission and no-success lifetime; receipt crash/idempotency/review acknowledgment; actual terminal SQLitetransaction rollback and post-freeze invalidation without reopening; complete imported dependency and immutable-source pin coverage; OFF/default/real-write refusal and unchanged account/ledger hashes. Reconcile the five old failures separately. Review the previously noted non-overlap and formal-label ambiguities before design approval. A re-audit must not activate recording or reuse synthetic fixtures as prospective evidence.

Stop after B4.9.3. No request for design approval or passive activation is made by this engineering verdict.
''')
    print('Published eight additive B493reports; seven findings engineering FIXED; independent acceptance PENDING RE-AUDIT; recorder OFF')


def seal():
    b=read(OUT/'before.json');assert not compare(b['files'])['mismatches'] and not compare(b['runtime'])['mismatches']
    p=read(OUT/'candidate_protocol_revision5.json');validate(p,sha(p));s=ledger()
    assert s['head']==b['ledger']['head'] and s['events']==b['ledger']['events']
    paths=[f for f in OUT.rglob('*') if f.is_file() and f.name!='completion_receipt.json']
    paths+=list(Path(__file__).parent.glob('*.py'))+[ROOT/'tests/test_safety_b493.py',ROOT/'tests/test_safety_b493_legacy.py']
    json_new(OUT/'completion_receipt.json',dict(schema_version='B493_COMPLETION_V1',recorded_at=datetime.now(timezone.utc).isoformat(),
        engineering_verdict=read(OUT/'engineering_verdict.json'),protocol_hash=sha(p),processing_hash=sha(p['processing']),
        genuine_ledger=s,sha256={str(f.relative_to(ROOT)):digest(f) for f in sorted(set(paths))},
        independent_acceptance='PENDING_RE_AUDIT',protocol_approval='NOT_GRANTED',recorder='OFF',self_hash_excluded=True,
        no_genuine_writes=True,no_trading=True,no_research_fit_or_backtest=True))
    print('Closed-file seal published; old evidence and real runtime unchanged')


if __name__=='__main__':
    import sys
    seal() if sys.argv[1:]==['seal'] else publish()
