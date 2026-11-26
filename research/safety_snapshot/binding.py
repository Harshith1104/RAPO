"""Additive revision8 binding; candidate7 and registered science are immutable."""
import ast
import copy
import importlib.util
from functools import lru_cache
from pathlib import Path

from research.safety_stabilization.binding import ROOT, DATA as PRIOR_DATA, SCIENCE, read
from research.safety_b493.binding import versions
from research.prospective_b45.ledger import sha, clock
from research.nse_data_recovery.controls import digest, json_new

OUT = ROOT/'outputs/rama_rank_snapshot_repair/v1'
PARENT = ROOT/'outputs/b4_9_stabilization/v1/candidate_protocol_revision7.json'
VERSION = 'RAMA_RANK_EVALUATION_SNAPSHOT_CANDIDATE8_V1'
DATA = tuple(PRIOR_DATA)+('outputs/b4_9_stabilization/v1/candidate_protocol_revision7.json',)


@lru_cache(maxsize=1)
def closure():
    todo=['research.safety_snapshot.'+n for n in ['binding','adapter','evaluation']]
    seen=set();files=set()
    while todo:
        name=todo.pop()
        if name in seen:continue
        seen.add(name);base=ROOT.joinpath(*name.split('.'))
        path=base/'__init__.py' if (base/'__init__.py').is_file() else base.with_suffix('.py')
        if not path.is_file():continue
        files.add(str(path.relative_to(ROOT)))
        package=name if path.name=='__init__.py' else name.rsplit('.',1)[0]
        for i in range(1,len(name.split('.'))):todo.append('.'.join(name.split('.')[:i]))
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node,ast.Import):todo.extend(x.name for x in node.names)
            elif isinstance(node,ast.ImportFrom):
                full=importlib.util.resolve_name('.'*node.level+(node.module or ''),package) if node.level else node.module
                if full:todo.extend([full]+[full+'.'+x.name for x in node.names if x.name!='*'])
    return tuple(sorted(files))


def candidate():
    parent=read(PARENT);p=copy.deepcopy(parent)
    p.update(schema_version='SNAPSHOT_INACTIVE_CANDIDATE8_V1',revision=8,registered_at=clock().isoformat(),
             status='INACTIVE_UNREGISTERED_CANDIDATE_REQUIRES_NEW_BINDING_AND_APPROVAL',supersedes_protocol_hash=sha(parent))
    p['processing']=dict(version=VERSION,parent_processing_hash=sha(parent['processing']),
        code_hashes={f:digest(ROOT/f) for f in closure()},data_hashes={f:digest(ROOT/f) for f in DATA},library_versions=versions(),
        fixes=['C7_ACCEPT_01_VERSION_BOUND_EVALUATION_SNAPSHOT'],scientific_definitions_changed=False,
        evaluation_read_contract='Always historical-as-of identified snapshot; pre/post evidence and head checks; changes suppress current metrics and require retry; no implicit cache; no terminal mutation')
    p['safety_candidate'].update(registered=False,approved=False,activation=False,revision7_preserved=True)
    return p


def validate(p,expected):
    if sha(p)!=expected:raise ValueError('PROTOCOL_HASH_MISMATCH')
    parent=read(PARENT)
    if p['revision']!=8 or p['processing']['version']!=VERSION or p['supersedes_protocol_hash']!=sha(parent):raise ValueError('CANDIDATE_BINDING_MISMATCH')
    if any(p[k]!=parent[k] for k in SCIENCE) or p['recorder']!=parent['recorder']:raise ValueError('FROZEN_DEFINITION_CHANGED')
    if any(p['safety_candidate'][k] for k in ['registered','approved','activation']):raise PermissionError('CANDIDATE_CANNOT_AUTHORIZE')
    pins=p['processing']['code_hashes']
    if set(pins)!=set(closure()):raise ValueError('RUNTIME_DEPENDENCY_CLOSURE_CHANGED')
    if any(digest(ROOT/f)!=h for f,h in pins.items()):raise ValueError('RUNTIME_DEPENDENCY_HASH_CHANGED')
    if set(p['processing']['data_hashes'])!=set(DATA) or any(digest(ROOT/f)!=h for f,h in p['processing']['data_hashes'].items()):raise ValueError('IMMUTABLE_PROCESSING_DATA_CHANGED')
    if versions()!=p['processing']['library_versions']:raise ValueError('RUNTIME_LIBRARY_VERSION_CHANGED')
    if digest(p['model']['file'])!=p['model']['file_sha256']:raise ValueError('FROZEN_MODEL_CHANGED')


def freeze():
    p=candidate();path=OUT/'candidate_protocol_revision8.json';json_new(path,p)
    json_new(OUT/'candidate_recorder_OFF.json',dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='OFF',paused=True,
        namespace='REAL_OBSERVATION',protocol_file=str(path),protocol_sha256=digest(path),protocol_hash=sha(p),processing_hash=sha(p['processing']),
        ledger=p['recorder']['genuine_destination'],design_approval=None,passive_approval=None,first_signal=None,review_ack=None))
    json_new(OUT/'candidate_binding_receipt.json',dict(protocol_hash=sha(p),processing_hash=sha(p['processing']),
        parent_hash=sha(read(PARENT)),registered=False,approved=False,activation=False,recorder='OFF',
        independent_safety_acceptance='NOT_CLAIMED_PENDING_ONE_BOUNDED_CHECK'))


if __name__=='__main__':freeze()
