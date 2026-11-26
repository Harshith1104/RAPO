"""One additive candidate9 proposal; prior candidate8/registrations stay intact."""
import copy
from pathlib import Path

from research.safety_snapshot.binding import ROOT,DATA as PRIOR_DATA,SCIENCE,read,closure as prior_closure
from research.safety_b493.binding import versions
from research.prospective_b45.ledger import sha,clock
from research.nse_data_recovery.controls import digest,json_new

OUT=ROOT/'outputs/rama_rank_control_capture_repair/v1'
PARENT=ROOT/'outputs/rama_rank_snapshot_repair/v1/candidate_protocol_revision8.json'
VERSION='RAMA_RANK_CAPTURED_CONTROL_CANDIDATE9_V1'
DATA=tuple(PRIOR_DATA)+('outputs/rama_rank_snapshot_repair/v1/candidate_protocol_revision8.json',)
NEW_CODE=tuple('research/safety_control_capture/'+n+'.py' for n in ['__init__','adapter','evaluation','binding'])


def closure():
    # These four modules add only stdlib imports and the already bound candidate8
    # graph. The exact union is pinned; no parent implementation is rewritten.
    return tuple(sorted(set(prior_closure())|set(NEW_CODE)))


def candidate():
    parent=read(PARENT);p=copy.deepcopy(parent)
    p.update(schema_version='CAPTURED_CONTROL_INACTIVE_CANDIDATE9_V1',revision=9,registered_at=clock().isoformat(),
        status='INACTIVE_UNREGISTERED_CANDIDATE_REQUIRES_NEW_BINDING_AND_APPROVAL',supersedes_protocol_hash=sha(parent))
    p['processing']=dict(version=VERSION,parent_processing_hash=sha(parent['processing']),
        code_hashes={f:digest(ROOT/f) for f in closure()},data_hashes={f:digest(ROOT/f) for f in DATA},library_versions=versions(),
        fixes=['C8_ACCEPT_01_SAME_BUFFER_CONFIGURATION_PARSE_AND_HASH'],scientific_definitions_changed=False,
        evaluation_read_contract='Candidate8 ledger/evidence snapshot semantics; captured operator/protocol bytes and exact effective controls; independent live return validation; no unqualified CURRENT result')
    p['safety_candidate'].update(registered=False,approved=False,activation=False,revision8_preserved=True)
    return p


def validate(p,expected):
    if sha(p)!=expected:raise ValueError('PROTOCOL_HASH_MISMATCH')
    parent=read(PARENT)
    if p['revision']!=9 or p['processing']['version']!=VERSION or p['supersedes_protocol_hash']!=sha(parent):raise ValueError('CANDIDATE_BINDING_MISMATCH')
    if any(p[k]!=parent[k] for k in SCIENCE) or p['recorder']!=parent['recorder']:raise ValueError('FROZEN_DEFINITION_CHANGED')
    if any(p['safety_candidate'][k] for k in ['registered','approved','activation']):raise PermissionError('CANDIDATE_CANNOT_AUTHORIZE')
    pins=p['processing']['code_hashes']
    if set(pins)!=set(closure()):raise ValueError('RUNTIME_DEPENDENCY_CLOSURE_CHANGED')
    if any(digest(ROOT/f)!=h for f,h in pins.items()):raise ValueError('RUNTIME_DEPENDENCY_HASH_CHANGED')
    if set(p['processing']['data_hashes'])!=set(DATA) or any(digest(ROOT/f)!=h for f,h in p['processing']['data_hashes'].items()):raise ValueError('IMMUTABLE_PROCESSING_DATA_CHANGED')
    if versions()!=p['processing']['library_versions']:raise ValueError('RUNTIME_LIBRARY_VERSION_CHANGED')
    if digest(p['model']['file'])!=p['model']['file_sha256']:raise ValueError('FROZEN_MODEL_CHANGED')


def freeze():
    p=candidate();path=OUT/'candidate_protocol_revision9.json';json_new(path,p)
    json_new(OUT/'candidate_recorder_OFF.json',dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='OFF',paused=True,
        namespace='REAL_OBSERVATION',protocol_file=str(path),protocol_sha256=digest(path),protocol_hash=sha(p),processing_hash=sha(p['processing']),
        ledger=p['recorder']['genuine_destination'],design_approval=None,passive_approval=None,first_signal=None,review_ack=None))
    json_new(OUT/'candidate_binding_receipt.json',dict(protocol_hash=sha(p),processing_hash=sha(p['processing']),
        parent8_hash=sha(read(PARENT)),registered=False,approved=False,activated=False,recorder='OFF_PAUSED',independent_acceptance='NOT_CLAIMED'))


if __name__=='__main__':freeze()
