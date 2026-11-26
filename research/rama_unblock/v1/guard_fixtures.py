"""Synthetic in-memory authorization probes. Never constructs a recorder/store."""
import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import MethodType

from research.safety_control_capture.adapter import SafetyRecorder
from research.prospective_b45.ledger import sha

SYNTHETIC_CLOCK='2040-01-02T10:00:00+05:30'


def fixture(tmp,*,qa=False,edit=None):
    """The qa flag is only an in-memory branch probe; no real destination exists.

    Actual base approval parser/checks run against SYNTHETIC_QA scratch bytes.
    Only _settings is replaced to prevent loading a genuine configuration.
    """
    tmp=Path(tmp);tmp.mkdir(parents=True,exist_ok=True)
    c=dict(mode='PASSIVE',paused=False,namespace='SYNTHETIC_QA',protocol_hash='a'*64,processing_hash='b'*64,
        ledger=str(tmp/'NEVER_CREATED.sqlite3'),first_signal='2040-02-01')
    p=dict(registered_at='2039-12-01T10:00:00+05:30',model=dict(artifact_hash='c'*64))
    common=dict(approved=True,namespace='SYNTHETIC_QA',protocol_hash=c['protocol_hash'],processing_hash=c['processing_hash'],
        model_hash=p['model']['artifact_hash'],ledger=c['ledger'],operator_instruction_ref='SYNTHETIC_NOT_OPERATOR_AUTHORITY')
    design=dict(common,kind='B491_DESIGN_APPROVAL',approved_at='2039-12-02T10:00:00+05:30')
    passive=dict(common,kind='B491_PASSIVE_ACTIVATION',approved_at='2039-12-03T10:00:00+05:30',
        mode='PASSIVE_ONLY',trading=False,first_signal=c['first_signal'],expires_at='2040-03-01T10:00:00+05:30')
    if edit:edit(c,p,design,passive)
    for key,value in [('design_approval',design),('passive_approval',passive)]:
        path=tmp/(key+'.json');path.write_text(json.dumps(value));import hashlib
        c[key]=dict(file=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    path=tmp/'synthetic_controls.json';path.write_text(json.dumps(c))
    obj=object.__new__(SafetyRecorder);obj.qa=qa;obj.path=path;obj.now=lambda:SYNTHETIC_CLOCK
    obj.protocol=p;obj.config=c
    def settings(self):
        self.config=json.loads(self.path.read_bytes());return self.config,p
    obj._settings=MethodType(settings,obj)
    return obj,c,p


def run_case(tmp,*,qa=False,edit=None,signal='2040-02-01'):
    obj,c,p=fixture(tmp,qa=qa,edit=edit)
    try:proof=obj._approved(signal);result=dict(allowed=True,reason=None,proof_source_count=len(proof))
    except (ValueError,PermissionError,KeyError) as ex:result=dict(allowed=False,reason=str(ex),exception=type(ex).__name__)
    assert not Path(c['ledger']).exists()
    result.update(synthetic_namespace=c['namespace'],recorder_constructor_called=False,ledger_created=False,
        flag_branch_only='qa=False is not a real-recorder instance' if not qa else 'QA proof check only')
    return result


def reproduce(out,tmp):
    from common import save,now
    rows=[]
    cases=[('synthetic_proofs_cannot_authorize_genuine_branch',False,None),
        ('scratch_QA_proofs_pass_base_checks',True,None),
        ('OFF_denies_before_inactive_guard',False,lambda c,p,d,a:c.update(mode='OFF')),
        ('scope_mismatch_denies',False,lambda c,p,d,a:a.update(processing_hash='d'*64)),
        ('expired_denies',False,lambda c,p,d,a:a.update(expires_at='2040-01-01T10:00:00+05:30')),
        ('start_mismatch_denies',False,lambda c,p,d,a:a.update(first_signal='2040-01-31'))]
    for name,qa,edit in cases:rows.append(dict(case=name,**run_case(Path(tmp)/name,qa=qa,edit=edit)))
    # Independent objects and files; no shared mutable recorder or runtime.
    with ThreadPoolExecutor(max_workers=4) as pool:
        concurrent=list(pool.map(lambda i:run_case(Path(tmp)/('concurrent_'+str(i))),range(12)))
    assert all(not r['allowed'] and r['reason']=='UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN' for r in concurrent)
    save(out/'guard_reproduction.json',dict(recorded_at_utc=now(),cases=rows,concurrent_denials=12,
        classification='DELIBERATE_AUTHORIZATION_BARRIER',technical_defect_identified=False,
        repair_implemented=False,accepted_candidate_changed=False,proof_base_stubbed=False,settings_only_synthetic=True,
        constructors=0,record_calls=0,write_calls=0,ledger_creation_calls=0,
        conclusion='DELIBERATELY_BLOCKED_BY_AUTHORIZATION'))
