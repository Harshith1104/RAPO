"""Immutable candidate7 proposal; existing registrations are never rewritten."""
import ast
import copy
import importlib.util
import json
from functools import lru_cache
from pathlib import Path
from research.safety_b495.binding import ROOT,DATA as PRIOR_DATA,SCIENCE
from research.safety_b493.binding import versions
from research.prospective_b45.ledger import sha,clock
from research.nse_data_recovery.controls import digest,json_new

OUT=ROOT/'outputs/b4_9_stabilization/v1'
PARENT=ROOT/'outputs/b4_9_5/v1/candidate_protocol_revision6.json'
VERSION='RAMA_RANK_STABILIZATION_CANDIDATE7_V1'
DATA=tuple(PRIOR_DATA)+('outputs/b4_9_5/v1/candidate_protocol_revision6.json',)


def read(p):return json.loads(Path(p).read_text())


@lru_cache(maxsize=1)
def closure():
    todo=['research.safety_stabilization.'+x for x in ['binding','adapter','finality','dependencies','storage']]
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
    return tuple(sorted(files))


def candidate():
    parent=read(PARENT);p=copy.deepcopy(parent)
    p.update(schema_version='STABILIZATION_INACTIVE_CANDIDATE7_V1',revision=7,registered_at=clock().isoformat(),
        status='INACTIVE_UNREGISTERED_CANDIDATE_REQUIRES_NEW_BINDING_AND_APPROVAL',supersedes_protocol_hash=sha(parent))
    p['processing']=dict(version=VERSION,parent_processing_hash=sha(parent['processing']),
        code_hashes={f:digest(ROOT/f) for f in closure()},data_hashes={f:digest(ROOT/f) for f in DATA},library_versions=versions(),
        fixes=['A1_ALL_CONSUMED_SOURCE_FINALITY','A2_INDIVIDUAL_POSITIVE_CORRECTIONS','A3_CURRENT_BATCH_VIEWS','A4_TRUTHFUL_INTENT_RECOVERY','A5_ATOMIC_NAMESPACE_BINDING'],
        scientific_definitions_changed=False)
    p['safety_candidate'].update(registered=False,approved=False,activation=False,revision6_preserved=True)
    return p


def validate(p,expected):
    if sha(p)!=expected:raise ValueError('PROTOCOL_HASH_MISMATCH')
    parent=read(PARENT)
    if p['revision']!=7 or p['processing']['version']!=VERSION or p['supersedes_protocol_hash']!=sha(parent):raise ValueError('CANDIDATE_BINDING_MISMATCH')
    if any(p[k]!=parent[k] for k in SCIENCE) or p['recorder']!=parent['recorder']:raise ValueError('FROZEN_DEFINITION_CHANGED')
    if any(p['safety_candidate'][k] for k in ['registered','approved','activation']):raise PermissionError('CANDIDATE_CANNOT_AUTHORIZE')
    pins=p['processing']['code_hashes']
    if set(pins)!=set(closure()):raise ValueError('RUNTIME_DEPENDENCY_CLOSURE_CHANGED')
    if any(digest(ROOT/f)!=h for f,h in pins.items()):raise ValueError('RUNTIME_DEPENDENCY_HASH_CHANGED')
    if set(p['processing']['data_hashes'])!=set(DATA) or any(digest(ROOT/f)!=h for f,h in p['processing']['data_hashes'].items()):raise ValueError('IMMUTABLE_PROCESSING_DATA_CHANGED')
    if versions()!=p['processing']['library_versions']:raise ValueError('RUNTIME_LIBRARY_VERSION_CHANGED')
    if digest(p['model']['file'])!=p['model']['file_sha256']:raise ValueError('FROZEN_MODEL_CHANGED')


def freeze():
    p=candidate();f=OUT/'candidate_protocol_revision7.json';json_new(f,p)
    json_new(OUT/'candidate_recorder_OFF.json',dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='OFF',paused=True,
        namespace='REAL_OBSERVATION',protocol_file=str(f),protocol_sha256=digest(f),protocol_hash=sha(p),processing_hash=sha(p['processing']),
        ledger=p['recorder']['genuine_destination'],design_approval=None,passive_approval=None,first_signal=None,review_ack=None))
    json_new(OUT/'candidate_binding_receipt.json',dict(protocol_hash=sha(p),processing_hash=sha(p['processing']),
        model_hash=p['model']['artifact_hash'],parent_hash=sha(read(PARENT)),registered=False,approved=False,recorder='OFF',
        safety_acceptance='PENDING_INDEPENDENT_RE_AUDIT',new_registration='REQUIRED_NOT_PERFORMED'))


if __name__=='__main__':freeze()
