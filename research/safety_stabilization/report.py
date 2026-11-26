"""Exclusive engineering reports,not independent safety acceptance."""
import difflib
import hashlib
import json
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/b4_9_stabilization/v1'

def read(f):return json.loads(Path(f).read_text())
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def canonical(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def new(name,data):
    with (OUT/name).open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def check(files):
    wrong=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    return dict(total=len(files),matched=len(files)-len(wrong),mismatches=wrong)
def results(name):
    counts=dict(passed=0,failed=0,xfail=0,skipped=0);cases=[]
    for c in ET.parse(OUT/name).iter('testcase'):
        failure,error,skip=c.find('failure'),c.find('error'),c.find('skipped')
        state='failed' if failure is not None or error is not None else 'xfail' if skip is not None and skip.get('type')=='pytest.xfail' else 'skipped' if skip is not None else 'passed'
        counts[state]+=1;props={p.get('name'):p.get('value') for p in c.findall('./properties/property')}
        cases.append(dict(id=c.get('classname')+'::'+c.get('name'),status=state,
            witness=json.loads(props['audit_witness']) if 'audit_witness' in props else None))
    return dict(counts=counts,cases=cases)
def preservation():
    b=read(ROOT/'outputs/rama_dual_mission/v1/before.json')
    result=dict(protected=check(b['files']),runtime=check(b['runtime']),original_baseline='outputs/rama_dual_mission/v1/before.json')
    assert not result['protected']['mismatches'] and not result['runtime']['mismatches']
    path=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    assert not any(Path(str(path)+s).exists() for s in ['-wal','-shm','-journal'])
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.execute('PRAGMA query_only=ON');c.row_factory=sqlite3.Row;rows=list(c.execute('SELECT * FROM events ORDER BY seq'))
    previous='0'*64;types={}
    for i,row in enumerate(rows,1):
        d=dict(row);p=json.loads(d['payload']);body={k:d[k] for k in ['seq','event_key','kind','created_at']};body.update(payload=p,previous_hash=previous)
        assert d['seq']==i and previous==d['previous_hash'] and canonical(body)==d['record_hash']
        previous=d['record_hash'];types[d['kind']]=types.get(d['kind'],0)+1
    assert len(rows)==b['ledger']['events']==47 and previous==b['ledger']['head']
    result['genuine_ledger']=dict(events=len(rows),head=previous,types=types,predictions=0,outcomes=0)
    for name in ['outputs/b4_9_1/v1/recorder_OFF_revision4.json','outputs/b4_9_3/v1/candidate_recorder_OFF.json','outputs/b4_9_5/v1/candidate_recorder_OFF.json','outputs/b4_9_stabilization/v1/candidate_recorder_OFF.json']:
        c=read(ROOT/name);assert c['mode']=='OFF' and c['paused'] and all(c.get(k) is None for k in ['first_signal','design_approval','passive_approval','review_ack'])
    return result
def report(name,title,body):
    with (OUT/name).open('x') as f:f.write('# '+title+'\n\n'+body.strip()+'\n')


def publish():
    before=results('candidate6_before.xml');after=results('focused_final.xml')
    assert before['counts']['failed']==6 and after['counts']['failed']==after['counts']['xfail']==after['counts']['skipped']==0
    p=read(OUT/'candidate_protocol_revision7.json');old=read(ROOT/'outputs/b4_9_5/v1/candidate_protocol_revision6.json')
    science=['question','population','robustness_cohort','model','eligibility','schedule','outcome','ranking','analysis','top10']
    assert all(p[k]==old[k] for k in science) and p['recorder']==old['recorder']
    assert not any(p['safety_candidate'][k] for k in ['registered','approved','activation'])
    integrity=preservation();coord=read(OUT/'coordinator_validation.json')
    matrix=[
        dict(finding='A1',original='B496-N01',severity='HIGH',status='FIXED',
            tests=['test_A1_late_history[prediction]','test_A1_late_history[outcome]'],
            code=['research/safety_stabilization/finality.py:proof','research/safety_stabilization/adapter.py:preflight,outcome,_write'],
            root_cause='Old finality compared only the cutoff bar,omitting late separately retrieved consumed history',
            repair='Endorsement causally covers all existing observations in the actual consumed scope,both receipt versions;scope hash/source versions bound;equal instants retain prior convention;no TTL'),
        dict(finding='A2',original='B496-N02',severity='HIGH',status='FIXED',tests=['test_A2_mixed_action_gap[0]'],
            code=['research/safety_stabilization/dependencies.py:assess','research/safety_stabilization/adapter.py:_dependency_assessment'],
            root_cause='all(events_valid) suppressed an individual confirmed dividend when another event was unsupported;missing raw bars suppressed mask fallback',
            repair='Source-bound positive events assessed individually;unknown/contradictory siblings and incomplete scope recorded separately;durable invalidations remain monotonic'),
        dict(finding='A3',original='B496-N03',severity='MEDIUM',status='FIXED',tests=['test_A3_batch_invalidation'],
            code=['research/safety_stabilization/adapter.py:_batch_current_view,_run,mature_due'],
            root_cause='Cached batch SUCCESS had response rather than receipt_hash,so direct outcome invalidation guard was skipped',
            repair='Batch key binds scientific lineage and censor deadline;recovered/current views recheck prediction+outcome sources,invalidation,latest dependency review and superseding outcomes;stale views have no current metrics'),
        dict(finding='A4',original='B496-N04',severity='LOW',status='FIXED',tests=['test_A4_intent_ack'],
            code=['research/safety_stabilization/adapter.py:_run'],
            root_cause='Initial intent append OSError implied intent_persisted=false even after a successful commit with lost acknowledgement',
            repair='Read-back determines present/absent;unreadable storage yieldsunknown;all return explicit unresolved,never business success'),
        dict(finding='A5',original='B496-N05',severity='MEDIUM',status='FIXED',tests=['test_A5_namespace_race'],
            code=['research/safety_stabilization/storage.py:Ledger.__init__,verify_binding','research/safety_stabilization/adapter.py:_reader,_run'],
            root_cause='executescript committed schema before namespace INSERT;concurrent reader dereferenced absent row outside intent exception handling',
            repair='All DDL+namespace+immutable candidate/start binding share BEGIN IMMEDIATE;partial/conflicting stores reject;unavailable reads are typedunresolved;no genuine migration')]
    for q in matrix:q['new_tests']=[c['id'] for c in after['cases'] if ('::test_'+q['finding']+'_') in c['id']]
    new('six_counterexample_matrix.json',dict(before=before,after=after,findings=matrix,original_sources_unchanged=True))
    new('preservation_and_OFF_receipt.json',integrity)
    new('binding_review.json',dict(protocol_hash=canonical(p),processing_hash=canonical(p['processing']),
        code_pins=check(p['processing']['code_hashes']),data_pins=check(p['processing']['data_hashes']),
        scientific_sections_equal=science,registered=False,approved=False,active=False))
    files=[]
    for name in ['adapter','binding','finality','dependencies']:
        a=ROOT/('research/safety_b495/'+name+'.py');b=ROOT/('research/safety_stabilization/'+name+'.py')
        files.extend(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),fromfile=str(a.relative_to(ROOT)),tofile=str(b.relative_to(ROOT))))
    with (OUT/'candidate6_to_candidate7.diff').open('x') as f:f.writelines(files)
    final=dict(schema_version='RAMA_RANK_STABILIZATION_VERDICT_V1',candidate_revision=7,engineering='FIXED',
        findings={q['finding']:q['status'] for q in matrix},F03='REGRESSION_VERIFIED',F05='REGRESSION_VERIFIED',F06='REGRESSION_VERIFIED',F07='REGRESSION_VERIFIED',
        focused=after['counts'],coordinator_validation=coord,independent_safety_acceptance='PENDING_SEPARATE_SCOPED_ACCEPTANCE',
        registration='NOT_PERFORMED',approval='NOT_GRANTED',recorder='OFF',paused=True,genuine_predictions=0,genuine_outcomes=0,prospective_operation='BLOCKED',
        no_model_fit=True,no_trade=True,no_real_recorder_or_account_write=True)
    new('final_engineering_verdict.json',final)
    table='\n'.join('| '+q['finding']+' | '+q['original']+' | '+q['status']+' | '+q['repair']+' |' for q in matrix)
    report('REPRODUCTION_AND_REPAIR_MATRIX.md','RAMA-Rank — Six counterexamples and five root causes',f'''
| Class | Audit finding | Engineering disposition | Focused repair |
| --- | --- | --- | --- |
{table}

The preserved candidate6run reproduces all **six ordinary failures**:late history at prediction and outcome,one mixed-action/same-symbol gap,stale batch response,intent ACKmetadata,and namespace initialization race. The same run includes one other-symbol-gap positive contrast which passes. Exact original test functions and assertions are replayed via a new isolated module alias with candidate7settings,restart routing and consistent source generator;the old test file remains hash-identical. Every class has materially different additional cases. `six_counterexample_matrix.json`and XML/logs contain the full case trace and before/after witnesses. No failure was marked xfail or assertion weakened.
''')
    report('IMPLEMENTATION_CHANGELOG.md','RAMA-Rank — Additive candidate7 implementation','''
Only `research/safety_stabilization/`,`tests/test_safety_stabilization.py`and this output namespace implement TrackA. Candidate6,all old tests,reports,registrations,seals and source snapshots are preserved. The new adapter is a scoped copy of candidate6with new binding/finality/dependency/storage helpers;it intentionally reuses the old scientific arithmetic,calendar,lifecycle,commit and evaluation code read-only. The diff binds the actual before/after source rather than assuming usable Git history.

Namespace initialization executes individual DDL statements rather than executescript within one write transaction. The new binding table latches protocol,processing and authorized first-signal identities and forbids UPDATE/DELETE. It does not migrate old genuine or scratch candidate ledgers. A partly initialized pre-existing store rejects for explicit recovery;an empty rolled-back file can be initialized only through the authorized new writer path. Conflict/no-permission/OFF never selects a permissive alternative namespace.

Batch outputs distinguish immutable historical records from current views. Both contributing prediction and outcome files are rechecked;recovery carries an as-of ledger head. New invalidations/reviews/outcomes change operation identity;interleaving checks still suppress stale metrics. Censor-deadline crossing is an explicit time-state boundary,not a new scientific horizon. Terminal primary snapshots remain immutable and collection cannot reopen. Tests/limitations cover this consumer boundary.
''')
    report('TEST_AND_INVARIANT_RESULTS.md','RAMA-Rank — Actual focused and safe regression evidence',f'''
Published candidate7focused suite: **{after['counts']['passed']}passed,0failed,0xfail,0ordinary skips**. Exact original sixcounterexamples all pass after repair;the preserved candidate6path remains vulnerable. F03complete20+5calendar/special/year-boundaries,F05slots179/180/181and missed/invalid opportunities,F06transactional terminal retry/correction/first126prefix,and F07new/transitive byte tampering remain enforced. Separate QAOFF,initialization,real-thread/process contention,rollback,partial/conflicting stores,ACKloss and readback failure probes execute in temporary paths.

Broader safe-suite/root verification results are bound verbatim in `coordinator_validation.json`and final JSON;they must be read alongside focused results. Preserved vulnerable failures and archival/account mismatches are disclosed separately,not changed to passing. No account order test or real recorder was authorized. Synthetic event arithmetic is not genuine prospective evidence or a model research result.

Intermediate engineering logs remain. Attempt1was run while the author made further source edits,so runtime pins correctly rejected changed source;an obsolete F07test adapter also targeted an unused old helper. Attempt2then exposed harness-only copy-parent/path-expression mistakes. These were corrected in the new test harness,without weakening the underlying invariants or old tests. Later attempts and final published binding establish the actual repaired result. No discarded failing result is presented as a pass.
''')
    report('PROCESSING_BINDING_AND_PRESERVATION.md','RAMA-Rank — Inactive binding and protected state',f'''
Proposed revision7protocol hash `{canonical(p)}`,processing hash `{canonical(p['processing'])}`. All ten frozen scientific sections and recorder semantics are identical to candidate6and the earlier revision4science. Model,features,40population,16secondary cohort,20+5horizon,matched IC,126/180thresholds and9%×10plus10%cash are unchanged. Exact code/data/version pins are in the new candidate. This is a processing proposal,not registration:approved/registered/activation arefalse,and the example config is OFF/paused/null approvals/null first_signal. Real writes remain categorically forbidden for this unregistered class.

Independently recomputed **{integrity['protected']['matched']}/{integrity['protected']['total']}original protected files and{integrity['runtime']['matched']}/{integrity['runtime']['total']}runtime files match**. Genuine ledger47events/head`{integrity['genuine_ledger']['head']}`unchanged,0predictions/0outcomes. Original controls and approvals remain unchanged. No original secret contents,account or genuine ledger writer was used;only read-only SQLite inspection. Root independently verifies the same state and prior seals.

Changing safety processing requires new immutable release/registration binding after separately scoped independent acceptance and design/passive approvals. No previous approval/hash is reused. Candidate7source initialization is fresh-store-only;real deployed migration and power-loss/fsync behavior are not validated by fault injection. Privileged administrator/memory/binary integrity are outside source-hash guarantees.
''')
    report('INDEPENDENT_CHALLENGE_PACKAGE.md','RAMA-Rank — Bounded independent challenge handoff','''
The candidate is engineering-tested,not independently safety-accepted. No next audit is automatically launched. Review the exact frozen candidate7protocol/processing hashes,full code/data graph and inherited scientific functions. Reproduce all six preserved B496failures first,then run their unchanged assertions through candidate7in new fixtures. Challenge timestamp equality/timezones,late partially merged history and out-of-scope old receipts;positive dividend/split/bonus/identity facts among unsupported siblings;cache reload/races,prediction-only source mutation and pending-to-censor transition;lost intent acknowledgements with unreadable storage;atomic initialization contention,partial stores and conflicting bindings. Verify OFF and old science at every boundary.

Also challenge terminal snapshot immutability versus current metric validity and no-backfill recovery after opening. Inspect how current batch views bind both original prediction and outcome sources. Confirm all closed calendar/cap/freeze/dependency invariants remain. Use independent scratch stores and generators,not genuine runtime or an assertion that author's passing count proves acceptance. Retain negative results and separate previously vulnerable failure groups. No registration,approval,prospective activation or trading follows from a passing engineering test.
''')
    report('FINAL_ENGINEERING_VERDICT.md','RAMA-Rank — Engineering fixes complete;acceptance pending',f'''
**Engineering:FIXED for all5residual classes / all6original counterexamples.** Candidate7is inactive,unregistered and unapproved. Focused **{after['counts']['passed']}passed/0failed**;all original functions executed through the new candidate and received their expected safe outcomes. New adversaries include causal evidence scope,structural actions among partial exports,cache source/deadline/interleaving failures,truthful unavailable ACKreadback,and actual multi-process initialization/duplicate decisions. F03/F05/F06/F07regression verified within these tests.

This is engineering closure only. Independent acceptance remains pending;no repair author grants safety approval. Root-provided broad safe-suite and independent byte-check results are in `coordinator_validation.json`;ordinary vulnerable prior-candidate and old archival/account failures are retained. All protected scientific/operational state is unchanged. No model fit,order,account/genuine ledger mutation,registration or activation occurred.

Remaining boundaries:source authenticity/rights are not proved by timestamps/hashes;unsupported sources fail closed;actual power-loss durability and privileged runtime compromise were not executed. Scientific interpretation questions inherited from earlier audits still require design review. Causal equal timestamps use existing non-strict endorsement ordering,not an invented TTL. Unknown labels are not fabricated;terminal post-correction analysis requires new version rather than mutation. Only separately authorized independent acceptance,new exact binding registration and distinct approvals could move the inactive proposal forward. Recorder stays OFF/paused,genuine0/0,prospective operation BLOCKED.
''')


if __name__=='__main__':publish()
