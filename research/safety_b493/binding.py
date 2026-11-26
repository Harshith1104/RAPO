"""Separate candidate binding; never rewrite or activate registered revision4."""
import ast
import copy
import importlib.util
import importlib.metadata
import json
import platform
import sqlite3
from functools import lru_cache
from pathlib import Path
from research.monthly_b491.evidence import ROOT
from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import sha,clock

OUT=ROOT/'outputs/b4_9_3/v1'
PARENT=ROOT/'outputs/b4_9_1/v1/proposed_protocol_revision4.json'
VERSION='B493_SAFETY_CANDIDATE_V1'
SCIENCE=('question','population','robustness_cohort','model','eligibility','schedule','outcome','ranking','analysis','top10')
DATA=['outputs/b4_9_1/v1/proposed_protocol_revision4.json','outputs/b4_9_1/v1/active_registry.json',
    'outputs/b4_9_1/v1/exchange_calendar_revision4.json','outputs/b4_9/v1/active_registration.json',
    'outputs/b4_9/v1/registered_protocol_v2.json','outputs/b4_6/v2/official/CMTR71775.json',
    'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json',
    'outputs/b4_3/v2/models/ridge_2023.json','CMTR76941.pdf']


def read(path):return json.loads(Path(path).read_text())


@lru_cache(maxsize=1)
def closure():
    """Local import-graph closure, including package initialization.

    Imported modules can change globals at import time, so their source is a
    material dependency even when only one constant/helper is used. No UI,
    tests, caches, runtime evidence, secrets or output seal is included.
    """
    pending=['research.safety_b493.'+m for m in ['binding','adapter','semantics','calendar','lifecycle','evaluation','commit']]
    seen=set();files=set()
    while pending:
        name=pending.pop()
        if name in seen:continue
        seen.add(name);base=ROOT.joinpath(*name.split('.'))
        f=base.with_suffix('.py') if base.with_suffix('.py').is_file() else base/'__init__.py'
        if not f.is_file():continue
        files.add(f)
        parts=name.split('.')
        for i in range(1,len(parts)):
            init=ROOT.joinpath(*parts[:i])/'__init__.py'
            if init.is_file():pending.append('.'.join(parts[:i]))
        package=name if f.name=='__init__.py' else name.rsplit('.',1)[0]
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node,ast.Import):names=[v.name for v in node.names]
            elif isinstance(node,ast.ImportFrom):
                module=importlib.util.resolve_name('.'*node.level+(node.module or ''),package) if node.level else node.module
                names=[module]+[module+'.'+v.name for v in node.names if v.name!='*']
            else:continue
            pending.extend(n for n in names if n and n.split('.')[0] in ('research','research_pipeline','paper_trading'))
    # Cached structure only. EVERY pinned byte is still rehashed on EVERY
    # validation; adding an import changes a pinned file and therefore rejects.
    return tuple(sorted(str(f.relative_to(ROOT)) for f in files))


def versions():
    return dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,
        **{n:importlib.metadata.version(n) for n in ['numpy','pandas','scipy']})


def candidate():
    parent=read(PARENT);p=copy.deepcopy(parent)
    p.update(schema_version='B493_INACTIVE_CANDIDATE_V1',revision=5,registered_at=clock().isoformat(),
        status='CANDIDATE_REQUIRES_NEW_REGISTRATION_AND_SEPARATE_APPROVAL',supersedes_protocol_hash=sha(parent))
    p['processing']=dict(version=VERSION,parent_processing_hash=sha(parent['processing']),
        code_hashes={f:digest(ROOT/f) for f in closure()},library_versions=versions(),
        data_hashes={f:digest(ROOT/f) for f in DATA},
        compatibility='Scientific definitions and frozen scoring unchanged;seven safety repairs only',
        mutable_evidence='New hash-bound receipt snapshots and scoped correction assessments,never repin code from new data')
    p['safety_candidate']=dict(registered=False,approved=False,activation=False,
        legacy_revision4_preserved=True,findings=['B492-F0'+str(i) for i in range(1,8)])
    return p


def validate(p,expected):
    if sha(p)!=expected:raise ValueError('PROTOCOL_HASH_MISMATCH')
    parent=read(PARENT)
    if p['revision']!=5 or p['processing']['version']!=VERSION or p['supersedes_protocol_hash']!=sha(parent):raise ValueError('CANDIDATE_BINDING_MISMATCH')
    if any(p[k]!=parent[k] for k in SCIENCE):raise ValueError('FROZEN_SCIENTIFIC_DEFINITION_CHANGED')
    if p['recorder']!=parent['recorder'] or p['safety_candidate']['registered'] or p['safety_candidate']['approved'] or p['safety_candidate']['activation']:
        raise PermissionError('CANDIDATE_CANNOT_APPROVE_OR_ACTIVATE')
    pins=p['processing']['code_hashes']
    if set(pins)!=set(closure()):raise ValueError('RUNTIME_DEPENDENCY_CLOSURE_CHANGED')
    if any(digest(ROOT/f)!=h for f,h in pins.items()):raise ValueError('RUNTIME_DEPENDENCY_HASH_CHANGED')
    if set(p['processing']['data_hashes'])!=set(DATA) or any(digest(ROOT/f)!=h for f,h in p['processing']['data_hashes'].items()):raise ValueError('IMMUTABLE_PROCESSING_DATA_CHANGED')
    if versions()!=p['processing']['library_versions']:raise ValueError('RUNTIME_LIBRARY_VERSION_CHANGED')
    if digest(p['model']['file'])!=p['model']['file_sha256']:raise ValueError('FROZEN_MODEL_CHANGED')


def freeze():
    p=candidate();f=OUT/'candidate_protocol_revision5.json';json_new(f,p)
    json_new(OUT/'candidate_recorder_OFF.json',dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='OFF',paused=True,
        namespace='REAL_OBSERVATION',protocol_file=str(f),protocol_sha256=digest(f),protocol_hash=sha(p),
        processing_hash=sha(p['processing']),ledger=p['recorder']['genuine_destination'],
        design_approval=None,passive_approval=None,first_signal=None,review_ack=None))
    json_new(OUT/'candidate_binding_receipt.json',dict(protocol_hash=sha(p),processing_hash=sha(p['processing']),
        model_hash=p['model']['artifact_hash'],parent_protocol_hash=sha(read(PARENT)),registered=False,
        approval='NOT_GRANTED',recorder='OFF',new_registration='REQUIRED',independent_safety_acceptance='PENDING_RE_AUDIT'))


if __name__=='__main__':freeze()
