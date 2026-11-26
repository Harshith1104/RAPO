B4.9.2 — Audit method, reproducibility and preservation scope

This is an independent inspection of specifications, actual code and existing receipts, with standard-library arithmetic and hashing independent of the B4.9.1 reporting functions. It is not external human approval, a separate model tournament, public preregistration, new model validation or a live end-to-end acceptance test. No sub-agents were used.

Only additive files under outputs/b4_9_2/v1 are published in the repository. Temporary audit scripts ran under /tmp; their full executed evidence-check source is included below for review. No production implementation, old report, model, protocol/configuration, source receipt or application database was edited. Protocol revision 4 remains unapproved and the current recorder remains OFF. There were zero new genuine predictions, outcomes or other genuine ledger events, and zero new synthetic predictions/outcomes. No models/bootstraps were executed, no broker/provider calls were made, no orders placed and no broad regression suites invoked.

The initial [audit_before.json](audit_before.json) covers 5,343 pre-existing regular files, including all existing outputs, code/reports outside excluded dependency/cache/build/credential directories and all 130 recursively enumerated runtime files. .env* contents were excluded; .env metadata alone was recorded. Symlinks and excluded directories are expressly outside that inventory; this is not a whole-device forensic image. Final before/after evidence is in [preservation_after.json](preservation_after.json). All original checkpoint and seal bytes remain unchanged; new reports do not rebase them.

Git status failed because this directory has no usable metadata; .git is empty. No clean-tree or complete uncommitted-change claim is made. Existing .gitignore and account-state exceptions remain distinct from modifications during this audit.

SQLite was read using mode=ro&immutable=1 and query_only after checking for journal/WAL/SHM sidecars. No ledger constructor, schema initializer, checkpoint, vacuum, chmod or writer was called. The 47-event genuine chain was independently recomputed from canonical JSON, including hashes and monotonic event times. Saved QA ledgers were separately identified as DRY_RUN storage / SYNTHETIC_QA payloads and never used as genuine evidence.

No make_candidate, inputs, normalize, mature, fixture, record, outcome or mature-due production execution was performed. The bounded OFF check compiled only the original AST method bodies for _approved/record/outcome/mature_due, supplied the actual OFF settings, and used dependency sentinels to forbid further event/writer access. Each rejected at RECORDER_OFF_OR_PAUSED. This supports the current entry guard only. Original calendar-only functions were executed on the saved calendar; the original evaluator's no-prediction branch was executed on the actual genuine event list. No hypothetical future event series was constructed.

Independent Spearman arithmetic used average ranks and Pearson correlation of the already stored 33-stock synthetic scores/labels. Maximum IC discrepancy is approximately 1.11e-16; Top-10 and secondary subgroup arithmetic also match. Saved 31/36 cases have no stored outcome and were reported as such. An initial scratch checker incorrectly assumed every saved case had an outcome and stopped with StopIteration; the checker was corrected to report absence without creating one. That failed attempt published no report and modified no implementation or evidence.

The seven FAIL findings are source/data-flow witnesses, with a concrete planned-calendar witness for the missing deadline. They were not demonstrated through newly generated fake future prediction/outcome events. Crash/concurrency behavior was traced in source and compared to archived tests/logs; no new crash, concurrent write, durable-fsync or genuine lifecycle test was run. This limitation remains explicit rather than being labeled passing live integration.

Reproducibility can be achieved read-only by inspecting the exact source lines listed in [findings.json](findings.json), checking their hashes against audit_before.json, and repeating the included stdlib checker with a fresh report destination. Its exclusive output write refuses an existing report. Do not rerun a registry, QA/report generator, broad pytest suite or recorder command as part of reproducing these findings.

The full stdlib checker executed during this audit follows. It reads existing files and emits one additive JSON report; no repository module is imported. The separate follow-up performed only AST calendar/evaluator calls described in read_only_followup.json.

```python
"""B4.9.2 evidence collection: stdlib only, no repository imports or writers.

Existing SQLite files open mode=ro&immutable=1. No model, candidate, maturation,
or fixture generator is called. Only a new B4.9.2 JSON report is published.
"""
import ast
import csv
import hashlib
import json
import math
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path('/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW')
OUT = ROOT / 'outputs/b4_9_2/v1'

def read(path):
    return json.loads((ROOT / path).read_text())

def digest(path):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if p.name.startswith('.env'):
        raise ValueError('Environment contents excluded')
    h = hashlib.sha256()
    with p.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def compare(values):
    bad = []
    for name, expected in values.items():
        p = ROOT / name
        if p.name.startswith('.env'):
            raise ValueError('Unexpected credential path in comparison')
        actual = digest(p) if p.is_file() else None
        if actual != expected:
            bad.append(dict(path=name, expected=expected, actual=actual))
    return dict(total=len(values), matched=len(values)-len(bad), mismatches=bad)

def events(path):
    p = ROOT / path
    if any(Path(str(p)+x).exists() for x in ['-wal', '-shm', '-journal']):
        raise ValueError('Sidecar present: immutable SQLite read would be inappropriate')
    c = sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1', uri=True)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA query_only=ON')
    namespace = c.execute('SELECT kind FROM namespace').fetchone()[0]
    rows=[]; previous='0'*64; last=None
    for row in c.execute('SELECT * FROM events ORDER BY seq'):
        d=dict(row); d['payload']=json.loads(d['payload'])
        body={k:v for k,v in d.items() if k!='record_hash'}
        assert d['previous_hash']==previous and canonical_sha(body)==d['record_hash']
        stamp=datetime.fromisoformat(d['created_at'])
        assert last is None or stamp>=last
        previous=d['record_hash']; last=stamp; rows.append(d)
    c.close()
    return namespace,rows

def tree(path):
    return ast.parse((ROOT/path).read_text())

def function(path, name, class_name=None):
    t=tree(path)
    if class_name:
        t=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name==class_name)
    return next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name==name)

def span(n):
    return dict(start=n.lineno,end=n.end_lineno)

def average_ranks(values):
    order=sorted(range(len(values)),key=values.__getitem__); ranks=[None]*len(values)
    a=0
    while a<len(order):
        b=a+1
        while b<len(order) and values[order[b]]==values[order[a]]: b+=1
        for k in order[a:b]: ranks[k]=(a+b+1)/2
        a=b
    return ranks

def spearman(x,y):
    x=average_ranks(x); y=average_ranks(y)
    mx=sum(x)/len(x); my=sum(y)/len(y)
    xx=sum((v-mx)**2 for v in x); yy=sum((v-my)**2 for v in y)
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/math.sqrt(xx*yy) if xx*yy else None

now=datetime.now(timezone.utc)
p=read('outputs/b4_9_1/v1/proposed_protocol_revision4.json')
parent=read('outputs/b4_9/v1/registered_protocol_v2.json')
registration=read('outputs/b4_9_1/v1/protocol_registration_receipt_v4.json')
config=read('outputs/b4_9_1/v1/recorder_OFF_revision4.json')
registry=read('outputs/b4_9_1/v1/active_registry.json')
calendar=read('outputs/b4_9_1/v1/exchange_calendar_revision4.json')
spec=read('outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
result=dict(schema_version='B492_INDEPENDENT_READ_ONLY_CHECKS_V1',recorded_at=now.isoformat(),method='stdlib byte comparisons, AST data-flow inspection, original OFF-guard AST execution, calendar indexing, independent arithmetic on EXISTING saved QA labels; no new predictions/outcomes or fits',scope_limitations=['No complete pytest/frontend/C++ suite rerun','No new official-source or provider request','No production model or candidate/maturation invocation','AST guard execution is a bounded check, not a full adapter integration test'])
result['registration']=dict(revision=p['revision'],registered_at=p['registered_at'],protocol_hash=canonical_sha(p),processing_hash=canonical_sha(p['processing']),protocol_hash_matches=canonical_sha(p)==registration['protocol_hash']==config['protocol_hash'],processing_hash_matches=canonical_sha(p['processing'])==registration['processing_hash']==config['processing_hash'],calendar_hash_matches=canonical_sha(calendar)==registration['calendar_hash'],active_references={k:digest(registry[k]['file'])==registry[k]['sha256'] for k in ['protocol','config','calendar']},approved=registry['approval'],activated=registry['activation'],config_mode=config['mode'],paused=config['paused'],design_approval=config['design_approval'],passive_approval=config['passive_approval'],first_signal=config['first_signal'])
sections=['population','robustness_cohort','model','eligibility','schedule','ranking','analysis','top10']
result['scientific_sections_unchanged_from_revision2']={k:p[k]==parent[k] for k in sections}
result['frozen_model']=dict(file_sha256=digest(p['model']['file']),file_hash_matches=digest(p['model']['file'])==p['model']['file_sha256'],artifact_hash=canonical_sha(spec['artifact']),artifact_matches=canonical_sha(spec['artifact'])==p['model']['artifact_hash'],features_match=spec['feature_names']==p['model']['features'],minimum_history=spec['minimum_history'],horizon=spec['horizon'],frozen_manifest_code_hashes=compare(spec['code_hashes']))
forty=read('outputs/b4_8/provenance_closure_v3/forty_stock_evidence_matrix.json')
sixteen=read('outputs/b4_8/provenance_closure_v3/sixteen_stock_evidence_matrix.json')
population=[dict(symbol=r['symbol'],isin=r['isin'],instrument_key='NSE_EQ|'+r['isin']) for r in forty]
result['universe']=dict(count=len(population),population_matches=population==p['population'],secondary_count=len(sixteen),secondary_matches=[r['symbol'] for r in sixteen]==p['robustness_cohort'],historical_reference_eligible=sum(bool(r['full_inference_eligibility']) for r in forty),historical_reference_excluded=[r['symbol'] for r in forty if not r['full_inference_eligibility']])
result['seals']={name:compare(read(path)['sha256']) for name,path in [('B49','outputs/b4_9/v1/completion_receipt.json'),('B48_V3','outputs/b4_8/provenance_closure_v3/completion_receipt.json'),('B491','outputs/b4_9_1/v1/completion_receipt.json')]}
result['registered_code']={name:compare(p['processing'][name]) for name in ['code_hashes','base_code_hashes']}
groups=defaultdict(list)
with (ROOT/'outputs/b4_3/v2/theoretical_weights.csv').open() as f:
    for row in csv.DictReader(f):
        if row['model']=='B_ridge':groups[row['decision']].append(row)
bad_groups=[]
for day,rows in groups.items():
    positive=[float(r['weight']) for r in rows if float(r['weight'])>0]
    if len(positive)!=10 or any(abs(w-.09)>1e-10 for w in positive) or abs(sum(positive)-.9)>1e-10 or any(abs(float(r['cash'])-.1)>1e-10 for r in rows):bad_groups.append(day)
result['top10_archived_weight_groups']=dict(groups=len(groups),mismatches=bad_groups,source_hash=digest('outputs/b4_3/v2/theoretical_weights.csv'))
result['top10_source_receipt']=compare(read('outputs/b4_9_1/v1/top10_source_comparison.json')['sources'])
dates=[r['date'] for r in calendar['sessions']]
result['calendar_windows']={}
for signal in ['2026-11-02','2026-12-01']:
    at=dates.index(signal);end=at+19;due=end+5
    result['calendar_windows'][signal]=dict(first_of_month=next(d for d in dates if d[:7]==signal[:7])==signal,anchor=dates[at-1],lookback_start=dates[at-190],lookback_closes=len(dates[at-190:at]),outcome_sessions=dates[at:at+20],endpoint=dates[end],deadline=dates[due] if due<len(dates) else None,deadline_supported=due<len(dates),calendar_last_date=dates[-1])
result['calendar_exceptions']={d:d in dates for d in ['2026-01-15','2026-02-01','2026-11-08','2026-11-10','2026-11-24']}
circular='CMTR76941.pdf';independent='outputs/b4_9_1/v1/independent_browser/CMTR76941.pdf'
result['circular']=dict(root_sha256=digest(circular),independent_saved_sha256=digest(independent),same_bytes=digest(circular)==digest(independent),rendered_pages_inspected=True,fresh_download_performed=False,receipt=read('outputs/b4_9_1/v1/independent_browser_verification.json'))
ns,real_events=events('paper_trading/runtime/prospective-b45.sqlite3')
result['genuine_ledger']=dict(namespace=ns,events=len(real_events),head=real_events[-1]['record_hash'],chain_valid=True,event_kinds=dict(Counter(e['kind'] for e in real_events)),prediction_or_outcome_events=sum('PREDICTION' in e['kind'] or 'OUTCOME' in e['kind'] for e in real_events),last_mode=[e['payload']['mode'] for e in real_events if e['kind']=='MODE'][-1])

# Execute ONLY original OFF entry guards, extracted from source AST. Dependency
# stubs reject entry into event reads/writes; no PASSIVE configuration is built.
adapter_path='research/monthly_b491/adapter.py'
methods=[function(adapter_path,n,'MonthlyRecorder') for n in ['_approved','record','outcome','mature_due']]
guard_ns={}
exec(compile(ast.Module(body=methods,type_ignores=[]),adapter_path,'exec'),guard_ns)
def forbidden(*args,**kwargs):raise AssertionError('Audit must not pass OFF guard')
self=SimpleNamespace(_settings=lambda:(config,p),_events=forbidden,_append=forbidden)
self._approved=lambda signal=None:guard_ns['_approved'](self,signal)
guard_results={}
for name,args in [('record',(calendar,None,'2026-11-02')),('outcome',(None,calendar,None)),('mature_due',(calendar,None))]:
    try:guard_ns[name](self,*args)
    except PermissionError as ex:guard_results[name]=str(ex)
    else:raise AssertionError('OFF guard failed')
result['executed_original_off_guards']=guard_results

# Facts that expose implementation gaps, without constructing hypothetical
# prediction or outcome events or invoking their generators.
outcome_fn=function(adapter_path,'outcome','MonthlyRecorder')
raw_invalidations=[dict(lines=span(n),expression=ast.unparse(n)) for n in ast.walk(outcome_fn) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='input_changed' for t in n.targets)]
observation_assign=next(n for n in ast.walk(outcome_fn) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=='observations' for t in n.targets))
record_fn=function(adapter_path,'record','MonthlyRecorder')
result['static_witnesses']=dict(input_revision_assignments=raw_invalidations,outcome_support_projection=dict(lines=span(observation_assign),expression=ast.unparse(observation_assign)),append_kinds=[n.args[0].value for n in ast.walk(tree(adapter_path)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='_append' and n.args and isinstance(n.args[0],ast.Constant)],record_abstention_returns=[dict(lines=span(n),expression=ast.unparse(n)) for n in ast.walk(record_fn) if isinstance(n,ast.Return) and n.value and 'ABSTAIN' in ast.unparse(n.value)],deadline_branch=dict(path='research/protocol_b49/core.py',lines=[181,182,209,210]),terminal_record_guard=dict(path=adapter_path,lines=[131,135]),empty_evaluation_return=dict(path='research/monthly_b491/evaluation.py',line=24),nonoverlap_metrics_dependency=dict(path='research/monthly_b491/evaluation.py',lines=[46,50]))
pins=set(p['processing']['code_hashes'])|set(p['processing']['base_code_hashes'])
critical=['research/prospective_b45/data.py','research/protocol_b49/registry.py','research/monthly_b491/evidence.py','research/nse_data_recovery/controls.py']
result['critical_dependency_pin_coverage']={f:dict(current_sha256=digest(f),in_runtime_validation_pinsets=str(ROOT/f) in pins,in_old_frozen_manifest=str(ROOT/f) in spec['code_hashes']) for f in critical}

# Independent recheck of the five exact failing assertions, using their saved
# baselines. Never run the tests or restore a database/baseline to satisfy them.
baselines={
 'tests/test_manual_evidence_b48.py::test_real_intake_no_silent_inference_or_protected_rewrite':'outputs/b4_8/manual_intake_v2/before.json',
 'tests/test_monthly_b491.py::test_real_source_dry_run_and_global_preservation':'outputs/b4_9_1/v1/before.json',
 'tests/test_protocol_b49.py::test_preservation_and_genuine_recorder_off':'outputs/b4_9/v1/before.json',
 'tests/test_provenance_closure_b48_v3.py::test_no_source_review_or_preview_mutated_prior_seals_or_accounts':'outputs/b4_8/provenance_closure_v3/before.json'}
failure_checks={}
for test,path in baselines.items():
    b=read(path);failure_checks[test]=dict(baseline=path,protected=compare(b['files']),runtime=compare(b['runtime']),classification='Existing runtime preservation mismatch; no new model/adapter execution needed to reproduce assertion')
b0=read('outputs/b0/v1/protected_before.json')
failure_checks['paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved']=dict(baseline='outputs/b0/v1/protected_before.json',comparison=compare(b0['files']),classification='Existing .gitignore archival mismatch; keep security ignore rules and original baseline')
result['archived_failure_rechecks']=failure_checks
activity=read('outputs/b4_9_1/v1/concurrent_operator_activity.json')
result['runtime_activity_attribution']=dict(user_confirmation=activity['user_confirmation'],original_account_hash=activity['original_checkpoint_sha256'],recorded_observed_account_hash=activity['observed_sha256'],current_account_hash=digest('paper_trading/runtime/b0.sqlite3'),current_matches_acknowledged_observation=digest('paper_trading/runtime/b0.sqlite3')==activity['observed_sha256'],post_confirmation_comparison=compare(activity['post_confirmation_observational_runtime']),attribution_limit='Current hashes and archived user confirmation support the existing classification; audit cannot independently prove every historical writer')
checkpoint=read('outputs/b4_9_2/v1/audit_before.json')
result['recursive_runtime_additional_paths']=sorted(set(checkpoint['runtime'])-set(read('outputs/b4_9_1/v1/before.json')['runtime']))

# Read and recompute arithmetic of ALREADY STORED, explicitly synthetic QA.
# No model scores or labels are created, changed, fitted, or appended.
qa=[]
for count in [31,33,36]:
    name=f'outputs/b4_9_1/v1/synthetic{count}_v4/operator/ISOLATED_DRY_RUN.sqlite3'
    namespace,rows=events(name)
    pred=next(e['payload'] for e in rows if e['kind']=='B491_PREDICTION')
    outcome=next((e['payload'] for e in rows if e['kind']=='B491_OUTCOME'),None)
    if outcome is None:
        qa.append(dict(path=name,source_namespace=namespace,observation_namespace=pred['namespace'],genuine=pred['genuine'],eligible_count=pred['eligible_count'],stored_outcome_available=False,metric_max_abs_error=0,note='No saved outcome: no label manufactured or maturation invoked'))
        continue
    names=list(outcome['returns']);labels=[outcome['returns'][s] for s in names]
    ric=spearman([pred['scores'][s]['ridge'] for s in names],labels)
    mic=spearman([pred['scores'][s]['momentum'] for s in names],labels)
    selected=sorted(pred['scores'],key=lambda s:(-pred['scores'][s]['ridge'],s))[:10]
    target={s:.09 for s in selected}|{'CASH':.10}
    subset=[s for s in pred['robustness_eligible'] if s in names]
    subgroup=spearman([pred['scores'][s]['ridge'] for s in subset],[outcome['returns'][s] for s in subset]) if len(subset)>=15 else None
    qa.append(dict(path=name,source_namespace=namespace,observation_namespace=pred['namespace'],genuine=pred['genuine'],eligible_count=pred['eligible_count'],stored_metrics=outcome['metrics'],independent_ridge_ic=ric,independent_momentum_ic=mic,independent_delta=ric-mic,metric_max_abs_error=max(abs(ric-outcome['metrics']['ridge']),abs(mic-outcome['metrics']['momentum']),abs(ric-mic-outcome['metrics']['delta_ic'])),top10_targets_match=target==pred['top10_targets'],top10_return_abs_error=abs(.09*sum(outcome['returns'][s] for s in selected)-outcome['top10_return_NON_EXECUTABLE']),subgroup_n=len(subset),subgroup_ic_abs_error=abs(subgroup-outcome['secondary_fixed16']['ridge_ic']) if subgroup is not None else None))
result['existing_QA_arithmetic_rechecks_NOT_new_research']=qa
result['historical_real_dry_run_classification']=read('outputs/b4_9_1/v1/historical_real_input_dry_run_v4.json')['classification']
result['archived_regression']=read('outputs/b4_9_1/v1/regression_receipt.json')
result['audit_checker_attempt_note']='Initial stdlib checker stopped on absence of a stored outcome for synthetic31; scratch checker corrected to report absent outcomes, without generating any. No report was published by that failed attempt and no implementation or evidence file was edited.'
with (OUT/'read_only_checks.json').open('x') as f:
    json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
print(json.dumps(dict(report=str(OUT/'read_only_checks.json'),registration=result['registration'],seals={k:dict(total=v['total'],matched=v['matched']) for k,v in result['seals'].items()},off_guards=guard_results,windows=result['calendar_windows'],failure_paths={k:([x['path'] for x in v['runtime']['mismatches']] if 'runtime' in v else [x['path'] for x in v['comparison']['mismatches']]) for k,v in failure_checks.items()},saved_QA_max_ic_error=max(x['metric_max_abs_error'] for x in qa)),indent=2))
```
