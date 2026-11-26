"""Inactive candidate safety layer. All executions in this phase are isolated QA.

The sealed old adapter remains intact. Frozen scoring and label arithmetic are
reused, not refitted or redefined. Real writes additionally refuse this still
unregistered candidate, irrespective of fabricated config/approval values.
"""
import copy
from pathlib import Path
from research.monthly_b491.adapter import MonthlyRecorder as Parent
from research.monthly_b491.ingress import load_snapshot,load_ref
from research.monthly_b491.calendar import ready_after,stable_final_pair
from research.prospective_b45.ledger import Ledger,instant,sha
from research.protocol_b49.core import mature
from research.nse_data_recovery.controls import digest
from .binding import ROOT,read,validate,VERSION
from .calendar import window,for_candidate
from .semantics import dependencies,compare_dependencies,supported
from .lifecycle import scoped,slot_number,accounting,terminal_payload,terminal_event
from .commit import transact
from .evaluation import evaluate


class SafetyRecorder(Parent):
    def _settings(self):
        c=read(self.path);self.config_hash=digest(self.path)
        if c['schema_version']!='B491_OPERATOR_CONFIG_V1' or c['namespace']!=('SYNTHETIC_QA' if self.qa else 'REAL_OBSERVATION'):raise PermissionError('CONFIG_NAMESPACE_OR_VERSION')
        f=Path(c['protocol_file'])
        if f.name.startswith('.env') or digest(f)!=c['protocol_sha256']:raise ValueError('PROTOCOL_FILE_CHANGED')
        p=read(f);validate(p,c['protocol_hash'])
        if sha(p['processing'])!=c['processing_hash']:raise ValueError('PROCESSING_HASH_MISMATCH')
        target=Path(c['ledger']).resolve();runtime=(ROOT/'paper_trading/runtime').resolve()
        if self.qa and target.is_relative_to(runtime):raise PermissionError('QA_CANNOT_TARGET_EXISTING_RUNTIME')
        if not self.qa and target!=Path(p['recorder']['genuine_destination']).resolve():raise PermissionError('WRONG_GENUINE_DESTINATION')
        self.config,self.protocol=c,p;return c,p

    def _approved(self,signal=None):
        proof=super()._approved(signal)
        activation=load_ref(self.config['passive_approval'],{})
        if activation.get('first_signal')!=self.config.get('first_signal'):raise PermissionError('EXPERIMENT_START_MUST_MATCH_ACTIVATION_SCOPE')
        if not self.qa:raise PermissionError('UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN')
        return proof

    def _own(self):return scoped(self._events(),self.config['protocol_hash'])

    def _write(self,kind,key,data,*,calendar=None,source_hashes=None):
        proof=self._approved(data.get('signal_session'));c,p=self.config,self.protocol
        data=copy.deepcopy(data);data.update(protocol_hash=c['protocol_hash'],namespace=c['namespace'],genuine=not self.qa,
            model_hash=p['model']['artifact_hash'],processing_hash=c['processing_hash'],approval_source_hashes=proof)
        first=c['first_signal']
        if not first:raise PermissionError('EXPERIMENT_START_NOT_AUTHORIZED')
        def guard(events):
            if self._approved(data.get('signal_session'))!=proof:raise PermissionError('APPROVAL_CHANGED_DURING_BUILD')
            own=scoped(events,c['protocol_hash'])
            if any(e['kind']=='B493_START' and e['payload']['first_signal']!=first for e in own):raise ValueError('EXPERIMENT_START_CHANGED')
            if any(digest(f)!=h for f,h in (source_hashes or {}).items()):raise ValueError('SOURCE_CHANGED_BEFORE_APPEND')
            if kind=='B491_PREDICTION':
                if not 1<=slot_number(first,data['signal_session'])<=180:raise ValueError('180_SLOT_ADMISSION_CAP')
                decision=next(r for r in calendar['sessions'] if r['date']==data['signal_session'])
                if instant(self.now())>=instant(decision['start']):raise ValueError('MARKET_OPENED_BEFORE_COMMIT')
                if self._review_required(own,calendar):raise PermissionError('THREE_MONTH_ABSTENTION_REVIEW_REQUIRED')
        guard(self._events())
        ledger=Ledger(c['ledger'],test=self.qa,now=self.now)
        return transact(ledger,kind,key,data,guard=guard,
            start_payload=dict(protocol_hash=c['protocol_hash'],first_signal=first,namespace=c['namespace'],genuine=not self.qa,
                activation_evidence=proof,no_backfilled_prediction=True),
            terminal_factory=lambda events:terminal_payload(events,first,now=self.now(),calendar=calendar))

    def _review_required(self,events,calendar):
        count=accounting(events,self.config['first_signal'],now=self.now(),calendar=calendar)
        if not count.get('review_required'):return False
        ref=self.config.get('review_ack')
        if not ref:return True
        receipt=load_ref(ref,{})
        last=max(e['payload']['signal_session'][:7] for e in events if e['kind']=='B493_ABSTENTION')
        last_receipt=max(instant(e['created_at']) for e in events if e['kind']=='B493_ABSTENTION')
        return not (receipt.get('kind')=='B493_OPERATIONAL_REVIEW_NO_RETUNING' and receipt.get('protocol_hash')==self.config['protocol_hash']
            and receipt.get('processing_hash')==self.config['processing_hash']
            and receipt.get('namespace')==self.config['namespace'] and receipt.get('through_month','')>=last
            and receipt.get('no_retuning') is True and receipt.get('operator_instruction_ref')
            and last_receipt<instant(receipt['reviewed_at'])<instant(self.now()))

    def preflight(self,calendar,bundle,signal):
        self._settings()
        try:
            _,_,_,deadline=window(calendar,signal,now=self.now())
            result=super().preflight(calendar,bundle,signal)
            if result['status']=='ABSTAIN':return result
            q=result['candidate'];snap=result['snapshot']
            q.update(processing_version=VERSION,consumed_dependencies=dependencies(snap,q),censoring_deadline=deadline['date'])
            if any(not r['historical_support_ok'] for r in q['consumed_dependencies'].values()):
                raise ValueError('CONTRADICTORY_OR_INCOMPLETE_CONSUMED_SCOPE_SUPPORT')
            q['consumed_dependency_hash']=sha(q['consumed_dependencies'])
            return result
        except (ValueError,OSError,KeyError,TypeError) as ex:
            return dict(status='ABSTAIN',reason=str(ex) if isinstance(ex,ValueError) else 'CALENDAR_OR_SOURCE_MALFORMED',candidate=None)

    def _abstain(self,signal,reason,calendar,bundle):
        # Operational receipt only, never a fake PREDICTION/OUTCOME. Invalid
        # dependency bytes are observed, not falsely asserted to be qualified.
        f=Path(bundle);observed=digest(f) if f.is_file() and not f.name.startswith('.env') else 'UNAVAILABLE'
        fingerprint=sha(dict(calendar=sha(calendar),bundle=observed,processing=self.config['processing_hash']))
        earlier=[r['date'] for r in calendar['sessions'] if r['date']<signal]
        q=dict(signal_session=signal,cutoff=earlier[-1] if earlier else None,decision_slot=signal[:7],
            reason=reason,dependency_fingerprint=fingerprint,source_snapshot_observed_hash=observed,
            recorded=False,prediction=False,outcome=False)
        q['requires_operational_review']=accounting(self._own()+[dict(kind='B493_ABSTENTION',payload=q)],
            self.config['first_signal'],now=self.now(),calendar=calendar).get('review_required',False)
        event=self._write('B493_ABSTENTION','B493_ABSTENTION:'+self.config['protocol_hash']+':'+signal[:7]+':'+sha(q),q,calendar=calendar)
        return dict(status='ABSTAIN',reason=reason,recorded=False,operational_receipt_hash=event['record_hash'])

    def checkpoint(self,calendar=None):
        self._approved();q=dict(reason='EXPLICIT_LIFECYCLE_CHECKPOINT',at=instant(self.now()).isoformat())
        return self._write('B493_CHECKPOINT','B493_CHECKPOINT:'+self.config['protocol_hash']+':'+sha(q),q,calendar=calendar)

    def record(self,calendar,bundle,signal):
        self._approved(signal);c=self.config;own=self._own();key='B491_PREDICTION:'+c['protocol_hash']+':'+signal
        old=next((e for e in own if e['event_key']==key),None)
        if old:
            if old['payload']['evidence_snapshot']['sha256']!=digest(bundle):raise ValueError('DECISION_ALREADY_COMMITTED_DIFFERENT_INPUTS')
            return old
        if terminal_event(own) or terminal_payload(own,c['first_signal'],now=self.now(),calendar=calendar):
            self.checkpoint(calendar);return dict(status='ABSTAIN',reason='TERMINAL_PRIMARY_FROZEN',recorded=False)
        if not 1<=slot_number(c['first_signal'],signal)<=180:return self._abstain(signal,'180_SLOT_ADMISSION_CAP',calendar,bundle)
        if self._review_required(own,calendar):return self._abstain(signal,'THREE_MONTH_ABSTENTION_REVIEW_REQUIRED',calendar,bundle)
        result=self.preflight(calendar,bundle,signal)
        if result['status']=='ABSTAIN':return self._abstain(signal,result['reason'],calendar,bundle)
        q=result['candidate'];q['approved_first_signal']=c['first_signal'];q['append_requested_at']=instant(self.now()).isoformat()
        return self._write('B491_PREDICTION',key,q,calendar=calendar,source_hashes=q['source_hashes'])

    def _dependency_assessment(self,pred,snap,calendar):
        q=pred['payload'];new=dependencies(snap,q);assessment=compare_dependencies(q['consumed_dependencies'],new)
        incomplete=any(h is None for r in new.values() for h in r['raw_bars'].values())
        assessment['incomplete']=incomplete
        if assessment['changed'] and not incomplete:
            data=dict(prediction_hash=pred['record_hash'],signal_session=q['signal_session'],assessment=assessment,
                review_at=snap['review']['reviewed_at'],source_versions=snap['source_hashes'],
                reason='SAFETY_RELEVANT_CONSUMED_DEPENDENCY_CORRECTION',input_revision_invalidated=True)
            self._write('B493_INVALIDATION','B493_INVALIDATION:'+pred['record_hash']+':'+sha(data),data,
                calendar=calendar,source_hashes=snap['source_hashes'])
        return assessment

    def review_inputs(self,calendar,bundle):
        self._approved();snap=load_snapshot(bundle,self.protocol,calendar,now=self.now(),namespace=self.config['namespace'])
        from research.monthly_b491.calendar import validate_calendar
        validate_calendar(calendar,now=self.now())
        return {e['record_hash']:self._dependency_assessment(e,snap,calendar) for e in self._own() if e['kind']=='B491_PREDICTION'}

    def _assessment_rejected(self,pred,reason,calendar,bundle,**details):
        data=dict(prediction_hash=pred['record_hash'],signal_session=pred['payload']['signal_session'],
            reason=reason,metrics=None,accepted_outcome=False,details=details,
            attempted_source_hash=digest(bundle) if Path(bundle).is_file() else 'UNAVAILABLE',calendar_hash=sha(calendar))
        event=self._write('B493_ASSESSMENT_REJECTED','B493_ASSESSMENT_REJECTED:'+pred['record_hash']+':'+sha(data),data,calendar=calendar)
        return dict(status='ASSESSMENT_REJECTED',reason=reason,metrics=None,recorded=False,audit_receipt_hash=event['record_hash'])

    def outcome(self,prediction_hash,calendar,bundle):
        self._approved();events=self._own();now=self.now();p=self.protocol;c=self.config
        pred=next((e for e in events if e['kind']=='B491_PREDICTION' and e['record_hash']==prediction_hash),None)
        if pred is None:raise ValueError('UNKNOWN_MONTHLY_PREDICTION')
        q=pred['payload'];for_candidate(calendar,q,now=now);endpoint=q['outcome_sessions'][-1]
        if instant(now)<=ready_after(calendar,endpoint):raise ValueError('OUTCOME_NOT_MATURE')
        if instant(calendar['reviewed_at'])<ready_after(calendar,endpoint):raise ValueError('STALE_CALENDAR_REVIEW_FOR_MATURITY')
        try:snap=load_snapshot(bundle,p,calendar,now=now,namespace=c['namespace'])
        except (ValueError,OSError,KeyError,TypeError) as ex:
            return self._assessment_rejected(pred,'SOURCE_INTAKE_REJECTED',calendar,bundle,
                rejection=str(ex) if isinstance(ex,ValueError) else 'UNAVAILABLE_OR_MALFORMED')
        if snap['manifest']['cutoff']!=endpoint:raise ValueError('OUTCOME_REVIEW_CUTOFF_MUST_EQUAL_ENDPOINT')
        assessment=self._dependency_assessment(pred,snap,calendar)
        if assessment['changed'] or assessment['incomplete']:
            return self._assessment_rejected(pred,'INPUT_DEPENDENCY_UNAVAILABLE' if assessment['incomplete'] else 'INPUT_DEPENDENCY_INVALIDATED',
                calendar,bundle,assessment=assessment,
                rejection_reasons={r['symbol']:r['blockers'] for r in snap['evidence']['rows'] if r['blockers']})
        if terminal_event(self._own()):return dict(status='POST_TERMINAL_SENSITIVITY_REQUIRES_REVISIONED_ANALYSIS',metrics=None,recorded=False)
        observations={};reasons={}
        for s in q['eligible']:
            r=next(r for r in snap['evidence']['rows'] if r['symbol']==s);pair=snap['pairs'][s];a,b=pair if pair else ({},{})
            rejected=list(r['blockers'])
            for k in ['identity','basis','actions']:
                if not supported(r[k],q['cutoff'],endpoint):rejected.append(k.upper()+'_INTERVAL_UNSUPPORTED')
            if rejected:reasons[s]=sorted(set(rejected))
            bars=[]
            for date in [q['cutoff']]+q['outcome_sessions']:
                if date not in b:continue
                bars.append(dict(date=date,close=b[date]['bar']['close'],observed_at=b[date]['observed_at'],
                    stable=stable_final_pair(calendar,date,a.get(date),b.get(date),security_class=r.get('closing_class','UNKNOWN'),final_review=r.get('final_daily_close_supported') is True,now=now),
                    admitted=snap['mask'][s].get(date,False)))
            observations[s]=dict(instrument_key=r['instrument_key'],identity_supported=not rejected,
                action_coverage_supported=not rejected,basis_supported=not rejected,
                coverage_start=max(r[k]['start'] for k in ['identity','basis','actions']),
                coverage_end=min(r[k]['end'] for k in ['identity','basis','actions']),bars=bars,
                reviewed_at=snap['review']['reviewed_at'],source_hashes=snap['source_hashes'],input_revision=False)
        result=mature(q,calendar,observations,now=now)
        if set(result['returns'])&set(reasons):raise ValueError('REJECTED_EVIDENCE_LEAKED_INTO_OUTCOME')
        result.update(prediction_hash=prediction_hash,signal_session=q['signal_session'],rejection_reasons=reasons,
            source_versions=snap['source_hashes'],input_revision_invalidated=False,dependency_assessment=assessment,
            assessed_at=instant(now).isoformat(),censoring_deadline=q['censoring_deadline'])
        previous=[e for e in events if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash']==prediction_hash]
        frozen={s:v for e in previous for s,v in e['payload']['censored'].items()}
        if set(frozen)&set(result['returns']):
            result.update(status='REVISION_SENSITIVITY_ONLY',metrics=None,top10_return_NON_EXECUTABLE=None,primary_censoring_preserved=frozen)
        semantic={k:v for k,v in result.items() if k!='assessed_at'};key='B491_OUTCOME:'+prediction_hash+':'+sha(semantic)
        old=next((e for e in self._own() if e['event_key']==key),None)
        if old:return old
        return self._write('B491_OUTCOME',key,result,calendar=calendar,source_hashes=snap['source_hashes'])

    def evaluate(self,calendar=None):
        self._settings()
        return evaluate(self._events(),self.protocol,self.config['protocol_hash'],now=self.now(),
            namespace=self.config['namespace'],first_signal=self.config.get('first_signal'),calendar=calendar)

    def mature_due(self,calendar,bundle):
        self._approved();results=[]
        for e in self._own():
            if e['kind']!='B491_PREDICTION':continue
            for_candidate(calendar,e['payload'],now=self.now())
            if instant(self.now())<=ready_after(calendar,e['payload']['outcome_sessions'][-1]):results.append(dict(status='PREDICTIONS_PENDING_MATURITY'))
            else:results.append(self.outcome(e['record_hash'],calendar,bundle))
        return results
