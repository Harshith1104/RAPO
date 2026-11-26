"""One-shot engineering evidence publisher, not runtime or independent acceptance.

Only new B495 outputs are written. Existing SQLite is opened immutable/read-only.
Run after logs are closed; the completion seal is produced separately.
"""
import ast
import difflib
import hashlib
import importlib.util
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/b4_9_5/v1'
SCIENCE = ('question', 'population', 'robustness_cohort', 'model', 'eligibility',
           'schedule', 'outcome', 'ranking', 'analysis', 'top10')


def read(path):
    return json.loads(Path(path).read_text())


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def new_json(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def format_prose(body):
    """Space prose around numerals without changing literal evidence or code."""
    lines, fenced = [], False
    for line in body.strip().splitlines():
        if line.startswith('```'):
            fenced = not fenced
        if not fenced and not line.startswith('```'):
            parts = line.split('`')
            for i in range(0, len(parts), 2):
                parts[i] = re.sub(r'(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])', ' ', parts[i])
                parts[i] = parts[i].replace('reviewOctober', 'review October')
            line = '`'.join(parts)
        lines.append(line)
    return '\n'.join(lines)


def compare(files):
    wrong = [p for p, h in files.items() if not (ROOT / p).is_file() or digest(ROOT / p) != h]
    return dict(total=len(files), matched=len(files) - len(wrong), mismatches=wrong)


def results(name):
    tree = ET.parse(OUT / name)
    counts = dict(passed=0, failed=0, expected_failures=0, ordinary_skips=0)
    cases = []
    for case in tree.iter('testcase'):
        failure, error, skip = case.find('failure'), case.find('error'), case.find('skipped')
        state = ('failed' if failure is not None or error is not None else
                 'expected_failures' if skip is not None and skip.get('type') == 'pytest.xfail' else
                 'ordinary_skips' if skip is not None else 'passed')
        counts[state] += 1
        message = failure if failure is not None else error
        properties = {p.get('name'): p.get('value') for p in case.findall('./properties/property')}
        cases.append(dict(id=case.get('classname') + '::' + case.get('name'), status=state,
                          message=message.get('message') if message is not None else None,
                          witness=json.loads(properties['audit_witness']) if 'audit_witness' in properties else None))
    return dict(xml=name, counts=counts, cases=cases)


def genuine_state():
    path = ROOT / 'paper_trading/runtime/prospective-b45.sqlite3'
    if any(Path(str(path) + suffix).exists() for suffix in ['-wal', '-shm', '-journal']):
        raise RuntimeError('Require quiescent genuine ledger for immutable inspection')
    with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as connection:
        connection.execute('PRAGMA query_only=ON')
        connection.row_factory = sqlite3.Row
        rows = list(connection.execute('SELECT * FROM events ORDER BY seq'))
    head, last, types, modes = '0' * 64, None, {}, []
    for row in rows:
        data = dict(row)
        payload = json.loads(data['payload'])
        body = {k: data[k] for k in ['seq', 'event_key', 'kind', 'created_at']}
        body.update(payload=payload, previous_hash=head)
        assert data['previous_hash'] == head and canonical_hash(body) == data['record_hash']
        stamp = datetime.fromisoformat(data['created_at'])
        assert last is None or stamp >= last
        head, last = data['record_hash'], stamp
        types[data['kind']] = types.get(data['kind'], 0) + 1
        if data['kind'] == 'MODE':
            modes.append(payload)
    return dict(events=len(rows), head=head, types=types, chain_valid=True, latest_mode=modes[-1],
                genuine_predictions=sum(n for k, n in types.items() if k in ['PREDICTION', 'B491_PREDICTION', 'SCORE']),
                genuine_outcomes=sum(n for k, n in types.items() if k in ['OUTCOME', 'B491_OUTCOME']))


def import_graph():
    todo = ['research.safety_b495.' + x for x in ['binding', 'adapter', 'finality', 'dependencies',
                                                'lifecycle', 'commit', 'operations', 'evaluation']]
    seen, files = set(), set()
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        base = ROOT.joinpath(*name.split('.'))
        path = base / '__init__.py' if (base / '__init__.py').is_file() else base.with_suffix('.py')
        if not path.is_file():
            continue
        files.add(str(path.relative_to(ROOT)))
        package = name if path.name == '__init__.py' else name.rsplit('.', 1)[0]
        todo.extend('.'.join(name.split('.')[:i]) for i in range(1, len(name.split('.'))))
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                todo.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = importlib.util.resolve_name('.' * node.level + (node.module or ''), package) if node.level else node.module
                if module:
                    todo.extend([module] + [module + '.' + a.name for a in node.names if a.name != '*'])
    return files


def preservation():
    before = read(OUT / 'before.json')
    state = genuine_state()
    assert {k: state[k] for k in before['ledger']} == before['ledger']
    assert state['genuine_predictions'] == state['genuine_outcomes'] == 0
    assert state['latest_mode']['mode'] == 'OFF'
    env = (ROOT / '.env').stat()
    metadata = dict(mode=env.st_mode, size=env.st_size, mtime_ns=str(env.st_mtime_ns), inode=env.st_ino)
    seals = {tag: compare(read(ROOT / path)['sha256']) for tag, path in [
        ('B491', 'outputs/b4_9_1/v1/completion_receipt.json'),
        ('B492', 'outputs/b4_9_2/v1/completion_receipt.json'),
        ('B493', 'outputs/b4_9_3/v1/completion_receipt.json'),
        ('B494', 'outputs/b4_9_4/v1/completion_receipt.json')]}
    result = dict(existing=compare(before['files']), runtime=compare(before['runtime']), prior_seals=seals,
                  runtime_file_set_unchanged=set(before['runtime']) == {str(p.relative_to(ROOT)) for p in (ROOT / 'paper_trading/runtime').rglob('*') if p.is_file()},
                  env_metadata_unchanged=metadata == before['env_metadata'], env_contents_not_read_or_hashed=True,
                  genuine_ledger=state, no_genuine_or_account_writes=True)
    assert not result['existing']['mismatches'] and not result['runtime']['mismatches']
    assert result['runtime_file_set_unchanged'] and result['env_metadata_unchanged']
    assert all(not value['mismatches'] for value in seals.values())
    return result


def binding_review():
    protocols = {rev: read(ROOT / path) for rev, path in [
        ('4', 'outputs/b4_9_1/v1/proposed_protocol_revision4.json'),
        ('5', 'outputs/b4_9_3/v1/candidate_protocol_revision5.json'),
        ('6', 'outputs/b4_9_5/v1/candidate_protocol_revision6.json')]}
    configs = {rev: read(ROOT / path) for rev, path in [
        ('4', 'outputs/b4_9_1/v1/recorder_OFF_revision4.json'),
        ('5', 'outputs/b4_9_3/v1/candidate_recorder_OFF.json'),
        ('6', 'outputs/b4_9_5/v1/candidate_recorder_OFF.json')]}
    for value in configs.values():
        assert value['mode'] == 'OFF' and value['paused']
        assert all(value[k] is None for k in ['design_approval', 'passive_approval', 'first_signal'])
        assert value.get('review_ack') is None
        assert digest(value['protocol_file']) == value['protocol_sha256']
        assert canonical_hash(read(value['protocol_file'])) == value['protocol_hash']
    p = protocols['6']
    science = {k: protocols['4'][k] == protocols['5'][k] == p[k] for k in SCIENCE}
    assert all(science.values()) and p['recorder'] == protocols['5']['recorder']
    assert not any(p['safety_candidate'][k] for k in ['registered', 'approved', 'activation'])
    graph = import_graph()
    assert graph == set(p['processing']['code_hashes'])
    code, data = compare(p['processing']['code_hashes']), compare(p['processing']['data_hashes'])
    assert not code['mismatches'] and not data['mismatches']
    assert digest(p['model']['file']) == p['model']['file_sha256']
    return dict(protocol_hashes={k: canonical_hash(v) for k, v in protocols.items()},
                processing_hashes={k: canonical_hash(v['processing']) for k, v in protocols.items()},
                candidate_file_sha256=digest(OUT / 'candidate_protocol_revision6.json'),
                science_sections_equal=science, recorder_definition_equal=True,
                code_pins=code, data_pins=data, graph=sorted(graph), real_configs=configs,
                model=p['model'], registered=False, approved=False, activation=False,
                new_immutable_registration_required=True, performed=False,
                safety_acceptance='PENDING_INDEPENDENT_RE_AUDIT')


def archived_failures():
    pre = read(ROOT / 'outputs/b0/v1/protected_before.json')
    baseline = compare(pre['files'])
    assert baseline['mismatches'] == ['.gitignore']
    runtime = []
    for path in ['outputs/b4_8/manual_intake_v2/before.json', 'outputs/b4_8/provenance_closure_v3/before.json',
                 'outputs/b4_9/v1/before.json', 'outputs/b4_9_1/v1/before.json']:
        old = read(ROOT / path)
        research, account = compare(old['files']), compare(old['runtime'])
        assert not research['mismatches'] and account['mismatches'] == ['paper_trading/runtime/b0.sqlite3']
        runtime.append(dict(baseline=path, research=research, runtime=account))
    attribution = read(ROOT / 'outputs/b4_9_1/v1/concurrent_operator_activity.json')
    account_hash = digest(ROOT / 'paper_trading/runtime/b0.sqlite3')
    assert account_hash == attribution['observed_sha256']
    return dict(pre_B0=baseline, current_gitignore_hash=digest(ROOT / '.gitignore'),
                current_account_hash=account_hash, user_confirmation=attribution['user_confirmation'],
                four_runtime_assertions=runtime, no_restore_or_baseline_rebase=True)


def publish():
    before, focused, full = (results(name) for name in ['before_adversaries.xml', 'targeted_final.xml', 'python_full.xml'])
    assert before['counts']['failed'] == 5 and before['counts']['passed'] == 0
    assert focused['counts']['failed'] == focused['counts']['ordinary_skips'] == focused['counts']['expected_failures'] == 0
    old_audit = [c for c in full['cases'] if c['status'] == 'failed' and c['id'].startswith('tests.test_adversarial_b494::')]
    archived = [c for c in full['cases'] if c['status'] == 'failed' and c not in old_audit]
    expected_archive_names = {'test_every_pre_b0_file_preserved', 'test_real_intake_no_silent_inference_or_protected_rewrite',
                              'test_real_source_dry_run_and_global_preservation', 'test_preservation_and_genuine_recorder_off',
                              'test_no_source_review_or_preview_mutated_prior_seals_or_accounts'}
    assert len(old_audit) == 5 and len(archived) == 5
    assert {c['id'].split('::')[-1] for c in archived} == expected_archive_names
    assert full['counts']['failed'] == 10 and full['counts']['expected_failures'] == 7 and full['counts']['ordinary_skips'] == 0
    current = [c for c in full['cases'] if c['id'].startswith('tests.test_safety_b495::')]
    assert len(current) == focused['counts']['passed'] and all(c['status'] == 'passed' for c in current)
    cpp = (OUT / 'cpp_release.log').read_text()
    assert ('100% tests passed, 0 tests failed out of 5' in cpp or '100% tests passed out of 5' in cpp)
    assert '5/5 Test #5:' in cpp
    integrity, binding, archive = preservation(), binding_review(), archived_failures()
    new_json('preservation_and_OFF_receipt.json', integrity)
    new_json('protocol_and_binding_review.json', binding)
    new_json('archived_failure_reconciliation.json', archive)
    new_json('regression_receipt.json', dict(before=before, focused=focused, full=full,
        current_candidate_cases=len(current), candidate5_retained_failures=old_audit,
        archival_baseline_failures=archived, unexpected_failures=[], cpp=dict(passed=5, failed=0),
        warnings=dict(total=31, starlette_testclient_deprecation=1, legacy_hmmlearn_numpy_shape_deprecation=30),
        frontend_browser='NOT_RERUN_NO_UI_API_CHANGES', empty_interrupted_log='targeted_attempt5.log: no completed test result;not counted'))
    matrix = [
        dict(finding='F01', status='FIXED', root_cause='Composite finality review could predate the endorsed session/source;cached and append paths lacked a causal finality binding',
             repair='Causal review/source/session proof;fingerprint and source/config guards under lock;monotonic finality revisions;changed cached dependencies revalidated',
             source=['finality.py:proof', 'adapter.py:preflight,outcome,_write,_run'], test_prefixes=['test_replay_F01', 'test_F01_']),
        dict(finding='F02', status='FIXED', root_cause='Global incompleteness prevented independent known corrections from reaching durable invalidation',
             repair='Separate positive corrections,absence and unknown components;monotonic invalidation plus explicit dependency review;live/frozen evaluation suppression',
             source=['dependencies.py:assess', 'adapter.py:_dependency_assessment', 'evaluation.py:evaluate'], test_prefixes=['test_replay_F02', 'test_F02_']),
        dict(finding='F04', status='FIXED', root_cause='The rejected business append had no independently durable operational intent/result',
             repair='Approved durable intent;atomic business/result;attributed rejection or explicit persistence-unknown state;idempotent recovery without backfill or OFF bypass',
             source=['operations.py', 'commit.py:transact', 'adapter.py:_run,resolve_failed_attempt'], test_prefixes=['test_replay_F04', 'test_F04_']),
        dict(finding='F06', status='FIXED', root_cause='The cap required accepted outcomes even for predictions already definitively invalidated',
             repair='Invalidated predictions resolve as auditable exclusions;retain180slots and first126prefix;atomic immutable freeze and revision-only post-freeze handling',
             source=['lifecycle.py:terminal_payload,accounting', 'commit.py:transact', 'evaluation.py:evaluate'], test_prefixes=['test_replay_F06', 'test_F06_']),
    ]
    for row in matrix:
        row['tests'] = [c['id'] for c in focused['cases'] if any(c['id'].split('::')[-1].startswith(x) for x in row['test_prefixes'])]
        row['scope'] = 'Engineering result on isolated synthetic fixtures;independent safety acceptance pending'
    for finding in ['F03', 'F05', 'F07']:
        matrix.append(dict(finding=finding, status='REGRESSION VERIFIED',
                           tests=[c['id'] for c in focused['cases'] if finding in c['id']], scope='Previously closed;not newly repaired'))
    new_json('seven_finding_engineering_matrix.json', matrix)
    # Existing source is the sealed archived comparison,not a Git reconstruction.
    sealed = read(ROOT / 'outputs/b4_9_4/v1/audit_before.json')['files']
    diffs, index = [], []
    for name in ['adapter', 'binding', 'commit', 'evaluation', 'lifecycle']:
        old = 'research/safety_b493/' + name + '.py'
        new = 'research/safety_b495/' + name + '.py'
        assert digest(ROOT / old) == sealed[old]
        diffs.extend(difflib.unified_diff((ROOT / old).read_text().splitlines(True), (ROOT / new).read_text().splitlines(True), fromfile=old, tofile=new))
        index.append(dict(old=old, old_sha256=sealed[old], new=new, new_sha256=digest(ROOT / new), old_preserved=True))
    with (OUT / 'implementation_vs_sealed_candidate5.diff').open('x') as stream:
        stream.writelines(diffs)
    new_json('source_change_index.json', dict(comparisons=index,
        new_runtime_helpers=['finality.py', 'dependencies.py', 'operations.py'], report_not_runtime=True,
        old_implementation_tests_and_outputs_unchanged=True, git_metadata_usable=False))
    final = dict(schema_version='B495_ENGINEERING_VERDICT_V1', recorded_at=datetime.now(timezone.utc).isoformat(),
        findings={r['finding']: r['status'] for r in matrix}, engineering='TARGETED_REMEDIATION_TESTED',
        safety_acceptance='PENDING_INDEPENDENT_RE_AUDIT', protocol_approval='NOT_GRANTED',
        recorder='OFF', paused=True, genuine_predictions=0, genuine_outcomes=0,
        prospective_operation='BLOCKED', revision4='UNAPPROVED_UNCHANGED', revision5='INACTIVE_UNREGISTERED_UNCHANGED',
        revision6='INACTIVE_UNREGISTERED_REQUIRES_NEW_REGISTRATION_AND_APPROVAL',
        next_step='B4.9.6 independent adversarial re-audit;not started',
        focused=focused['counts'], full_python=full['counts'], cpp=dict(passed=5, failed=0),
        prior_artifacts_and_runtime_unchanged=True, no_trading=True, no_fit=True, no_provider_requests=True)
    new_json('final_engineering_verdict.json', final)
    def report(name, title, body):
        with (OUT / name).open('x') as stream:
            stream.write('# ' + format_prose(title) + '\n\n' + format_prose(body) + '\n')
    table = '\n'.join('| ' + r['finding'] + ' | ' + r['status'] + ' |' for r in matrix)
    report('B4_9_5_ROOT_CAUSE_AND_REPAIR_MATRIX.md', 'B4.9.5 — Root causes and demonstrated repairs', f'''
| Finding | Engineering disposition |
| --- | --- |
{table}

FIXED is the author's bounded engineering disposition, not independent acceptance. `seven_finding_engineering_matrix.json` traces each defect to production functions and executed tests. All four original residuals were reproduced as five ordinary failures before repair, then the exact original adversaries passed through the new candidate layer without editing their assertions.

F01: a review previously available before an endpoint could be reused as finality endorsement. The current composite review must follow the completed-session floor and the relevant actual second receipt, precede evaluation time, and bind cutoff/calendar/source bytes. Static identity assertions may be older. There is no invented elapsed-hour TTL or scientific horizon change. Changed source/review/fingerprint and concurrent invalidation reject under the transaction guard; newer outcomes cannot be superseded by older or same-clock conflicting finality.

F02: `changed && incomplete` formerly suppressed a known correction. Four explicit states now distinguish verified absence, known correction, unknown components and their combination. Source-bound positive corrections persist invalidation despite unrelated or same-symbol gaps and partial exports. Incomplete exports cannot prove absence. Identity/basis corrections and historical action revisions propagate to pending/matured/live and terminal-validity views. Future effective dates and nonconsumed securities remain outside the frozen consumed scope.

F04: a failed business append formerly erased the authorized attempt. Durable intent is separate from business acceptance; business/result/terminal records share a transaction. Rejections retain attributed history when authorized storage permits it. Persistence outages report UNRESOLVED rather than durable success. ACK-loss read recovery, interrupted intent, rollback, simultaneous duplicate and conflicting retries are tested. No audit fallback can bypass OFF or approval controls.

F06: definitive invalidation formerly left a prediction unresolved forever at the cap. It now resolves as an exclusion with prediction/invalidation hashes, never as a fake accepted outcome. The inclusive180-slot boundary, first126valid prefix and original statistics remain unchanged. Terminal records are immutable; later corrections require separately versioned analysis without collection reopening.
''')
    report('B4_9_5_IMPLEMENTATION_CHANGELOG.md', 'B4.9.5 — Additive implementation changes', '''
Only new `research/safety_b495/`, `tests/test_safety_b495.py` and this output version implement this remediation. All earlier implementations, tests and audit failures remain preserved. `implementation_vs_sealed_candidate5.diff` compares new modules against SHA-verified sealed candidate5 source; `source_change_index.json` binds both versions. No usable Git metadata or clean-tree claim.

`finality.py` implements causal finality proofs; `dependencies.py` separates known and unknown correction components; `operations.py` defines stable attributed intent identities, durable rejection and explicit unresolved persistence exceptions. `adapter.py` reuses frozen scoring/approvals while enforcing new preflight, dependency, finality, recovery and commit controls. `commit.py` transactionally binds business events/results/freezes. `lifecycle.py` adds definitive exclusions and intent-aware counters; `evaluation.py` retains frozen primary data while suppressing invalid current inference. `binding.py` proposes a new inactive revision. `report.py` is one-shot engineering publication, excluded from the runtime import graph.

The B494 test source is loaded under a new module identity solely for the repaired-path test replay; only that isolated alias selects candidate6. The original audit module continues to test preserved candidate5 and still fails its five residual cases. No assertion is weakened or failure reclassified as xfail. All source/evidence mutations and SQLite writes in new tests are constrained to pytest scratch paths. Simulated future dates and event structures are explicitly SYNTHETIC_QA, not acquired NSE observations.

No React/FastAPI/C++ behavior, genuine ledger, account, active registry pointer, approval, model, original universe/features, scientific horizon, statistic or financial result was changed. No source acquisition, fit, strategy run, scheduled recorder or genuine inference was performed.
''')
    report('B4_9_5_BEFORE_AFTER_ADVERSARIES.md', 'B4.9.5 — Executed before/after evidence', f'''
Original run: **5 failed / 0 passed**,22deselected, against unchanged candidate5 (`before_adversaries.log/xml`). These are F01 stale review, F02 missing dependency plus known correction (two variants), F04 source change before append losing history, and F06 invalidated/no-outcome cap freeze. Original stack traces and assertion witnesses are retained.

| Exact adversary | Original observed behavior | Candidate6 observed behavior |
| --- | --- | --- |
| F01 reviewOctober28 endorses November30 endpoint | MATURED,n40 | No accepted metrics; no matured outcome |
| F02 known correction + missing other security source | matched1,no invalidation | matched0,durable invalidation,explicit unknown component |
| F02 known correction + missing same security source | matched1,no invalidation | matched0,durable invalidation,explicit unknown component |
| F04 source changes just before append | No ledger events | START,intent,abstention,result;zero predictions |
| F06 invalidated prediction without outcome at cap | cap closed,terminal null | Durable terminal,empty valid membership,explicit exclusion,no invented outcome |

`before_after_witnesses.json` records the original and repaired test-emitted values, with the source XML retaining complete failure traces. These are synthetic adversarial observations, not genuine research outcomes.

Published candidate6 focused run: **{focused['counts']['passed']} passed / 0 failed / 0 xfail / 0 ordinary skips**, including all five exact original counterexamples and materially different tests. `targeted_final.xml` enumerates every case. Earlier completed engineering runs are retained as separate attempts, not pooled into a unique-test count. `targeted_attempt5.log` is empty and has no completion evidence; it contributes no pass claim.

Additional challenges include causal same-day second receipts, commit-time fingerprint/source changes, concurrent known invalidation, stale cached receipts, later source versions, partial action exports, corrected identity/basis, unknown-after-known history, excluded-symbol and future-action isolation, failed storage and ACK-loss ambiguity, process restart, malformed sources, concurrent duplicate/conflicting attempts, cap179/180/181, interrupted freeze, invalidation at/after cap and copied code tampering. Test fixtures use no authentic future market data.

Reproduce using NEW log destinations: `.venv/bin/python -m pytest -q tests/test_safety_b495.py -o junit_family=xunit1`. The preserved `tests/test_adversarial_b494.py` deliberately remains red against candidate5. Do not overwrite earlier XML/logs or run one-shot freeze/publication into this occupied version.
''')
    report('B4_9_5_CROSS_FINDING_REGRESSION.md', 'B4.9.5 — Cross-finding interactions', '''
| Interaction | Executed coverage / retained boundary |
| --- | --- |
| F01 × F02 | Known corrections persist before stale finality rejection; commit-time invalidation blocks outcome; later unknown/clean review cannot erase invalidation; cached results are not current endorsement |
| F02 × F06 | Invalidation without outcome freezes as exclusion at cap; correction arriving at cap latches atomically; post-freeze correction suppresses current formal inference without changing stored primary |
| F04 × OFF/idempotency | OFF performs no write; revoked approval cannot use a rejection fallback; lost ACK recovers one record; duplicates/concurrent retries produce one prediction; storage unavailable remains explicit unresolved |
| F05 × F06 | Inclusive179/180/181 boundaries; persisted attempts count as attempts, not eligible decisions; no reset/extension; preserved126statistics and deterministic prefix; untrusted calendar cannot close cap early |
| F07 × changed processing | New full transitive source graph and data pins; copied old normalizer/new dependency edits reject; source/config rechecked for append; no repinning from mutable evidence |

F03 is REGRESSION VERIFIED: original exact20+5coverage, deadline-only damage and December1/December29counterexample remain enforced. No2027calendar is invented. F05 is REGRESSION VERIFIED: scheduled/missed/attempted/eligible distinctions and inclusive slot accounting remain. F07 is REGRESSION VERIFIED: all bound source/data bytes and numerical-library versions are checked; copied-helper attacks reject. These findings were previously closed, not newly repaired.

Boundaries still requiring independent review: honest source authentication/rights are not established by a timestamp or file hash; numerical-library binary/admin compromise and power-loss/fsync durability are not certified by these Python fault injections. The old non-overlap-sensitivity and formal-inference-label ambiguities remain unresolved design-review questions; no favorable reinterpretation was introduced.
''')
    report('B4_9_5_TEST_AND_VALIDATION_REPORT.md', 'B4.9.5 — Full validation and archived failure reconciliation', f'''
| Executed run | Passed | Failed | Expected legacy failures | Ordinary skips |
| --- | ---: | ---: | ---: | ---: |
| Original residual reproduction | 0 | 5 | 0 | 0 |
| Published candidate6 focused | {focused['counts']['passed']} | 0 | 0 | 0 |
| Complete Python suite | {full['counts']['passed']} | {full['counts']['failed']} | {full['counts']['expected_failures']} | {full['counts']['ordinary_skips']} |
| C++ Release ctest | 5 | 0 | 0 | 0 |

The full Python suite is **NOT all green**. Five failures are unchanged B494 adversaries against sealed candidate5, whose defective source was deliberately preserved. Five are previous archival/account assertions: pre-B0 `.gitignore` differs due retained secret-ignore protection; four old runtime checkpoints differ only at `paper_trading/runtime/b0.sqlite3`, attributed to user-confirmed app use. All five causes are recomputed independently in `archived_failure_reconciliation.json`. No baseline was rebased, database restored or test removed. Seven strict expected failures continue to demonstrate legacy B491 defects. No unexpected failure, new-candidate failure or ordinary skip was found. `regression_receipt.json` lists every test and classifies these groups separately.

The run retained31dependency deprecation warnings: one Starlette/httpx TestClient warning and30hmmlearn/NumPy array-shape warnings from unchanged synthetic unit tests. No dependency was upgraded or warning suppressed. Full-suite elapsed time was367.33seconds; published-candidate focused elapsed time was93.34seconds.

Commands actually executed (logs retained):
```sh
.venv/bin/python -m pytest -q tests/test_safety_b495.py --junitxml=outputs/b4_9_5/v1/targeted_final.xml -o junit_family=xunit1
.venv/bin/python -m pytest -q --junitxml=outputs/b4_9_5/v1/python_full.xml -o junit_family=xunit1
ctest --test-dir hft_engine/build-release --output-on-failure
```

Frontend production/browser checks were not rerun: no UI/API/frontend source changed. No browser verification claim. Existing full tests exercise prior components with synthetic fixtures; no model-training experiment or real trading run was invoked. C++ results are actual preservation checks, not inferred from earlier phases.

Persistence recovery: preserve the exception operation_id and explicit `intent_persisted` state (true/false/unknown). Restore storage availability without editing events, then inspect the append-only chain and intent/result. A completed accepted result is read recovery, not duplicate business execution. A pending authorized attempt may retry identical unchanged inputs only while the original decision is still permissible; validation runs again. After opening, no prediction backfill is allowed. Explicit `resolve_failed_attempt(operation_id, reason)` records audit abandonment under current approval only, never a fabricated prediction/outcome. OFF/approval revocation prevents even this write: leave the attempt explicitly unresolved. No method here authorizes genuine candidate6 use; this procedure is for isolated tests and a separately reviewed future release.
''')
    report('B4_9_5_PRESERVATION_AND_LEDGER.md', 'B4.9.5 — Preservation and genuine ledger receipt', f'''
**{integrity['existing']['matched']}/{integrity['existing']['total']} protected prior files and {integrity['runtime']['matched']}/{integrity['runtime']['total']} runtime files hash-identical**, with unchanged runtime file set. Prior B491/B492/B493/B494 closed-file seals also match. Source archives, all earlier research, frozen models, tests, manifests, registrations, approvals and runtime accounts were preserved. `.env`stat metadata only was compared; its contents were not read or hashed by this work.

The genuine ledger was inspected with SQLite `mode=ro&immutable=1` and `query_only`, after checking absence of sidecars. The entire47-event chain recomputes, unchanged head `{integrity['genuine_ledger']['head']}`. Genuine predictions **0**, outcomes **0**, latest mode **OFF**. Runtime hashes before/after cover the account and genuine ledger; no deletion, restore, quote insertion or research event append was performed.

All revision4/5controls remain OFF/paused/null approvals/null first_signal, as does the new candidate6example. The original active pointer and scientific specification remain byte-identical within the prior-file checkpoint. Current account baseline is the previously acknowledged user state, not the obsolete pre-app hash. This observation does not make old failing assertions green. Full machine receipts are in `preservation_and_OFF_receipt.json` and `archived_failure_reconciliation.json`.
''')
    report('B4_9_5_CANDIDATE_BINDING_ASSESSMENT.md', 'B4.9.5 — Inactive candidate6 binding', f'''
**Requires a NEW immutable registration and separate approvals; none performed.** Candidate6is an additive unregistered proposal, not a replacement of the active registry or an experiment registration. Revision4remains UNAPPROVED; candidate5remains inactive/unregistered/unapproved.

| Revision | Canonical protocol hash | Processing hash |
| --- | --- | --- |
| 4 | `{binding['protocol_hashes']['4']}` | `{binding['processing_hashes']['4']}` |
| 5 | `{binding['protocol_hashes']['5']}` | `{binding['processing_hashes']['5']}` |
| 6 | `{binding['protocol_hashes']['6']}` | `{binding['processing_hashes']['6']}` |

Candidate6file-byte SHA-256 `{binding['candidate_file_sha256']}` is distinct from its canonical protocol hash. Its new processing binds {binding['code_pins']['total']} transitive local runtime source files and {binding['data_pins']['total']} immutable data products, plus Python/SQLite/NumPy/pandas/SciPy versions. The separately walked graph matches every pin. New runtime helpers change semantics of safe admission, audit events and exclusions, so no old processing hash or approval can be reused. Mutable source evidence remains per-attempt/per-event hash-bound, not silently promoted into code pins. The reporting module is excluded from runtime closure.

All ten scientific sections are value-identical across revisions4/5/6, including frozen Ridge features/model,40original identities,16secondary cohort,20-session labels plus5-session censor deadline,126/180thresholds,paired statistics andTop10definitions. Model file SHA `{binding['model']['file_sha256']}`, artifact hash `{binding['model']['artifact_hash']}` remain unchanged. No scoring fit or historical outcome experiment was run.

The candidate's `registered_at`field is inherited proposal schema metadata, not evidence of registration: status and `safety_candidate.registered/approved/activation` are explicitly inactive/false, and no registry was changed. Genuine writes remain forbidden by the candidate guard. A future registration must follow independent B4.9.6re-audit, resolution of design ambiguities and exact hash-scoped design approval; passive activation would require later distinct explicit authorization. This phase grants none.
''')
    report('B4_9_5_FINAL_ENGINEERING_VERDICT.md', 'B4.9.5 — Engineering complete; independent acceptance pending', f'''
| Finding | Engineering disposition |
| --- | --- |
{table}

All four targeted residuals have demonstrated fixes in the inactive candidate6path. This is the implementation author's verification, not independent safety acceptance. Focused tests: **{focused['counts']['passed']} passed,0failed**. Complete Python: **{full['counts']['passed']} passed,10failed,7expected legacy failures,0ordinary skips**. The10failures are five preserved candidate5audit counterexamples plus five independently reconciled old archival/account assertions; none is hidden or weakened. C++ Release: **5/5passed**. Prior protected files **{integrity['existing']['matched']}/{integrity['existing']['total']}**,runtime **{integrity['runtime']['matched']}/{integrity['runtime']['total']}** unchanged; genuine47-event head unchanged.

Remaining limitations: unknown-only dependencies or genuinely unassessed pending outcomes cannot be fabricated into matured/censored labels. The collection cap still stops new decisions while legitimate label resolution remains pending. Definitive invalidation resolves only as exclusion. Post-freeze corrections require separately versioned analysis and cannot mutate or reopen the primary sample. Current calendar authority does not cover invented2027sessions. Source authentication, storage power-loss behavior, binary/admin integrity and inherited scientific interpretation ambiguities are not certified by these bounded tests. No real prospective operation was validated or attempted.

**Safety acceptance: PENDING INDEPENDENT RE-AUDIT. Protocol approval: NOT GRANTED. Recorder: OFF and paused. Genuine predictions/outcomes: ZERO. Prospective operation: BLOCKED.** Revision6requires new registration and separate approvals; none occurred. No trade, broker operation, source acquisition, model fit or profitability evaluation was performed.

Next step: narrowly scoped **B4.9.6 independent adversarial re-audit**. Challenge stale review/cutoff/source/version races; known corrections mixed with unavailable or contradictory evidence; durable rejection under crash/storage/contention/OFF; invalidation at179/180/181and after freeze; all seven cross-finding invariants, import pins, retained science and current-vs-frozen evaluation consumers. The reviewer should construct independent fixtures rather than inherit the author's pass count. Stop after B4.9.5; no re-audit, registration, activation or subsequent phase has started.
''')


if __name__ == '__main__':
    publish()
