"""Versioned evaluation receipts; calculation never promises latest-head CURRENT.

Metrics are derived from a detached, chain-verified event prefix by unchanged
scientific functions. Source files are checked, not parsed into new labels.
Pre/post byte observations and a final head read detect changes or unavailable
validation. Such results suppress current metrics and require explicit retry.
The immutable terminal primary remains historical data, never rewritten.
"""
import copy
import sqlite3
from pathlib import Path

from research.prospective_b45.ledger import sha, instant
from research.safety_stabilization import adapter as inherited
from research.safety_b495.operations import observed
from .binding import VERSION


class EvaluationSnapshotUnavailable(RuntimeError):
    def __init__(self,reason):
        super().__init__('EVALUATION_SNAPSHOT_UNAVAILABLE_RETRY:'+reason)
        self.retry_required=True
        self.business_success_claimed=False


def head(events):
    return events[-1]['record_hash'] if events else '0'*64


def dependencies(events,config,protocol,config_hash):
    bindings={}
    def add(path,expected):
        bindings.setdefault(str(Path(path).absolute()),set()).add(expected)
    for event in events:
        q=event['payload']
        if q.get('protocol_hash')!=config['protocol_hash']:continue
        for field in ['source_hashes','source_versions']:
            for path,expected in q.get(field,{}).items():add(path,expected)
    add(config['protocol_file'],config['protocol_sha256'])
    add(config['_configuration_file'],config_hash)
    add(protocol['model']['file'],protocol['model']['file_sha256'])
    # The executing processing graph is also part of the evidence boundary.
    from .binding import ROOT
    for field in ['code_hashes','data_hashes']:
        for path,expected in protocol['processing'][field].items():add(ROOT/path,expected)
    return {path:sorted(values) for path,values in sorted(bindings.items())}


def observe(bindings):
    return {path:observed(path)['sha256'] for path in bindings}


def suppress(result):
    for field in ['mean_ridge_ic','mean_momentum_ic','mean_delta_ic','formal_inference']:
        result[field]=None
    result['nonoverlap_sensitivity']=[]
    for row in result.get('dates',[]):
        for field in ['metrics','secondary16','top10_NON_EXECUTABLE']:
            row[field]=None
        row['unscorable_reason']='EVALUATION_SNAPSHOT_REQUIRES_RETRY'
    result['primary_decision']='REQUIRES_REVISIONED_REVIEW_NO_REOPENING' if result.get('frozen_primary') else 'EVALUATION_SNAPSHOT_REQUIRES_RETRY'


def snapshot_evaluate(adapter,calendar):
    try:
        adapter._settings()
        c=copy.deepcopy(adapter.config);p=copy.deepcopy(adapter.protocol)
        c['_configuration_file']=str(adapter.path.absolute())
        control_hash=adapter.config_hash
        when=instant(adapter.now()).isoformat();cal=copy.deepcopy(calendar)
        events=copy.deepcopy(adapter._events())
        bound=dependencies(events,c,p,control_hash)
        before=observe(bound)
    except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,AttributeError) as ex:
        raise EvaluationSnapshotUnavailable(type(ex).__name__+':'+str(ex)) from ex
    identity=dict(schema_version='RAMA_EVALUATION_SNAPSHOT_V1',processing_version=VERSION,
        protocol_hash=c['protocol_hash'],processing_hash=c['processing_hash'],namespace=c['namespace'],
        ledger_head=head(events),ledger_events=len(events),ledger_event_prefix_sha256=sha(events),
        ledger_file=str(Path(c['ledger']).absolute()),evaluated_at=when,calendar_hash=sha(cal),configuration_hash=control_hash,
        input_dependency_bindings=bound,input_dependency_fingerprint=sha(bound),
        observed_dependencies=before,observed_dependency_fingerprint=sha(before))
    snapshot_id=sha(identity)
    try:
        # Keep the inherited scientific calculation boundary visible to the
        # original unchanged independent interleaving adversary.
        result=inherited.evaluate(copy.deepcopy(events),p,c['protocol_hash'],now=instant(when),
            namespace=c['namespace'],first_signal=c.get('first_signal'),calendar=cal)
    except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,AttributeError) as ex:
        raise EvaluationSnapshotUnavailable('CALCULATION:'+type(ex).__name__+':'+str(ex)) from ex
    reasons=[]
    if any(len(expected)!=1 or before[path] not in expected for path,expected in bound.items()):
        reasons.append('INPUT_EVIDENCE_INVALID_OR_UNAVAILABLE_AT_CAPTURE')
    after=None;validated_head=None
    try:
        after=observe(bound)
        if after!=before:reasons.append('INPUT_DEPENDENCIES_CHANGED_DURING_CALCULATION')
        if any(len(expected)!=1 or after[path] not in expected for path,expected in bound.items()):
            reasons.append('INPUT_EVIDENCE_INVALID_OR_UNAVAILABLE_AT_VALIDATION')
        validated_head=head(adapter._events())
        if validated_head!=identity['ledger_head']:reasons.append('LEDGER_ADVANCED_DURING_CALCULATION')
    except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,AttributeError):
        reasons.append('VALIDATION_UNAVAILABLE_RETRY')
    # No check can promise nothing changes after its observation. This API
    # NEVER labels a result as unqualified CURRENT, even on a quiet ledger.
    result=copy.deepcopy(result)
    if reasons:suppress(result)
    result.update(view='STALE_OR_INVALID_REQUIRES_RETRY' if reasons else 'HISTORICAL_AS_OF_LEDGER_HEAD',
        as_of_ledger_head=identity['ledger_head'],evaluation_snapshot_id=snapshot_id,evaluation_snapshot=identity,
        evaluation_state='REQUIRES_RETRY' if reasons else 'CONSISTENT_IDENTIFIED_SNAPSHOT',retry_required=bool(reasons),
        evaluation_validation=dict(reasons=reasons,validated_ledger_head=validated_head,
            observed_dependencies_after=after,observed_dependency_fingerprint_after=sha(after) if after is not None else None,
            valid_only_for_identified_snapshot=True,no_latest_head_promise=True),
        frozen_primary_scope='IMMUTABLE_HISTORICAL_TERMINAL_SNAPSHOT' if result.get('frozen_primary') else None,
        independent_acceptance='NOT_CLAIMED_PENDING_ONE_BOUNDED_CHECK')
    # Self-verifying content receipt, not a signature or source-authenticity proof.
    result['evaluation_result_sha256']=sha(result)
    return result


def verify_receipt(result,events=None):
    identity=result['evaluation_snapshot']
    if sha(identity)!=result['evaluation_snapshot_id']:raise ValueError('EVALUATION_SNAPSHOT_ID_MISMATCH')
    if result['as_of_ledger_head']!=identity['ledger_head']:raise ValueError('EVALUATION_LEDGER_HEAD_MISMATCH')
    if sha({k:v for k,v in result.items() if k!='evaluation_result_sha256'})!=result['evaluation_result_sha256']:raise ValueError('EVALUATION_RESULT_HASH_MISMATCH')
    if sha(identity['input_dependency_bindings'])!=identity['input_dependency_fingerprint']:raise ValueError('EVALUATION_DEPENDENCY_FINGERPRINT_MISMATCH')
    if sha(identity['observed_dependencies'])!=identity['observed_dependency_fingerprint']:raise ValueError('EVALUATION_OBSERVATION_FINGERPRINT_MISMATCH')
    if events is not None:
        count=identity['ledger_events'];prefix=events[:count]
        if len(prefix)!=count or head(prefix)!=identity['ledger_head'] or sha(prefix)!=identity['ledger_event_prefix_sha256']:
            raise ValueError('EVALUATION_LEDGER_PREFIX_MISMATCH')
    return True
