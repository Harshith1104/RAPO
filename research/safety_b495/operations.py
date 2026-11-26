"""Durable operational intent/recovery; never authorizes a business append."""
from contextvars import ContextVar
from pathlib import Path
import json
from research.prospective_b45.ledger import sha
from research.nse_data_recovery.controls import digest

ACTIVE=ContextVar('b495_operation',default=None)


class AuditRejection(ValueError):
    def __init__(self,reason,*,operation_id,receipt_hash):
        super().__init__(reason);self.operation_id=operation_id;self.receipt_hash=receipt_hash
        self.audit_state='DURABLE_REJECTION';self.durable=True


class PersistenceUnresolved(RuntimeError):
    def __init__(self,reason,*,operation_id,intent_persisted):
        super().__init__('SAFETY_STORAGE_UNRESOLVED:'+reason)
        self.operation_id=operation_id;self.intent_persisted=intent_persisted;self.durable=False
        self.audit_state='UNRESOLVED_REQUIRES_EXPLICIT_RECOVERY';self.business_success_claimed=False
        self.business_outcome='UNKNOWN_UNTIL_READ_RECOVERY'


def observed(path):
    if path is None:return None
    try:f=Path(path)
    except TypeError:return dict(file='INVALID_REFERENCE_TYPE',sha256='UNAVAILABLE')
    if f.name.startswith('.env') or f.is_symlink():return dict(file=str(f.absolute()),sha256='FORBIDDEN_SOURCE_PATH')
    try:return dict(file=str(f.resolve()),sha256=digest(f))
    except OSError:return dict(file=str(f.resolve()),sha256='UNAVAILABLE')


def request(adapter,phase,target,calendar,bundle):
    dependencies={}
    def observe(f):
        value=observed(f)
        if value is not None:dependencies[value['file']]=value['sha256']
        return value
    def document(f):
        value=observe(f)
        if value['sha256'] in ['UNAVAILABLE','FORBIDDEN_SOURCE_PATH']:return {}
        try:
            parsed=json.loads(Path(f).read_text());return parsed if isinstance(parsed,dict) else {}
        except (ValueError,OSError):return {}
    sequence=lambda value:value if isinstance(value,list) else []
    if bundle is not None:
        manifest=document(bundle)
        review=manifest.get('review',{});review=review if isinstance(review,dict) else {}
        if review.get('file'):
            body=document(review['file'])
            for ref in sequence(body.get('source_refs',[])):
                if isinstance(ref,dict) and ref.get('file'):observe(ref['file'])
        for series in sequence(manifest.get('series',[])):
            if not isinstance(series,dict):continue
            for ref in sequence(series.get('receipts',[]))+sequence(series.get('history_receipts',[])):
                if isinstance(ref,dict) and ref.get('file'):
                    meta=document(ref['file'])
                    if meta.get('payload_file'):observe(meta['payload_file'])
    data=dict(protocol_hash=adapter.config['protocol_hash'],phase=phase,target=target,
        calendar_hash=sha(calendar) if calendar is not None else None,bundle=observed(bundle),
        observed_dependencies=dependencies,control_hash=adapter.config_hash,processing_hash=adapter.config['processing_hash'])
    return data|dict(operation_id=sha(data))


def recovered(events,result):
    q=result['payload'];disposition=q['disposition']
    if disposition=='REJECTED_EXCEPTION':raise AuditRejection(q['reason'],operation_id=q['operation_id'],receipt_hash=q['receipt_hash'])
    if 'response' in q:return q['response']
    event=next(e for e in events if e['record_hash']==q['receipt_hash'])
    if disposition=='ABSTAIN':return dict(status='ABSTAIN',reason=event['payload']['reason'],recorded=False,operational_receipt_hash=event['record_hash'])
    if disposition=='ASSESSMENT_REJECTED':return dict(status='ASSESSMENT_REJECTED',reason=event['payload']['reason'],metrics=None,recorded=False,audit_receipt_hash=event['record_hash'])
    return event
