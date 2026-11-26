"""B496 audit-owned stdlib evidence checks; no candidate reporting imports.

No existing SQLite file is ever opened writable. New outputs are exclusive.
This is a separate verification method in the same assistant/workspace, not
an external human/model certification.
"""
import ast
import hashlib
import importlib.util
import importlib.metadata
import json
import platform
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
SCIENCE = ('question','population','robustness_cohort','model','eligibility','schedule','outcome','ranking','analysis','top10')


def read(path): return json.loads(Path(path).read_text())
def hash_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()
def canonical(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def new(name, value):
    with (OUT/name).open('x') as f: json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def check(files):
    wrong=[p for p,h in files.items() if not (ROOT/p).is_file() or hash_file(ROOT/p)!=h]
    return dict(total=len(files),matched=len(files)-len(wrong),mismatches=wrong)
def env_metadata():
    s=(ROOT/'.env').stat()
    return dict(mode=s.st_mode,size=s.st_size,mtime_ns=str(s.st_mtime_ns),inode=s.st_ino)
def ledger():
    path=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    assert not any(Path(str(path)+s).exists() for s in ['-wal','-shm','-journal'])
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.execute('PRAGMA query_only=ON');c.row_factory=sqlite3.Row
        rows=list(c.execute('SELECT * FROM events ORDER BY seq'))
    head='0'*64;types={};mode=None
    for i,row in enumerate(rows,1):
        d=dict(row);p=json.loads(d['payload'])
        body={k:d[k] for k in ['seq','event_key','kind','created_at']};body.update(payload=p,previous_hash=head)
        assert d['seq']==i and d['previous_hash']==head and canonical(body)==d['record_hash']
        head=d['record_hash'];types[d['kind']]=types.get(d['kind'],0)+1
        if d['kind']=='MODE':mode=p
    return dict(events=len(rows),head=head,types=types,chain_valid=True,latest_mode=mode,
        predictions=sum(n for k,n in types.items() if k in ['PREDICTION','B491_PREDICTION','SCORE']),
        outcomes=sum(n for k,n in types.items() if k in ['OUTCOME','B491_OUTCOME']))


def graph():
    pending=['research.safety_b495.'+m for m in ['binding','adapter','finality','dependencies','lifecycle','commit','operations','evaluation']]
    seen=set();files=set()
    while pending:
        name=pending.pop()
        if name in seen:continue
        seen.add(name);base=ROOT.joinpath(*name.split('.'))
        f=base/'__init__.py' if (base/'__init__.py').is_file() else base.with_suffix('.py')
        if not f.is_file():continue
        files.add(str(f.relative_to(ROOT)));package=name if f.name=='__init__.py' else name.rsplit('.',1)[0]
        pending.extend('.'.join(name.split('.')[:i]) for i in range(1,len(name.split('.'))))
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node,ast.Import):pending.extend(a.name for a in node.names)
            if isinstance(node,ast.ImportFrom):
                mod=importlib.util.resolve_name('.'*node.level+(node.module or ''),package) if node.level else node.module
                if mod:pending.extend([mod]+[mod+'.'+a.name for a in node.names if a.name!='*'])
    return files


def binding():
    files={'4':'outputs/b4_9_1/v1/proposed_protocol_revision4.json','5':'outputs/b4_9_3/v1/candidate_protocol_revision5.json','6':'outputs/b4_9_5/v1/candidate_protocol_revision6.json'}
    p={k:read(ROOT/v) for k,v in files.items()}
    configs={k:read(ROOT/v) for k,v in {'4':'outputs/b4_9_1/v1/recorder_OFF_revision4.json','5':'outputs/b4_9_3/v1/candidate_recorder_OFF.json','6':'outputs/b4_9_5/v1/candidate_recorder_OFF.json'}.items()}
    for k,c in configs.items():
        assert c['mode']=='OFF' and c['paused'] and all(c.get(n) is None for n in ['design_approval','passive_approval','review_ack','first_signal'])
        assert hash_file(c['protocol_file'])==c['protocol_sha256'] and canonical(p[k])==c['protocol_hash']
    science={k:p['4'][k]==p['5'][k]==p['6'][k] for k in SCIENCE}
    assert all(science.values()) and p['6']['recorder']==p['5']['recorder']
    assert not any(p['6']['safety_candidate'][k] for k in ['registered','approved','activation'])
    pins=p['6']['processing']['code_hashes'];g=graph()
    assert set(pins)==g
    code,data=check(pins),check(p['6']['processing']['data_hashes'])
    assert not code['mismatches'] and not data['mismatches']
    assert hash_file(p['6']['model']['file'])==p['6']['model']['file_sha256']
    versions=dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,
        **{n:importlib.metadata.version(n) for n in ['numpy','pandas','scipy']})
    assert versions==p['6']['processing']['library_versions']
    matrix=read(ROOT/'outputs/b4_8/provenance_closure_v3/forty_stock_evidence_matrix.json')
    pop=[dict(symbol=r['symbol'],isin=r['isin'],instrument_key='NSE_EQ|'+r['isin']) for r in matrix]
    cohort=[r['symbol'] for r in read(ROOT/'outputs/b4_8/provenance_closure_v3/sixteen_stock_evidence_matrix.json')]
    assert p['6']['population']==pop and len(pop)==40 and len(cohort)==16 and p['6']['robustness_cohort']==cohort
    spec=read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    model=read(p['6']['model']['file'])
    assert canonical(spec['artifact'])==spec['artifact_hash']==p['6']['model']['artifact_hash']
    assert all(spec['artifact'][k]==v for k,v in model.items())
    assert set(spec['artifact'])-set(model)=={'indicator_indices'} and spec['artifact']['indicator_indices']==[]
    assert p['6']['model']['features']==spec['feature_names']
    registry=read(ROOT/'outputs/b4_9_1/v1/active_registry.json')
    old_registration=read(ROOT/'outputs/b4_9/v1/active_registration.json')
    assert registry['approval'] is registry['activation'] is False
    assert old_registration['operator_design_approval'] is old_registration['activation_approval'] is False
    return dict(protocol_hashes={k:canonical(v) for k,v in p.items()},processing_hashes={k:canonical(v['processing']) for k,v in p.items()},
        candidate6_file_hash=hash_file(ROOT/files['6']),science=science,code=code,data=data,graph=sorted(g),
        model=p['6']['model'],configs=configs,registered=False,approved=False,library_versions=versions,
        original40_and_secondary16_match_prior_matrices=True,original_frozen_model_universe_count=len(spec['universe']),
        current_proposed_registry=registry,preserved_registered_parent=old_registration)


def baseline():
    old=read(ROOT/'outputs/b4_9_5/v1/before.json');sealed=read(ROOT/'outputs/b4_9_5/v1/completion_receipt.json')
    files=dict(old['files']);files.update(sealed['sha256'])
    path='outputs/b4_9_5/v1/completion_receipt.json';files[path]=hash_file(ROOT/path)
    assert not check(files)['mismatches'] and not check(old['runtime'])['mismatches']
    state=ledger();assert state['events']==47 and state['predictions']==state['outcomes']==0 and state['latest_mode']['mode']=='OFF'
    b=dict(schema_version='B496_BASELINE_V1',recorded_at=datetime.now(timezone.utc).isoformat(),files=files,
        runtime=old['runtime'],env_metadata=env_metadata(),env_contents_not_read_or_hashed=True,ledger=state,binding=binding())
    new('audit_before.json',b)
    print(json.dumps(dict(protected=len(files),runtime=len(old['runtime']),ledger=state,code_pins=b['binding']['code']['total'])))


def preserved():
    b=read(OUT/'audit_before.json')
    current=ledger()
    result=dict(existing=check(b['files']),runtime=check(b['runtime']),ledger=current,
        ledger_unchanged=current==b['ledger'],env_metadata_unchanged=env_metadata()==b['env_metadata'],
        env_contents_not_read_or_hashed=True,runtime_file_set_unchanged=set(b['runtime'])=={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()})
    result['seals']={tag:check(read(ROOT/path)['sha256']) for tag,path in [
        ('B491','outputs/b4_9_1/v1/completion_receipt.json'),('B492','outputs/b4_9_2/v1/completion_receipt.json'),
        ('B493','outputs/b4_9_3/v1/completion_receipt.json'),('B494','outputs/b4_9_4/v1/completion_receipt.json'),('B495','outputs/b4_9_5/v1/completion_receipt.json')]}
    assert not result['existing']['mismatches'] and not result['runtime']['mismatches']
    assert result['ledger_unchanged'] and result['env_metadata_unchanged'] and result['runtime_file_set_unchanged']
    assert all(not v['mismatches'] for v in result['seals'].values())
    return result


def results(name):
    counts=dict(passed=0,failed=0,xfail=0,skipped=0);cases=[]
    for c in ET.parse(OUT/name).iter('testcase'):
        f,e,s=c.find('failure'),c.find('error'),c.find('skipped')
        state='failed' if f is not None or e is not None else 'xfail' if s is not None and s.get('type')=='pytest.xfail' else 'skipped' if s is not None else 'passed'
        counts[state]+=1;props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        message=f if f is not None else e
        cases.append(dict(id=c.get('classname')+'::'+c.get('name'),status=state,
            witness=json.loads(props['audit_witness']) if 'audit_witness' in props else None,
            failure=message.get('message') if message is not None else None))
    return dict(counts=counts,cases=cases,xml=name)


def archive_review():
    old=read(ROOT/'outputs/b0/v1/protected_before.json');pre=check(old['files'])
    assert pre['mismatches']==['.gitignore']
    checks=[]
    for path in ['outputs/b4_8/manual_intake_v2/before.json','outputs/b4_8/provenance_closure_v3/before.json',
                 'outputs/b4_9/v1/before.json','outputs/b4_9_1/v1/before.json']:
        d=read(ROOT/path);a,b=check(d['files']),check(d['runtime'])
        assert not a['mismatches'] and b['mismatches']==['paper_trading/runtime/b0.sqlite3']
        checks.append(dict(baseline=path,protected=a,runtime=b))
    attribution=read(ROOT/'outputs/b4_9_1/v1/concurrent_operator_activity.json')
    current=hash_file(ROOT/'paper_trading/runtime/b0.sqlite3');assert current==attribution['observed_sha256']
    return dict(pre_B0=pre,original_gitignore_hash=old['files']['.gitignore'],current_gitignore_hash=hash_file(ROOT/'.gitignore'),
        four_runtime_assertions=checks,current_account_hash=current,user_confirmation=attribution['user_confirmation'],
        account_expected_old_hash=attribution['original_checkpoint_sha256'],baseline_rebased=False,account_restored=False)


def report(name,title,text):
    # Space prose around numbers,leaving literal paths/hashes/commands intact.
    lines=[];fenced=False
    for line in text.strip().splitlines():
        if line.startswith('```'):fenced=not fenced
        if not fenced and not line.startswith('```'):
            parts=line.split('`')
            for i in range(0,len(parts),2):
                parts[i]=re.sub(r'(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])',' ',parts[i])
                parts[i]=re.sub(r'([,;])(?=\S)',r'\1 ',parts[i])
            line='`'.join(parts)
        lines.append(line)
    with (OUT/name).open('x') as f:f.write('# '+title+'\n\n'+'\n'.join(lines)+'\n')


def publish():
    suites={key:results(name) for key,name in [
        ('candidate5_original','candidate5_original.xml'),('independent_final','adversarial_verified.xml'),
        ('repeat','counterexample_verified.xml'),('author_regression','author_regression.xml'),
        ('legacy_unmarked','legacy_unmarked.xml'),('namespace_race','namespace_race.xml'),
        ('attempt1','adversarial_attempt1.xml'),('attempt2','adversarial.xml'),('pre_control_independent','adversarial_final.xml'),
        ('replay_verified','replay_verified.xml'),('pre_control_full','python_full.xml'),('full','python_full_verified.xml')]}
    assert suites['candidate5_original']['counts']['failed']==5
    independent=suites['independent_final'];repeat=suites['repeat'];full=suites['full'];author=suites['author_regression']
    assert independent['counts']==dict(passed=37,failed=6,xfail=0,skipped=0)
    assert suites['replay_verified']['counts']==dict(passed=7,failed=0,xfail=0,skipped=0)
    assert repeat['counts']==dict(passed=1,failed=6,xfail=0,skipped=0)
    assert author['counts']==dict(passed=115,failed=0,xfail=7,skipped=0)
    assert suites['legacy_unmarked']['counts']==dict(passed=0,failed=7,xfail=0,skipped=0)
    originals=[c for c in independent['cases'] if '::test_original_F' in c['id']]
    assert len(originals)==5 and all(c['status']=='passed' for c in originals)
    assert all('CANDIDATE_BINDING_MISMATCH' not in (c['failure'] or '') for c in independent['cases'])
    names={'test_every_pre_b0_file_preserved','test_real_intake_no_silent_inference_or_protected_rewrite',
           'test_real_source_dry_run_and_global_preservation','test_preservation_and_genuine_recorder_off',
           'test_no_source_review_or_preview_mutated_prior_seals_or_accounts'}
    failed=[c for c in full['cases'] if c['status']=='failed']
    legacy5=[c for c in failed if c['id'].startswith('tests.test_adversarial_b494::')]
    archival5=[c for c in failed if c['id'].split('::')[-1] in names]
    current=[c for c in failed if c['id'].startswith('tests.test_adversarial_b496::')]
    other=[c for c in failed if c not in legacy5+archival5+current]
    assert len(legacy5)==len(archival5)==5
    assert full['counts']['xfail']==7 and full['counts']['skipped']==0
    assert {c['id'] for c in independent['cases'] if c['status']=='failed'}<={c['id'] for c in current}
    previous=results(str(ROOT/'outputs/b4_9_5/v1/python_full.xml'))
    assert previous['counts']==dict(passed=1148,failed=10,xfail=7,skipped=0)
    cpp=(OUT/'cpp_release.log').read_text();assert '5/5 Test #5:' in cpp and '100% tests passed' in cpp
    integrity=preserved();bound=binding();archival=archive_review()
    new('preservation_and_OFF_receipt.json',integrity);new('protocol_and_binding_review.json',bound)
    new('archived_failure_reconciliation.json',archival)
    new('regression_receipt.json',dict(suites=suites,prior_B495_full_claim_recomputed=previous['counts'],
        full_groups=dict(preserved_candidate5_failures=legacy5,archival_account_failures=archival5,
            genuine_candidate6_audit_failures=current,additional_unclassified_failures=other),
        cpp=dict(passed=5,failed=0),frontend_browser='NOT_RERUN_NO_PRODUCTION_OR_UI_CHANGE',
        initial_harness_error='Attempt1 original F06 restart used alias candidate5;only new alias routing corrected;trace retained',
        final_replay_control='Original endpoint helper explicitly uses independent source generator;positive control proves40valid labels,no pre-existing invalidation,and VERIFIED_NO_RELEVANT_CHANGE;all five exact original adversaries pass',
        retained_pre_control_reports='drafts/prior_harness_review:unsealed drafts retained and marked NOT_FINAL;full final verification rerun after generator alignment',
        spontaneous_concurrency_failure='Attempt2 duplicate-attempt probe hit namespace initialization TypeError;deterministic new probe reproduces'))
    issues=[
        dict(id='B496-N01',severity='HIGH',findings=['F01'],title='Composite finality omits late consumed history observations',
            cases=['test_F01_review_must_follow_all_consumed_observations[prediction]','test_F01_review_must_follow_all_consumed_observations[outcome]'],
            code=['research/safety_b495/finality.py:10','research/monthly_b491/ingress.py:93','research/safety_b495/adapter.py:142'],
            observed='Early cutoff receipts16:50:07 and review16:51;consumed history receipts17:10:07;candidate6 accepts prediction and outcome',
            consequence='The source hash proof covers files whose relevant receipt availability was not causally checked against the composite endorsement',
            boundary='No invented TTL or required freshness for static identity claims;this challenges current composite finality and later consumed provider history;no genuine incorrect price is alleged'),
        dict(id='B496-N02',severity='HIGH',findings=['F02'],title='Mixed valid/unsupported actions plus a same-symbol gap erase a known correction',
            cases=['test_F02_positive_action_not_erased_by_other_unsupported_action_and_gap[0]'],
            code=['research/safety_b495/dependencies.py:25','research/safety_b495/dependencies.py:37','research/safety_b495/adapter.py:177'],
            observed='Source-bound historical Dividend plus unresolved action and missing raw receipts yields changed=false,known={},no invalidation;later clean review restores matched_months from0to1',
            consequence='Valid positive correction is gated by all events being supported,then the action-mask fallback is suppressed by incompleteness;known history is lost',
            boundary='Raw files remain unchanged;the other-symbol-gap contrast invalidates correctly. Unsupported structural action is not itself used as valid evidence'),
        dict(id='B496-N03',severity='MEDIUM',findings=['F01','F02'],title='Batch response cache returns accepted metrics after durable invalidation',
            cases=['test_F01_F02_batch_retry_does_not_represent_invalidated_metrics_as_current'],
            code=['research/safety_b495/adapter.py:96','research/safety_b495/adapter.py:122','research/safety_b495/adapter.py:258','research/safety_b495/operations.py:69'],
            observed='mature_due retry returns cached B491_OUTCOME with non-null40-name metrics after a persisted basis invalidation',
            consequence='Batch SUCCESS response lacks receipt_hash,so invalidation/current-dependency checks are skipped',
            boundary='evaluate correctly suppresses these metrics and no second outcome is appended;the defect is stale/unmarked batch output,not mutation of the old historical event or an executed trade'),
        dict(id='B496-N04',severity='LOW',findings=['F04'],title='Lost intent acknowledgement is falsely reported as intent absent',
            cases=['test_F04_intent_ack_loss_must_not_claim_intent_absent'],code=['research/safety_b495/adapter.py:114'],
            observed='Intent transaction commits;response loss raises PersistenceUnresolved(intent_persisted=false),but the matching operation_id is present',
            consequence='Recovery metadata claims absence where commit result is ambiguous or already durable',
            boundary='Exception remains explicitly unresolved and does not claim business success;this is inaccurate persistence attribution,not lost ledger data'),
        dict(id='B496-N05',severity='MEDIUM',findings=['F04'],title='Concurrent namespace initialization leaks an unattributed bare TypeError',
            cases=['test_F04_namespace_initialization_race_is_explicitly_unresolved'],
            code=['research/prospective_b45/ledger.py:24','research/prospective_b45/ledger.py:42','research/safety_b495/adapter.py:73','research/safety_b495/adapter.py:114'],
            observed='A second authorized scratch attempt passes its initial empty-ledger read,then reads between schema creation and namespace INSERT;TypeError escapes initial intent write',
            consequence='No attributed reader intent/rejection and no explicit PersistenceUnresolved state for this unavailable initialization window',
            boundary='Deterministic barriers pause actual scratch initialization only;writer completes and one prediction persists safely. No false scientific event,real account alteration or real-recorder call is alleged'),
    ]
    for issue in issues:
        issue['evidence']=[c for c in independent['cases'] if c['id'].split('::')[-1] in issue['cases']]
        assert issue['evidence'] and all(c['status']=='failed' for c in issue['evidence'])
    new('new_findings.json',issues)
    rows=[('F01','HIGH','PARTIALLY CLOSED','Original stale endpoint rejected;late history and cached batch gaps remain'),
          ('F02','HIGH','PARTIALLY CLOSED','Simple mixed-gap original fixed;heterogeneous action evidence still loses known corrections'),
          ('F03','HIGH','CLOSED','20+5calendar dependencies and missing January/special-session damage reject'),
          ('F04','MEDIUM','PARTIALLY CLOSED','Ordinary durable failures/restarts pass;intent metadata and namespace race remain'),
          ('F05','MEDIUM','CLOSED','Inclusive180slots with missed/invalid decisions retained'),
          ('F06','MEDIUM','CLOSED','Definitive exclusions,atomic retry,first126prefix and immutable post-freeze handling pass'),
          ('F07','MEDIUM','CLOSED','84-file closure,10data products,versions and copied tampering checks pass')]
    matrix=[dict(finding=f,severity=s,verdict=v,reason=r,issues=[i['id'] for i in issues if f in i['findings']],
        cases=[c for c in independent['cases'] if f in c['id']],remaining_uncertainty='Bounded synthetic paths;not actual source authenticity,power-loss durability,binary/admin attestation or long-term deployment') for f,s,v,r in rows]
    new('seven_finding_closure_matrix.json',matrix)
    final=dict(schema_version='B496_SAFETY_ACCEPTANCE_V1',verdict='FAIL',findings={r['finding']:r['verdict'] for r in matrix},
        new_issues=len(issues),new_failed_cases=6,protocol_approval='NOT_GRANTED',revision4='UNAPPROVED_UNCHANGED',
        revision5='PRESERVED_INACTIVE_PARENT_CANDIDATE',revision6='UNREGISTERED_UNAPPROVED_INACTIVE',recorder='OFF',paused=True,
        genuine_predictions=0,genuine_outcomes=0,November2_operation='BLOCKED',repairs_performed=False,
        independent_counts=independent['counts'],full_python_counts=full['counts'],additional_unclassified_failures=other)
    new('final_safety_verdict.json',final)
    table='\n'.join(f'| {f} | {s} | {v} | {r} |' for f,s,v,r in rows)
    report('B4_9_6_METHOD_AND_BASELINE.md','B4.9.6 — Methodology, baseline and threat model',f'''
This is fresh adversarial verification, not acceptance inherited from56author tests. The auditor used a separate fixture generator, assertions, stdlib file/chain checks and import-graph traversal. It is performed in the same assistant/workspace context as prior implementation, not by an external human, separately called model or public certifier. No claim of organizational independence or a new human identity. The factual audit rests on reproducible counterexamples.

Before tests: independently recomputed5478protected prior files and130runtime hashes, candidate6canonical/byte hashes, all real OFF controls, the original model and47-event genuine chain. The checkpoint is `audit_before.json`;no Git cleanliness is claimed. Applicable ancestor/repository AGENTS.md search found none. Authoritative B49protocol/approval documents and B491–B495audit/remediation reports were read. Only this new audit directory and `tests/test_adversarial_b496.py` are added;no candidate source or old test/report is patched.

Threats: causal receipt/finality ordering, partial and contradictory action evidence, permanent correction knowledge, API caches versus append-only history, commit/lost-ACK/process boundaries, concurrent first-write namespace state, exact calendar dependencies, scheduled slots and deterministic terminal inference, and source/dependency tampering. Tests use40original identifiers with an independently constructed smooth synthetic price function, not authentic NSE prices. Every Ledger.connect is fused to the current pytest scratch directory. Fresh-process recovery scripts install their own path fuse before constructing QA recorders. No real-mode recorder is instantiated or invoked. Real SQLite inspection is exclusively immutable read-only/query_only with sidecar checks.

Not certified: source download authenticity/rights or honest human review from hashes;privileged administrator/memory or library binary integrity;power-loss/fsync behavior;actual multi-year calendars/deployment. Equal review/source instants are tested according to the implemented non-strict causal bound, not silently changed into a new strict-before/TTL policy. Static identity evidence is distinct from the current composite finality endorsement.

Audit-checker correction before publication: the original model JSON and runtime artifact are distinct hash domains. The runtime projection adds the already-frozen empty `indicator_indices`list. An initial checker assumption that their canonical hashes must be identical failed;the corrected check independently verifies every original JSON field unchanged,the exact extra empty field,and the complete runtime artifact hash. No model or frozen artifact was edited to make this check pass.
''')
    report('B4_9_6_SEVEN_FINDING_CLOSURE_MATRIX.md','B4.9.6 — Independent seven-finding closure matrix',f'''
| Finding | Original severity | Audit disposition | Evidence summary |
| --- | --- | --- | --- |
{table}

CLOSED is bounded implementation closure, not registration, design approval, source qualification or activation. All five original B494failing cases fail again against preserved candidate5and pass unchanged assertions through candidate6with the independent generator. New failures reopen the broader F01/F02/F04closure claims. No apparent candidate6failure is classified as legacy. Case IDs, test-emitted witnesses and exact source references are in `seven_finding_closure_matrix.json`, `new_findings.json` and final XML/logs.

The F06original invalidated/no-outcome case now freezes an explicit exclusion without an invented outcome. Additional audit probes cover179/180/181,empty interrupted freezes,real scratch post-freeze correction and a synthetic126-event stopping prefix. F03rejects unsupported December/January coverage instead of inventing2027sessions;F05keeps missed opportunities and invalid decisions in lifetime accounting;F07detects new and transitive copied-source changes. None of these successes compensates for the material open counterexamples.
''')
    report('B4_9_6_ADVERSARIAL_RESULTS.md','B4.9.6 — Actual adversarial executions',f'''
| Run | Passed | Failed | Expected failures | Ordinary skips |
| --- | ---: | ---: | ---: | ---: |
| Preserved candidate5original residuals | 0 | 5 | 0 | 0 |
| Initial attempt1,including routing error | 31 | 6 | 0 | 0 |
| Attempt2,including spontaneous race | 35 | 6 | 0 | 0 |
| Preliminary suite before added replay control | 36 | 6 | 0 | 0 |
| Preliminary full before added replay control | 1184 | 16 | 7 | 0 |
| Final independent candidate6suite | 37 | 6 | 0 | 0 |
| Original replays + positive control + stopping-prefix probe | 7 | 0 | 0 | 0 |
| Counterexample repeat including positive contrast | 1 | 6 | 0 | 0 |
| Isolated deterministic namespace race | 0 | 1 | 0 | 0 |
| Existing candidate6+candidate5author regression | 115 | 0 | 7 | 0 |
| Legacy markers disabled | 0 | 7 | 0 | 0 |
| Complete repository Python | {full['counts']['passed']} | {full['counts']['failed']} | {full['counts']['xfail']} | {full['counts']['skipped']} |
| C++ Release | 5 | 0 | 0 | 0 |

These runs are separate evidence, not pooled unique pass counts. All six final failures repeated in fresh temporary fixtures. They are ordinary unmarked assertions, not expected-failure annotations. Full traces and witnesses are retained. Candidate6routing is proven by the concrete class module, prediction revision6and processing bindings;old56tests were also source-reviewed and rerun in the115-test author group.

Harness transparency: first attempt had31passes/6failures,including an F06replay restart incorrectly using candidate5. Only the new audit alias was corrected to candidate6;the original assertion and old file were untouched. Second attempt had35passes/6failures: the five planned new counterexamples plus a spontaneously observed namespace initialization race. A preliminary42-case suite added a deterministic race probe and had36passes/6failures;the ordinary concurrent probe happened to pass there. Earlier traces remain,including the race;no claim that its spontaneous schedule is deterministic.

Before sealing,the auditor noticed that the original replay endpoint helper still used its old price formula while the new starting fixture used the independent formula. This could trivially satisfy some original rejection assertions through unrelated raw-price invalidation. The new alias now routes its source helper to the same independent generator,and an additional positive control proves40accepted labels with VERIFIED_NO_RELEVANT_CHANGE and no earlier invalidation before the original adversaries. All five exact original assertions pass after that correction. The final43-case suite and complete repository regression were rerun. Earlier unsealed reporting drafts are retained under `drafts/prior_harness_review/`and explicitly NOT_FINAL;no prior-phase sealed report was rewritten. The six novel counterexamples use consistent audit-owned helpers throughout and were repeated again after alignment.

Reproduce with new destinations,never overwrite this occupied version:
```sh
.venv/bin/python -m pytest -q tests/test_adversarial_b496.py -o junit_family=xunit1
.venv/bin/python -m pytest -q tests/test_safety_b495.py tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
```
The first,third and full commands deliberately expose defects and are not green acceptance commands. No production fix is authorized or performed here. Frontend/browser checks were not rerun because no UI/API/engine implementation changed;C++preservation checks did execute.
''')
    descriptions='\n\n'.join('## '+i['id']+' — '+i['severity']+': '+i['title']+'\n\nObserved: '+i['observed']+'.\n\nCause/effect: '+i['consequence']+'.\n\nCode: '+', '.join('`'+s+'`' for s in i['code'])+'.\n\nScope/uncertainty: '+i['boundary']+'.' for i in issues)
    report('B4_9_6_CROSS_FINDING_AND_NEW_DEFECTS.md','B4.9.6 — Counterexamples and cross-component interactions',descriptions+'''

## Interaction assessment

F01×F02: hashing all sources does not causally validate every consumed receipt;batch response caching can also bypass the current invalidation checks applied to direct outcome retries. F02×F06: the terminal helper correctly excludes durably invalidated predictions,but an upstream failure to record known facts cannot be repaired by correct downstream exclusion logic. No separate terminal mutation defect was reproduced. F04×F05: durable ordinary rejections preserve attempted-slot accounting,but a bare exception during namespace initialization has neither an attributed reader intent nor explicit unresolved receipt. F04×F06: interrupted terminal INSERT rolls back and retries to one frozen snapshot;post-terminal corrections retain that snapshot. F03×F01: complete20+5coverage rejects missing January and damaged special-session mechanisms;valid calendars do not fix the missing late-history causal check. F07pins exactly the flawed current bytes: correct dependency integrity does not prove correct logic.

Required direction for separately authorized remediation:review the exact scope/availability of all consumed source endorsements;preserve valid positive facts independently of unrelated unsupported action entries;make cached batch responses explicitly historical or revalidate current dependency state;represent uncertain intent commits truthfully;classify the namespace initialization window without silent history or bare exceptions. These are corrective recommendations,not changes implemented by this audit.
''')
    report('B4_9_6_FULL_TEST_RECONCILIATION.md','B4.9.6 — Full-suite failure classification',f'''
The B495archived XML was independently parsed:1148passed,10failed,7strict expected failures,0ordinary skips. Fresh full Python: **{full['counts']['passed']} passed,{full['counts']['failed']} failed,{full['counts']['xfail']} expected failures,{full['counts']['skipped']} ordinary skips**. It is not all green.

- Five failures execute preserved candidate5B494tests. Their fixture reads revision5and imports `research.safety_b493.adapter`;the original five counterexamples were also rerun separately and failed as expected. They do not excuse any candidate6failure.
- Five failures are the old archival/account assertions. Independent stdlib hashes show only`.gitignore`for the pre-B0checkpoint,and only`paper_trading/runtime/b0.sqlite3`for each of the other four checkpoints. Current account hash `{archival['current_account_hash']}` matches the retained user-confirmed app activity receipt. The user account was not restored and secret-ignore protections/tests were not changed. Every corresponding old protected-research comparison matches.
- **{len(current)} failures genuinely execute candidate6in the new audit suite**. They are material audit findings,not archival or expected legacy failures. `regression_receipt.json/full_groups` lists them separately.
- Additional failures outside those groups: **{len(other)}**. Their exact IDs are retained even if empty;no unclassified failure is silently called legacy.
- Seven strict legacy xfails execute B491,not candidate6. Disabling the marks produced seven actual failures with the expected violated assertions/absent field. Their import paths and complete traces are preserved;no new failure was hidden behind those marks.

The existing author group115passes comprises56candidate6tests and59candidate5tests,with7legacyxfails. It does not imply the new independent cases pass. Existing warning traces remain in full logs;no dependency upgrade or warning suppression was performed. Browser/frontend checks are not claimed. C++Release5/5executed. New source/evidence manipulations stayed in scratch files;full legacy tests use existing isolated unit fixtures,not real strategy backtests or fresh historical research.
''')
    report('B4_9_6_SCIENCE_AND_BINDING_REVIEW.md','B4.9.6 — Frozen science and proposed binding',f'''
All ten scientific sections are value-identical across revisions4,5and6. The exact40identities/order match the preserved B48forty-stock matrix;the predefined16secondary names match its separate matrix. Eligibility remains dynamic all-qualified,minimum15names and126valid returns from190closes/189return slots. Original frozen36-model historical universe is retained separately;the40-member prospective design is the already documented amendment,not a retroactive rewrite of the model's historical universe.

Model file hash `{bound['model']['file_sha256']}` and canonical artifact `{bound['model']['artifact_hash']}` match the actual original JSON and frozen manifest;features match exactly. Monthly first-exchange-session/previous-close decision,20exchange-session outcome plus5-session censor deadline,matched Spearman Ridge-minus-momentum IC,9%each Top10plus10%cash,126/180stopping and fixed HAC2/block3methods are retained. This is written/source conformance,not complete safe implementation or certified financial performance. No genuine inference or original model fit was executed.

| Revision | Canonical protocol hash | Canonical processing hash |
| --- | --- | --- |
| 4 | `{bound['protocol_hashes']['4']}` | `{bound['processing_hashes']['4']}` |
| 5 | `{bound['protocol_hashes']['5']}` | `{bound['processing_hashes']['5']}` |
| 6 | `{bound['protocol_hashes']['6']}` | `{bound['processing_hashes']['6']}` |

Candidate6byte SHA `{bound['candidate6_file_hash']}` is distinct from the canonical hash. Independently walked runtime graph:84local files,exactly the candidate pins;all84code and10data byte hashes match. Python/SQLite/NumPy/pandas/SciPy versions also match. Copied edits in finality,commit,operations and transitive normalization reject;missing pins and library-version changes reject. Cached graph structure does not cache byte verification. Binary/admin/memory integrity remains outside this boundary.

Actual candidate6processing entry is `research/safety_b495/adapter.py::SafetyRecorder`,not an active CLI/registry replacement. It subclasses the preserved candidate5safety layer and B491monthly base intentionally to reuse frozen arithmetic and approval semantics. Settings,preflight,operational attempts,commit guards,maturation and evaluation route through the new overrides. The independent positive control records concrete class module `research.safety_b495.adapter`and prediction revision6;the shared-generator replay control also verifies40accepted labels and no preceding correction. The advertised56B495tests import that same class and route their isolated audit alias to it. In contrast,the original on-disk B494fixture reads candidate5and the seven legacy xfails instantiate B491. Inherited helpers do not make an observed new-override failure a legacy failure. No real recorder was called to demonstrate this routing.

Actual proposed registry still points to revision4with approval=false and activation=false;the separate older registered parent is revision2without operator approvals. Candidate6has no registration/approval record. Its `registered_at`proposal field and proposed parent supersession hash do not constitute registration. Candidate5is preserved as the inactive parent. No active pointer was replaced. Any repair requires separately authorized code work,new immutable binding/registration and re-audit before separate design and later passive approvals. This failed audit grants none. Existing non-overlap-sensitivity selection and generic formal-inference-label interpretation still require design clarification before approval;no outcome-driven reinterpretation was chosen.
''')
    report('B4_9_6_PRESERVATION_LEDGER_AND_OFF.md','B4.9.6 — Independently recomputed preservation',f'''
After all tests,**{integrity['existing']['matched']}/{integrity['existing']['total']} prior files** and **{integrity['runtime']['matched']}/{integrity['runtime']['total']} runtime files** match the audit's own before hashes,with unchanged runtime file set. Prior B491/B492/B493/B494/B495completion seals all reverify. Candidate implementation,old tests/reports/seals,registrations,models,archives,accounts and all protected research remain unchanged. `.env`stat metadata is unchanged;contents were not read or hashed by the auditor. All real control files are independently read and still OFF/paused with absent approvals,review acknowledgment and first_signal.

Real genuine ledger: **47events**,independently recomputed chain/head `{integrity['ledger']['head']}`,zero predictions and outcomes,latest mode OFF. Read method:SQLite immutable `mode=ro`and query_only,with no journal/WAL/SHM sidecars. No real recorder call,real source acquisition,broker/trading operation,registration or approval was performed. Scratch QA ledgers are separate DRY_RUNnamespaces guarded by path fuses;they are not genuine evidence. The full account and ledger hashes before/after verify preservation,not a claim of a clean Git working tree.

Machine receipts: `audit_before.json`, `preservation_and_OFF_receipt.json`, `protocol_and_binding_review.json`, `archived_failure_reconciliation.json`. This final observation does not rewrite old account checkpoints or earlier failed acceptance decisions. The audit completion seal binds only closed new audit files and the new test source;it excludes its own receipt and is separately verified after publication.
''')
    report('B4_9_6_FINAL_SAFETY_ACCEPTANCE_VERDICT.md','B4.9.6 — Independent safety acceptance: FAIL',f'''
**FAIL.** New candidate6counterexamples prevent complete safety acceptance. The five original B494residual cases are repaired in their original forms,but five residual/new issues are demonstrated by six ordinary failing cases,all repeated. Two HIGH issues affect causal source endorsement and permanent correction knowledge;one MEDIUM batch-cache issue returns stale accepted metrics;one LOW intent metadata issue and one MEDIUM initialization race compromise recovery attribution. No production repair was performed.

| Finding | Original severity | Audit disposition | Reason |
| --- | --- | --- | --- |
{table}

Executed independent suite:**37passed/6failed**;original replays plus positive control and stopping-prefix probe:**7passed**;repeat:**1passed/6failed**;author regression:**115passed/7expected legacy failures**;legacy marks disabled:**7actual failures**;fresh full Python:**{full['counts']['passed']}passed/{full['counts']['failed']}failed/{full['counts']['xfail']}expected failures/0ordinary skips**;C++Release:**5/5passed**. The full failures are explicitly separated into old candidate5,old account/archive,and genuine candidate6groups;no apparent candidate6failure is excused as legacy. Original5counterexamples against candidate5also failed again. No browser verification is claimed.

Preservation:**{integrity['existing']['matched']}/{integrity['existing']['total']}prior files,{integrity['runtime']['matched']}/{integrity['runtime']['total']}runtime files unchanged**,all prior seals verified;genuine ledger47events with unchanged head and0predictions/0outcomes. No model,data,account,registered record or protected report was changed.

**Candidate6remains UNREGISTERED,UNAPPROVED and INACTIVE. Revision4remains unapproved. Recorder remains OFF and paused. Genuine prediction/outcome counts remain ZERO. Trading is not authorized. November2prospective operation remains BLOCKED.** No registration,approval or activation follows from any CLOSEDrow. Safe next work requires separately authorized narrow remediation of B496-N01–N05,new processing binding if source changes,and another independent re-audit. Also retain fresh-source/calendar/design prerequisites and existing scientific ambiguities. Stop after B4.9.6;do not repair or activate automatically.
''')


def seal():
    preserved();binding();final=read(OUT/'final_safety_verdict.json');assert final['verdict']=='FAIL'
    files=[f for f in OUT.rglob('*') if f.is_file() and '__pycache__' not in f.parts]
    files.append(ROOT/'tests/test_adversarial_b496.py')
    new('completion_receipt.json',dict(schema_version='B496_COMPLETION_V1',recorded_at=datetime.now(timezone.utc).isoformat(),
        verdict='FAIL',findings=final['findings'],recorder='OFF',paused=True,protocol_approval=False,
        genuine_state=ledger(),sha256={str(f.relative_to(ROOT)):hash_file(f) for f in sorted(files)},
        self_hash_excluded=True,no_production_changes=True,no_real_recorder_or_account_writes=True,no_trading=True))


def verify():
    receipt=read(OUT/'completion_receipt.json');c=check(receipt['sha256']);assert not c['mismatches']
    p=preserved();binding();print(json.dumps(dict(seal=c,protected=p['existing'],runtime=p['runtime'],verdict=receipt['verdict'],ledger=p['ledger'])))


if __name__=='__main__':
    if sys.argv[1:]==['baseline']:baseline()
    elif sys.argv[1:]==['preservation']:print(json.dumps(preserved()))
    elif sys.argv[1:]==['publish']:publish()
    elif sys.argv[1:]==['seal']:seal()
    elif sys.argv[1:]==['verify']:verify()
    else:raise SystemExit('baseline,preservation,publish,seal or verify')
