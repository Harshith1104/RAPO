"""Test-namespace ONLY adapter to the unchanged transactional hash-chain ledger.

No enable-passive method, genuine-write method or broker/account dependency.
Future production integration requires a separate explicitly approved phase.
"""
from pathlib import Path
from research.prospective_b45.ledger import Ledger, sha
from .core import validate_protocol, make_candidate, mature


class DryRecorder:
    def __init__(self, ledger, protocol, protocol_hash):
        # Check before any write. A genuine Ledger, including readonly handle,
        # cannot enter this API regardless of operator flags.
        if not ledger.test: raise PermissionError('B49_DRY_RUN_NAMESPACE_REQUIRED')
        if getattr(ledger,'read_only',False): raise PermissionError('READ_ONLY_LEDGER')
        validate_protocol(protocol,protocol_hash)
        self.ledger=ledger; self.protocol=protocol; self.protocol_hash=protocol_hash

    def register(self):
        return self.ledger.append('DRY_PROTOCOL','DRY_PROTOCOL:'+self.protocol_hash,
                                  dict(protocol_hash=self.protocol_hash,recorder='OFF',genuine=False))

    def candidate(self,spec,calendar,returns,evidence,signal):
        validate_protocol(self.protocol,self.protocol_hash)
        if not any(e['kind']=='DRY_PROTOCOL' and e['payload']['protocol_hash']==self.protocol_hash for e in self.ledger.events()):
            raise ValueError('DRY_PROTOCOL_NOT_REGISTERED')
        key='DRY_CANDIDATE:'+self.protocol_hash+':'+signal
        events=self.ledger.events();head=events[-1]['record_hash']
        data=make_candidate(self.protocol,self.protocol_hash,spec,calendar,returns,evidence,
                            signal=signal,now=self.ledger.now())
        old=next((e for e in events if e['event_key']==key),None)
        if old:
            # Retry timestamps may differ; consumed inputs/evidence may NOT.
            a={k:v for k,v in old['payload'].items() if k!='generated_at'}
            b={k:v for k,v in data.items() if k!='generated_at'}
            if a!=b: raise ValueError('DECISION_ALREADY_COMMITTED_DIFFERENT_INPUTS')
            return old
        return self.ledger.append('DRY_CANDIDATE',key,data,expected_head=head)

    def attempt(self,*args,**kwargs):
        try: return self.candidate(*args,**kwargs)
        except ValueError as exc:
            # Only isolated test evidence is appended; genuine ledger untouched.
            return self.ledger.append('DRY_ABSTAIN','DRY_ABSTAIN:'+sha(dict(at=str(self.ledger.now()),reason=str(exc))),
                                      dict(reason=str(exc),genuine=False,recorder='OFF'))

    def outcome(self,candidate_hash,calendar,observations):
        validate_protocol(self.protocol,self.protocol_hash)
        events=self.ledger.events()
        pred=next((e for e in events if e['kind']=='DRY_CANDIDATE' and e['record_hash']==candidate_hash),None)
        if pred is None or pred['payload']['protocol_hash']!=self.protocol_hash: raise ValueError('UNKNOWN_DRY_CANDIDATE')
        result=mature(pred['payload'],calendar,observations,now=self.ledger.now())
        # Freeze primary censoring across later source revisions. New valid
        # receipts can be inspected as sensitivities, not selectively promoted.
        prior=[e for e in events if e['kind']=='DRY_OUTCOME' and e['payload']['candidate_hash']==candidate_hash]
        if prior:
            frozen={s:reason for e in prior for s,reason in e['payload']['censored'].items()}
            if any(s in result['returns'] for s in frozen):
                result.update(status='REVISION_SENSITIVITY_ONLY',metrics=None,top10_return_NON_EXECUTABLE=None,
                              primary_censoring_preserved=frozen)
        data=dict(candidate_hash=candidate_hash,**result)
        return self.ledger.append('DRY_OUTCOME','DRY_OUTCOME:'+candidate_hash+':'+sha(data),data,
                                  expected_head=events[-1]['record_hash'])

    def status(self):
        events=self.ledger.events()
        return dict(recorder='OFF',namespace='DRY_RUN',genuine_predictions=0,genuine_outcomes=0,
                    candidates=sum(e['kind']=='DRY_CANDIDATE' for e in events),
                    outcomes=sum(e['kind']=='DRY_OUTCOME' for e in events),
                    head=events[-1]['record_hash'] if events else '0'*64,trading=False)
