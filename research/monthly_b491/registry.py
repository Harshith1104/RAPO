"""Append-only proposed revisions, pinned processing and default OFF config."""
import copy
from pathlib import Path
from research.protocol_b49.registry import active_protocol as old_protocol,SPEC,read
from research.protocol_b49.core import validate_protocol as validate_old
from research.prospective_b45.ledger import sha,clock
from research.nse_data_recovery.controls import digest,json_new
from .evidence import ROOT,OUT,B49
from .calendar import closed_calendar

VERSION='B491_MONTHLY_REAL_ADAPTER_V2'


def proposed_protocol():
    old=old_protocol();p=copy.deepcopy(old)
    p.update(schema_version='B491_PROPOSED_PROTOCOL_V1',revision=3,registered_at=clock().isoformat(),
        status='READY_FOR_DESIGN_APPROVAL_NOT_APPROVED',supersedes_protocol_hash=sha(old),
        amendment='Same hypothesis/monthly cadence/population/weights;separate genuine integration,conservative mechanism-complete bar finality,and auditable approval/revision/evaluation orchestration')
    paths=[Path(__file__).with_name(n) for n in ['calendar.py','ingress.py','adapter.py','commit.py','evaluation.py','registry.py','operator.py']]
    p['processing'].update(version=VERSION,base_engine='research.protocol_b49.core.make_candidate',
        base_protocol_hash=sha(old),code_hashes={str(f):digest(f) for f in paths},
        base_code_hashes=old['processing']['code_hashes'],
        completion_policy='B491_POST_MECHANISM_STABLE_FINAL_V1',
        compatibility='Exact original Ridge,feature,screen_symbol,momentum andTop10 arithmetic reused;no refit or statistical hypothesis change')
    p['recorder'].update(genuine_write_api=True,state='OFF',activation_approved=False,
        b49_adapter='Explicit monthly adapter command;default OFF;two distinct exact-hash approvals;no automatic task or startup recording')
    p['outcome']['clock']='After all applicable closing/post-close/trade-modification mechanisms +30min AND two identical supported final daily-source observations;not time alone'
    p['calendar_rules']=dict(version='B491_NSE_2026_MECHANISM_COMPLETE_V1',circular='NSE/CMTR/76941',
        original_file=str(ROOT/'CMTR76941.pdf'),sha256='ce94ee1c54d98eccdf3c30fa0673ae2b6a49ea4ed4a72fb83d826f4359f71d58',
        superseding_notices='Require fresh official review at actual run;any changed dated mechanisms/session set needs a new separately hashed review')
    p['review_notes']=['Original source-method Top10fully invested differs from actual NSEadaptation90/10;retain actual frozen NSErule',
        'FutureOctober30/November data PENDING_FUTURE_DECISION_DATE,not failedengineering',
        'No new genuine record or approval created in B491;former B49revision2preserved',
        'Primary126matched-month terminal evaluation and180scheduled-month cap now wired;revision invalidation never fabricates alternativeprimarydata']
    return p


def current_protocol():
    index=OUT/'active_registry.json'
    if index.exists():
        ref=read(index)['protocol']
        if digest(ref['file'])!=ref['sha256']:raise ValueError('ACTIVE_REGISTRY_PROTOCOL_FILE_CHANGED')
        return read(ref['file'])
    f=OUT/'proposed_protocol_revision3.json'
    return read(f) if f.exists() else proposed_protocol()


def default_paths():
    index=OUT/'active_registry.json'
    if index.exists():
        refs=read(index)
        for name in ['config','calendar']:
            if digest(refs[name]['file'])!=refs[name]['sha256']:raise ValueError('ACTIVE_REGISTRY_DEFAULT_CHANGED')
        return refs['config']['file'],refs['calendar']['file']
    return str(OUT/'recorder_OFF.json'),str(OUT/'exchange_calendar.json')


def validate(p,expected):
    if sha(p)!=expected:raise ValueError('PROTOCOL_HASH_MISMATCH')
    old=old_protocol();validate_old(old,sha(old))
    if p['processing']['version']!=VERSION or p['processing']['base_protocol_hash']!=sha(old):raise ValueError('PROCESSING_VERSION_MISMATCH')
    for k in ['population','robustness_cohort','model','eligibility','schedule','ranking','analysis','top10']:
        if p[k]!=old[k]:raise ValueError('UNREVIEWED_SCIENTIFIC_OR_MODEL_CHANGE')
    if p['recorder']['state']!='OFF' or p['recorder']['activation_approved'] is not False:raise ValueError('PROTOCOL_IS_NOT_ACTIVATION_APPROVAL')
    if digest(p['calendar_rules']['original_file'])!=p['calendar_rules']['sha256']:raise ValueError('OFFICIAL_CIRCULAR_BYTES_CHANGED')
    for path,h in p['processing']['code_hashes'].items():
        if digest(path)!=h:raise ValueError('ADAPTER_PROCESSING_CODE_CHANGED')


def freeze():
    p=proposed_protocol();json_new(OUT/'proposed_protocol_revision3.json',p)
    cal=closed_calendar();json_new(OUT/'exchange_calendar.json',cal)
    json_new(OUT/'recorder_OFF.json',dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='OFF',
        namespace='REAL_OBSERVATION',protocol_file=str(OUT/'proposed_protocol_revision3.json'),
        protocol_sha256=digest(OUT/'proposed_protocol_revision3.json'),protocol_hash=sha(p),
        processing_hash=sha(p['processing']),ledger=p['recorder']['genuine_destination'],
        design_approval=None,passive_approval=None,first_signal=None,paused=True))
    json_new(OUT/'protocol_registration_receipt.json',dict(revision=3,protocol_hash=sha(p),processing_hash=sha(p['processing']),
        model_hash=p['model']['artifact_hash'],parent_revision2_hash=sha(old_protocol()),
        approved=False,activated=False,genuine_ledger_write=False,calendar_hash=sha(cal)))
    print('Proposed revision3 frozen;both approvals missing by design;recorder OFF;hash',sha(p))


def freeze_revision4():
    parent=read(OUT/'proposed_protocol_revision3.json');p=proposed_protocol()
    p.update(revision=4,supersedes_protocol_hash=sha(parent),
        amendment='Pre-approval safety repair: fresh calendar reviews;source-byte rechecks;admission and timestamp inside SQLite write lock;no scientific,model or weighting change')
    p['processing']['freshness_guards']='DECISION_AND_MATURITY_REVIEW_AFTER_COMPLETION_PLUS_EVALUATION_SOURCE_RECHECK_V1'
    p['review_notes']+=['Revision3 proposal and all its receipts preserved;three failing adversaries retained;no genuine sample observed']
    protocol=OUT/'proposed_protocol_revision4.json';calfile=OUT/'exchange_calendar_revision4.json';config=OUT/'recorder_OFF_revision4.json'
    json_new(protocol,p);cal=closed_calendar();json_new(calfile,cal)
    json_new(config,dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='OFF',namespace='REAL_OBSERVATION',
        protocol_file=str(protocol),protocol_sha256=digest(protocol),protocol_hash=sha(p),
        processing_hash=sha(p['processing']),ledger=p['recorder']['genuine_destination'],
        design_approval=None,passive_approval=None,first_signal=None,paused=True))
    json_new(OUT/'protocol_registration_receipt_v4.json',dict(revision=4,registered_at=p['registered_at'],protocol_hash=sha(p),
        processing_hash=sha(p['processing']),model_hash=p['model']['artifact_hash'],parent_revision3_hash=sha(parent),
        parent_revision2_hash=sha(old_protocol()),approved=False,activated=False,genuine_ledger_write=False,calendar_hash=sha(cal)))
    ref=lambda f:dict(file=str(f),sha256=digest(f))
    json_new(OUT/'active_registry.json',dict(schema_version='B491_LOCAL_PROPOSED_REGISTRY_V1',
        approval=False,activation=False,protocol=ref(protocol),config=ref(config),calendar=ref(calfile)))
    print('Proposed revision4 frozen;recorder OFF;hash',sha(p))


if __name__=='__main__':
    import sys
    freeze_revision4() if sys.argv[1:]==['revision4'] else freeze()
