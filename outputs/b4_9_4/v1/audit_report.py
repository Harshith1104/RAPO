"""B494 independent stdlib preservation/binding checks and additive reports.

Does not import an implementation report generator, mutate a protocol, or open
any existing SQLite file writable. Audit acceptance is not experiment approval.
"""
import ast
import hashlib
import importlib.util
import json
import sqlite3
import sys
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent


def read(f):return json.loads(Path(f).read_text())
def file_hash(f):
    value=hashlib.sha256()
    with Path(f).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):value.update(chunk)
    return value.hexdigest()
def canonical_hash(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def new_json(name,data):
    with (OUT/name).open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def compare(files):
    missing=[p for p,h in files.items() if not (ROOT/p).is_file() or file_hash(ROOT/p)!=h]
    return dict(total=len(files),matched=len(files)-len(missing),mismatches=missing)


def results(name):
    tree=ET.parse(OUT/name);counts=dict(passed=0,failed=0,expected_failures=0,ordinary_skips=0);cases=[]
    for c in tree.iter('testcase'):
        fail=c.find('failure');error=c.find('error');skip=c.find('skipped')
        state='failed' if fail is not None or error is not None else 'expected_failures' if skip is not None and skip.get('type')=='pytest.xfail' else 'ordinary_skips' if skip is not None else 'passed'
        counts[state]+=1
        props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        cases.append(dict(id=c.get('classname')+'::'+c.get('name'),status=state,
            witness=json.loads(props['audit_witness']) if 'audit_witness' in props else None,
            failure_message=fail.get('message') if fail is not None else error.get('message') if error is not None else None))
    return dict(xml=name,counts=counts,cases=cases)


def genuine_state():
    f=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    if any(Path(str(f)+s).exists() for s in ['-wal','-shm','-journal']):raise RuntimeError('Ledger sidecar; require quiescent read')
    with sqlite3.connect(f.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.execute('PRAGMA query_only=ON');c.row_factory=sqlite3.Row;rows=list(c.execute('SELECT * FROM events ORDER BY seq'))
    head='0'*64;last=None;types={};modes=[]
    for row in rows:
        d=dict(row);data=json.loads(d['payload']);body={k:d[k] for k in ['seq','event_key','kind','created_at']}
        body.update(payload=data,previous_hash=head)
        assert d['previous_hash']==head and canonical_hash(body)==d['record_hash']
        stamp=datetime.fromisoformat(d['created_at']);assert last is None or stamp>=last
        head=d['record_hash'];last=stamp;types[d['kind']]=types.get(d['kind'],0)+1
        if d['kind']=='MODE':modes.append(data)
    return dict(count=len(rows),head=head,types=types,chain_valid=True,latest_mode=modes[-1],
        genuine_prediction_events=sum(n for k,n in types.items() if k in ['PREDICTION','B491_PREDICTION','SCORE']),
        genuine_outcome_events=sum(n for k,n in types.items() if k in ['OUTCOME','B491_OUTCOME']))


def independent_import_graph():
    # No hardcoded namespace allowlist: resolve ANY local module reachable
    # from the real runtime roots, with Python's package-before-file priority.
    todo=['research.safety_b493.'+m for m in ['binding','adapter','calendar','semantics','lifecycle','evaluation','commit']]
    seen=set();files=set()
    while todo:
        name=todo.pop()
        if name in seen:continue
        seen.add(name);base=ROOT.joinpath(*name.split('.'))
        f=base/'__init__.py' if (base/'__init__.py').is_file() else base.with_suffix('.py')
        if not f.is_file():continue
        files.add(str(f.relative_to(ROOT)));package=name if f.name=='__init__.py' else name.rsplit('.',1)[0]
        for i in range(1,len(name.split('.'))):todo.append('.'.join(name.split('.')[:i]))
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node,ast.Import):todo.extend(x.name for x in node.names)
            elif isinstance(node,ast.ImportFrom):
                full=importlib.util.resolve_name('.'*node.level+(node.module or ''),package) if node.level else node.module
                if full:todo.extend([full]+[full+'.'+x.name for x in node.names if x.name!='*'])
    return files


def publish():
    b=read(OUT/'audit_before.json');p4=read(ROOT/'outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    p5=read(ROOT/'outputs/b4_9_3/v1/candidate_protocol_revision5.json')
    receipt=read(ROOT/'outputs/b4_9_3/v1/candidate_binding_receipt.json')
    configs={name:read(ROOT/name) for name in ['outputs/b4_9_1/v1/recorder_OFF_revision4.json','outputs/b4_9_3/v1/candidate_recorder_OFF.json']}
    for c in configs.values():
        assert c['mode']=='OFF' and c['paused'] and c['first_signal'] is None and c['design_approval'] is c['passive_approval'] is None
        assert file_hash(c['protocol_file'])==c['protocol_sha256'] and canonical_hash(read(c['protocol_file']))==c['protocol_hash']
    assert receipt['registered'] is False and receipt['approval']=='NOT_GRANTED'
    assert canonical_hash(p5)==receipt['protocol_hash'] and canonical_hash(p5['processing'])==receipt['processing_hash']
    science={k:p4[k]==p5[k] for k in ['question','population','robustness_cohort','model','eligibility','schedule','outcome','ranking','analysis','top10']};assert all(science.values())
    graph=independent_import_graph();pins=set(p5['processing']['code_hashes'])
    binding=dict(revision4_protocol_hash=canonical_hash(p4),revision4_processing_hash=canonical_hash(p4['processing']),
        revision5_protocol_hash=canonical_hash(p5),revision5_processing_hash=canonical_hash(p5['processing']),
        candidate_file_sha256=file_hash(ROOT/'outputs/b4_9_3/v1/candidate_protocol_revision5.json'),
        scientific_sections= science,code_pins=compare(p5['processing']['code_hashes']),data_pins=compare(p5['processing']['data_hashes']),
        independently_derived_import_graph=sorted(graph),missing_pins=sorted(graph-pins),extra_pins=sorted(pins-graph),
        registered=False,approved=False,real_configs=configs,
        registration_required='A separately reviewed immutable registration of corrected processing and its exact code/data/version hashes;not performed',
        approvals_required=['Independent safety re-acceptance after fixes','Separate research-design approval','Later explicit passive-only activation approval'])
    assert not binding['missing_pins'] and not binding['code_pins']['mismatches'] and not binding['data_pins']['mismatches']
    new_json('protocol_and_binding_review.json',binding)
    archived=[]
    for path in ['outputs/b4_8/manual_intake_v2/before.json','outputs/b4_8/provenance_closure_v3/before.json','outputs/b4_9/v1/before.json','outputs/b4_9_1/v1/before.json']:
        before=read(ROOT/path);archived.append(dict(baseline=path,research=compare(before['files']),runtime=compare(before['runtime'])))
    pre=read(ROOT/'outputs/b0/v1/protected_before.json');pre_check=compare(pre['files'])
    assert pre_check['mismatches']==['.gitignore']
    assert all(a['runtime']['mismatches']==['paper_trading/runtime/b0.sqlite3'] and not a['research']['mismatches'] for a in archived)
    attribution=read(ROOT/'outputs/b4_9_1/v1/concurrent_operator_activity.json')
    new_json('archived_failure_reconciliation.json',dict(method='Independent standard-library SHA checks,not a fresh full-suite run',
        pre_B0=pre_check,pre_B0_expected_gitignore=pre['files']['.gitignore'],current_gitignore=file_hash(ROOT/'.gitignore'),
        four_runtime_assertions=archived,user_confirmation=attribution['user_confirmation'],
        current_account_hash=file_hash(ROOT/'paper_trading/runtime/b0.sqlite3'),
        acknowledged_account_hash=attribution['observed_sha256'],restored_or_baselines_rebased=False))
    suites={key:results(f) for key,f in [('independent','adversarial.xml'),('repeat','counterexample_repeat.xml'),('author','author_regression.xml'),('legacy_markers_disabled','legacy_unmarked.xml')]}
    assert suites['independent']['counts']==dict(passed=22,failed=5,expected_failures=0,ordinary_skips=0)
    assert suites['repeat']['counts']['failed']==5 and suites['legacy_markers_disabled']['counts']['failed']==7
    assert suites['author']['counts']==dict(passed=59,failed=0,expected_failures=7,ordinary_skips=0)
    new_json('regression_receipt.json',dict(suites=suites,new_failures_are_unmarked=True,implementation_fixes_performed=False,
        prior_full_suite='Historical only:1070passed/5failed/7xfail;not rerun by B494',
        fresh_full_python_frontend_cpp_browser='NOT_RUN_NO_IMPLEMENTATION_UI_API_CHANGE;bounded safe audit suites only'))
    residuals=[
        dict(id='B494-N01',severity='HIGH',finding='F01',title='Stale finality/action-scope review accepted for a later endpoint',
            tests=['test_F01_final_source_review_cannot_predate_the_source_session'],
            source=['research/monthly_b491/ingress.py:65','research/safety_b493/adapter.py:161','research/protocol_b49/core.py:198'],
            witness='Review timestampOctober28supports November30final daily closes/actions;assessment MATURED,n40',
            required_action='Separate static identity/basis assertions from session finality and complete action-scope review;bind their availability to relevant actual source receipts and completed session'),
        dict(id='B494-N02',severity='HIGH',finding='F02',title='Incomplete dependency suppresses a simultaneously known correction',
            tests=['test_F02_known_correction_cannot_be_suppressed_by_missing_dependency'],
            source=['research/safety_b493/adapter.py:129','research/safety_b493/evaluation.py:14'],
            witness='changed=true,incomplete=true,no durable invalidation,previous matched_months1 and IC retained;raw archives byte-identical',
            required_action='Distinguish unknown components from established scoped corrections;durably invalidate known affected conclusions without requiring every other source to be available'),
        dict(id='B494-N03',severity='MEDIUM',finding='F04',title='Append-time safety rejection loses authorized attempt/abstention history',
            tests=['test_F04_source_rejection_just_before_commit_must_leave_durable_reason'],
            source=['research/safety_b493/adapter.py:55','research/safety_b493/adapter.py:128'],
            witness='SOURCE_CHANGED_BEFORE_APPEND raised;no prediction,START,abstention or durable attempt',
            required_action='Provide an authorized durable operational intent/result path for precommit/under-lock rejections;never fabricate a prediction or bypass OFF on logging failures'),
        dict(id='B494-N04',severity='MEDIUM',finding='F06',title='Invalidated/no-outcome prediction prevents terminal latch at cap',
            tests=['test_F06_cap_must_freeze_an_invalidated_prediction_without_an_outcome'],
            source=['research/safety_b493/lifecycle.py:64','research/safety_b493/adapter.py:168'],
            witness='START,PREDICTION,INVALIDATION,CHECKPOINT;180cap_closed=true;frozen_primary=null',
            required_action='Treat a definitive input invalidation as a terminally resolved exclusion under explicit reviewed rules;freeze membership/exclusions at the cap without requiring invented accepted outcomes')]
    new_json('residual_findings.json',residuals)
    verdicts=[('F01','PARTIALLY CLOSED','Original rejection flags propagate;stale source/finality review remains admissible','B494-N01'),
        ('F02','OPEN','Known corrections are lost when any consumed dependency is missing','B494-N02'),
        ('F03','CLOSED','Reviewed20+5coverage enforced;December1/December29case rejects;2027not invented',None),
        ('F04','PARTIALLY CLOSED','Ordinary receipts/recovery work;append-time rejection leaves no durable history','B494-N03'),
        ('F05','CLOSED','Independent start/counters and inclusive180boundary supported in bounded tests',None),
        ('F06','PARTIALLY CLOSED','Ordinary freeze/stop works;invalidated-unmatured case prevents cap latch','B494-N04'),
        ('F07','CLOSED','Independent75file graph and9data pins match;actual copied-helper changes reject',None)]
    matrix=[]
    for finding,status,reason,residual in verdicts:
        matrix.append(dict(id='B492-'+finding,verdict=status,reason=reason,residual=residual,
            independent_cases=[c for c in suites['independent']['cases'] if 'test_'+finding+'_' in c['id']],
            scope='Bounded candidate/source-graph and isolated synthetic paths;not live operational certification'))
    new_json('seven_finding_closure_matrix.json',matrix)
    state=genuine_state();assert state['count']==b['ledger']['count'] and state['head']==b['ledger']['head']
    assert state['genuine_prediction_events']==state['genuine_outcome_events']==0 and state['latest_mode']['mode']=='OFF'
    env=(ROOT/'.env').stat();env_now=dict(mode=env.st_mode,size=env.st_size,mtime_ns=str(env.st_mtime_ns),inode=env.st_ino)
    preservation=dict(existing=compare(b['files']),runtime=compare(b['runtime']),
        runtime_file_set_unchanged=set(b['runtime'])=={str(f.relative_to(ROOT)) for f in (ROOT/'paper_trading/runtime').rglob('*') if f.is_file()},
        env_metadata_unchanged=env_now==b['env_metadata'],env_contents_not_read_or_hashed=True,genuine_ledger=state,
        prior_seals={v:compare(read(ROOT/f)['sha256']) for v,f in [('B491','outputs/b4_9_1/v1/completion_receipt.json'),('B492','outputs/b4_9_2/v1/completion_receipt.json'),('B493','outputs/b4_9_3/v1/completion_receipt.json')]},
        implementation_unchanged=True,old_tests_and_reports_unchanged=True,approval_granted=False,recorder='OFF',paused=True)
    assert not preservation['existing']['mismatches'] and not preservation['runtime']['mismatches'] and preservation['runtime_file_set_unchanged']
    assert preservation['env_metadata_unchanged'] and all(not v['mismatches'] for v in preservation['prior_seals'].values())
    new_json('preservation_and_OFF_receipt.json',preservation)
    final=dict(schema_version='B494_SAFETY_ACCEPTANCE_V1',verdict='FAIL',reason='Two HIGH and two MEDIUM residual issues independently reproduced',
        closure={row['id']:row['verdict'] for row in matrix},protocol_approval='NOT_GRANTED',revision4='UNAPPROVED_UNCHANGED',
        revision5='INACTIVE_UNREGISTERED_CANDIDATE_UNCHANGED',recorder='OFF',paused=True,
        genuine_predictions=0,genuine_outcomes=0,trading='DISABLED_NO_AUDIT_ORDER_PATH',November2_operation='BLOCKED',
        repairs_performed=False,independent_adversarial_counts=suites['independent']['counts'])
    new_json('final_safety_verdict.json',final)
    table='\n'.join('| B492-'+f+' | '+v+' | '+why+' |' for f,v,why,_ in verdicts)
    def report(name,title,body):
        with (OUT/name).open('x') as f:f.write('# '+title+'\n\n'+body.strip()+'\n')
    report('B4_9_4_AUDIT_METHOD_AND_THREAT_MODEL.md','B4.9.4 — Independent adversarial audit method','''
This is fresh adversarial verification against the actual candidate, not acceptance inherited from its author's59tests. It is independent of the implementation's reporting assertions through separate fixtures, test cases, import-graph construction and standard-library byte/chain checks. It was performed in the same assistant/workspace context, not by an external human, separate called model or public certifier. No subagents or external-reviewer claim.

Threats examined: contradictory/stale source support, unavailable dependencies mixed with established corrections, atomicity and lost acknowledgments, append-time safety rejections, missing calendar authority, inclusive lifetime slots, terminal-state interactions, imported helper tampering and changing evidence versus immutable code. Privileged administrator/memory/compiled-bytecode attacks and numerical-library binary attestation are not certified by source hashes. Long-duration real deployment and power-loss/fsync durability were not executed.

The baseline is read independently before any new tests:5397pre-existing files,130recursive runtime files,actual revision4and candidate5bindings,model and original47-event genuine chain. Git is unusable;no Git cleanliness claim. Only a new audit test and files under this additive output directory were written. No implementation repairs,registration,approval,real-mode recorder call,source download,broker/account action or genuine prediction/maturation was performed.

The new test generator uses40original identities but a different synthetic price function and newly constructed receipt/review fixtures. All such files are SYNTHETIC_QA,not NSE evidence. Writer fuses restrict Ledger.connect to each pytest temporary directory. All deliberate source changes target new scratch files or copied dependency trees,never earlier evidence. No genuine database is used as test storage. A QA-only OFF case replaces the writer with a failing sentinel. The genuine chain is inspected only with mode=ro&immutable=1/query_only and sidecar checks.

Limits are explicit: an honest review timestamp and hash do not independently authenticate human review or source rights. The stale-review case tests a missing causal admissibility predicate,not a claim that an actual NSE human submitted false evidence. Hypothetical future months test lifecycle arithmetic only,not invented official sessions. Current2026calendar restrictions deliberately block unsupported later horizons.
''')
    report('B4_9_4_SEVEN_FINDING_CLOSURE_MATRIX.md','B4.9.4 — Seven-finding closure matrix',f'''
| Finding | Independent verdict | Reason |
| --- | --- | --- |
{table}

Exact ordinary failed/passed adversaries and their source-derived witnesses are in `seven_finding_closure_matrix.json`, `adversarial.xml`, `counterexample_repeat.xml` and `residual_findings.json`. “CLOSED” is bounded closure of that implementation defect,not experiment approval or proof of profitable/real deployment. F03is fixed by rejecting the unsupported December horizon,not by acquiring the missing calendar. F05does not assert that a15-year real calendar/deployment was validated. F07covers the actual local import graph and selected version boundary,not runtime binary/admin attestation.

Original controls that survived independent probes: custom/missing source rejections exclude affected labels; unrelated future action scope does not invalidate consumed inputs; exact20+5session indexing and deadline-only damage reject; lost acknowledgment of a committed operational receipt recovers one receipt; counters distinguish duplicate attempts/missed slots; an ordinary empty terminal snapshot prevents later prediction appends; copied normalizer/control/scoring helper edits reject; omitted pins reject while unchanged-byte timestamp changes pass; OFF never reaches a writer.
''')
    issue_text='\n\n'.join('## '+r['id']+' — '+r['severity']+': '+r['title']+'\n\nObserved: '+r['witness']+'.\n\nSource: '+', '.join('`'+s+'`' for s in r['source'])+'.\n\nRequired corrective direction (NOT implemented): '+r['required_action']+'.' for r in residuals)
    report('B4_9_4_CROSS_CUTTING_AND_RESIDUAL_FINDINGS.md','B4.9.4 — Cross-cutting counterexamples',issue_text+'''

## Interactions and impact

F02×F06: known input invalidation can either be lost when another source is missing,retaining stale matched evaluation,or be recorded but leave a no-outcome prediction unresolved forever at the cap. These are different failure paths,not duplicate descriptions. F01×F04: source admission can reject correctly while losing the operational record; fail-closed prediction safety is not equivalent to durable abstention history. F03×F05: monthly counting does not supply missing official sessions; December1must remain blocked despite any available monthly slot. F07×candidate5: byte integrity of this exact source passes,but correctly hashed code can still implement the four wrong decisions above. New registration cannot turn a flawed implementation into a safe one.

The5newfailed assertions are unmarked ordinary failures: one stale-review case,two correction-plus-missing variants,one append-rejection history case,one terminal-cap case. All5repeated in fresh fixtures. Two HIGH issues can preserve or admit scientifically unsupported evaluation. Two MEDIUM issues compromise audit completeness or terminal lifecycle. No genuine wrong label,account loss or executed trade is alleged; genuine counts remain zero. These are residual/newly demonstrated gaps,not evidence that B493caused every underlying issue.
''')
    report('B4_9_4_REPRODUCIBILITY_AND_REGRESSION.md','B4.9.4 — Executed tests and reproduction','''
Fresh independent suite: **22passed,5failed,0xfail,0skips** (27cases). The5counterexamples were repeated: **5failed,22deselected**,no new skip/xfail marking. These are findings,not a green audit.

Original repaired suite rerun: **59passed,7expected legacy failures,0ordinary failures,0ordinary skips**. With expected-failure markers disabled, the preserved legacy module produced **7actual failures**. Their traces match the intended vulnerable assertions/absent field,not errors introduced by a new fixture. Thus the7legacy xfails are genuine known pre-repair regressions,not newly failing repaired tests hidden by marking. This coexistence with5newordinary failures refutes complete safety closure without disputing the59oldpasses.

The archived full Python result1070passed/5failed/7xfail was NOT rerun here. Its five failure causes were independently reconstructed by hashing each actual baseline: `.gitignore`only for pre-B0, `b0.sqlite3`only for each of the four old runtime assertions. Every corresponding protected research comparison still matches. This is attribution/reconciliation,not changing failed assertions to pass. Current account hash matches the prior user-confirmed app activity receipt. No restore or secret-ignore weakening.

No fresh frontend/build/browser/C++suite was executed: this is an audit-only change with no UI/API/engine implementation edits. Historical results remain historical. XML/logs and machine `regression_receipt.json` contain every test and witness. Separate test runs are not pooled into a misleading unique-case pass count.

```sh
.venv/bin/python -m pytest -q tests/test_adversarial_b494.py -o junit_family=xunit1
.venv/bin/python -m pytest -q tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py
```

The first command deliberately exposes5unfixed safety failures;the last exposes7legacy failures. Use new log/XML destinations if reproducing;do not overwrite this audit version or rerun one-shot publication. No activation command exists here. The audit did not silently repair discovered problems or weaken any existing test.
''')
    report('B4_9_4_PROTOCOL_AND_CANDIDATE_BINDING.md','B4.9.4 — Frozen science and candidate binding review',f'''
Independent canonical protocol hash revision4: `{canonical_hash(p4)}`; processing `{canonical_hash(p4['processing'])}`. Candidate5: `{canonical_hash(p5)}`; processing `{canonical_hash(p5['processing'])}`. Candidate file-byte SHA: `{file_hash(ROOT/'outputs/b4_9_3/v1/candidate_protocol_revision5.json')}`. Canonical and byte hashes are different domains and both match the saved configuration/receipt.

All ten scientific sections compare value-identical: question,population,secondary cohort,model,eligibility,schedule,outcome,ranking,analysis,Top10. Exact40original identities,min15,original16secondary,frozen features/Ridge and20-session momentum,paired IC,20+5calendar rules,126/180thresholds and9%each+10%cash are retained. This is scientific-document conformance,not successful safety implementation. No original model was fitted/replaced and no realized alpha or execution-price claim follows.

The independent import walk (no hardcoded namespace filter) finds75local sources,exactly the candidate pins;all75byte hashes and9immutable data hashes match. Actual changes in copied normalization/control/scoring helpers reject;metadata-only timestamp changes and permitted new evidence do not require repinning code. External Python/SQLite/NumPy/pandas/SciPy versions are recorded;binary attestation is outside this source-hash boundary.

Candidate5changes safety-relevant processing,receipt schemas,dependency scope,operational start and terminal handling. **New immutable registration and separate approval are mandatory**, and discovered residuals now require an explicitly authorized corrected candidate first. Bind its complete code/data/version set,canonical protocol/processing hashes,model hash,config scope and genuine destination. Do not repoint revision4or approve the old hash silently. This audit performs none of those actions.

Required boundaries: corrected-engineering verification followed by independent safety re-acceptance;separate research-design approval;only later explicit passive-only activation approval naming exact bindings,first future permitted decision and expiry. Both real configs remain OFF/paused/null approvals/null first_signal. Candidate5explicitly rejects real writes while unregistered. No active registry was replaced. The old non-overlap-sensitivity selection and generic formal-inference-label ambiguities still need pre-approval clarification,not favorable outcome-based reinterpretation. The live diagnostics/frozen_primary consumer distinction must remain explicit.
''')
    report('B4_9_4_PRESERVATION_LEDGER_AND_OFF.md','B4.9.4 — Preservation and mandatory final state',f'''
Independently recomputed **5397/5397pre-existing files unchanged**, **130/130runtime files unchanged**,same runtime file set. Prior B4911496/1496,B49211/11and B49341/41seals match. `.env`metadata unchanged;contents not read or hashed. Existing .gitignore secret protection,all source/downloads/research artifacts,old tests and all registrations/receipts/seals remain unchanged. No usable Git metadata;no clean working-tree claim.

Actual genuine research ledger: **47events**,canonical hash chain and monotonic timestamps valid;head`{state['head']}`unchanged. Latest mode OFF;zero PREDICTION/SCORE/B491_PREDICTION or outcome events. Opened only read-only/immutable with query_only and no sidecars. No schema constructor/reset/chmod/write was run on the genuine or account database. Mutable test ledgers were isolated in pytest temporary directories,not application runtime. No existing service was stopped or modified.

Revision4remains UNAPPROVED;candidate5remains INACTIVE/UNREGISTERED/UNAPPROVED. Real configs are OFFand paused;design/passive references and first_signal remain null. No approvals,registrations,live recorder/maturation,backfill,trading,broker call,source acquisition,model fit or genuine observation was created. November2operation remains BLOCKED. Tests use explicitly fake approval/first-date values only inside SYNTHETIC_QAtemporary configurations;these are not user approvals.

`audit_before.json`,`preservation_and_OFF_receipt.json`and exact original-baseline reconciliation retain the evidence. The new local seal hashes closed audit artifacts and new test source,not itself or open stdout. It is tamper evidence,not external timestamp certification or proof against privileged alteration.
''')
    report('B4_9_4_BLOCKERS_AND_REQUIRED_CORRECTIVE_ACTIONS.md','B4.9.4 — Blockers and correction scope','''
Safety acceptance is blocked by B494-N01–N04. Do not activate candidate5or treat its engineering-completion report as approval. Current audit authority does NOT include repairs;none were made.

Any later repair authorization should require: (1)timely,source-bound finality/action-scope qualification,with static evidence distinguished; (2)durable invalidation of known relevant corrections even when other data are incomplete,without blanket invalidation of unrelated observations; (3)durable attributable operational outcomes for append-time rejection under an authorization-respecting failure/retry policy; (4)cap resolution/freezing for definitively invalidated predictions without invented outcome records. Preserve immutable earlier records and avoid rescoring old signals or reopening a terminal primary sample.

Repeat these5independent counterexamples plus new combinations and all original tests. Review exact source/dependency changes under a new candidate hash and registration proposal. Re-audit before any design/passive activation decision;do not grant either automatically. Full real deployment,external storage durability,source authenticity and package-binary attestation are not established by these synthetic tests.

November2also requires actual qualified October30cutoff data,post-completion official calendar/security-closing/superseding-notice review,real stable provider receipts,full consumed-window identity/action/basis support and at least15qualified finite names. No October23preview or synthetic fixture may substitute. December1remains blocked without reviewed five-session deadline coverage beyondDecember31;do not infer2027trading dates. No new market-data acquisition was authorized/performed in this audit.
''')
    report('B4_9_4_FINAL_SAFETY_ACCEPTANCE_VERDICT.md','B4.9.4 — Independent safety acceptance: FAIL',f'''
**FAIL.** Four residual material issues (two HIGH,two MEDIUM) were independently reproduced as five unmarked failing adversaries and repeated in fresh fixtures. The candidate cannot receive complete safety acceptance. This is not an INCONCLUSIVE result: concrete executions contradict complete closure. No repair was performed.

| Finding | Verdict | Reason |
| --- | --- | --- |
{table}

New risks: stale finality/action-scope review can support a later matured endpoint;known raw-identical corrections are suppressed by any missing consumed dependency while prior matched evaluation remains;append-time source rejection loses the operational attempt;an invalidated/no-outcome prediction prevents cap freeze. No genuine wrong outcome or trade is alleged.

Executed counts: independent **22passed/5failed**,repeat **5failed**,original regression **59passed/7expected legacy failures**,legacy markers disabled **7actual failures**;ordinary skips0. The prior full-suite five archival/account exceptions were independently rechecked,not hidden or “fixed”;full/frontend/C++/browser suites were not rerun by this audit.

Preservation: **5397/5397existing files**, **130/130runtime files** unchanged;prior seals verified;genuine ledger47events with unchanged head andzero predictions/outcomes. Revision4UNAPPROVED. Revision5INACTIVEcandidate,pending a corrected separately reviewed registration/approval. RecorderOFFand paused. Trading disabled;November2prospective operationBLOCKED.

Required next step is a separately authorized narrow remediation and renewed independent adversarial audit,not activation or research training. Keep all prior evidence and this failed-audit record. No registration,scientific/design approval,passive activation or order permission is granted by any CLOSED row. Stop after B4.9.4.
''')
    print('B494 audit published: FAIL;four residual findings;no implementation changes;recorder OFF')


def seal():
    b=read(OUT/'audit_before.json');assert not compare(b['files'])['mismatches'] and not compare(b['runtime'])['mismatches']
    state=genuine_state();assert state['count']==b['ledger']['count'] and state['head']==b['ledger']['head']
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='completion_receipt.json']+[ROOT/'tests/test_adversarial_b494.py']
    new_json('completion_receipt.json',dict(schema_version='B494_COMPLETION_V1',recorded_at=datetime.now(timezone.utc).isoformat(),
        acceptance='FAIL',residual_issues=4,independent_failed_cases=5,recorder='OFF',paused=True,protocol_approval=False,
        genuine_state=state,sha256={str(p.relative_to(ROOT)):file_hash(p) for p in sorted(set(files))},self_hash_excluded=True,
        no_implementation_changes=True,no_genuine_or_account_writes=True,no_trading=True))
    print('B494 closed-file seal published')


if __name__=='__main__':seal() if sys.argv[1:]==['seal'] else publish()
