"""Targeted residual fixes,additive and unregistered;genuine writes forbidden."""
import copy
import sqlite3
from pathlib import Path
from research.safety_b493.adapter import SafetyRecorder as Previous
from research.monthly_b491.adapter import MonthlyRecorder
from research.monthly_b491.ingress import load_snapshot
from research.monthly_b491.calendar import ready_after,stable_final_pair
from research.safety_b493.calendar import window,for_candidate
from research.safety_b493.semantics import supported
from research.safety_b493.lifecycle import accounting,slot_number,scoped,terminal_event
from research.protocol_b49.core import mature
from research.prospective_b45.ledger import instant,sha
from .storage import Ledger
from research.nse_data_recovery.controls import digest
from .binding import ROOT,read,validate,VERSION
from .finality import proof as finality_proof
from .dependencies import assess
from research.safety_b495.lifecycle import terminal_payload,accounting as durable_accounting
from research.safety_b495.commit import transact
from research.safety_b495.evaluation import evaluate
from research.safety_b495 import operations as ops


class SafetyRecorder(Previous):
    def _reader(self):
        path=Path(self.config['ledger'])
        if not path.exists():return None
        ledger=Ledger.readonly(path)
        if ledger.test!=self.qa:raise PermissionError('LEDGER_NAMESPACE_MISMATCH')
        ledger.verify_binding(self.config)
        return ledger

    def _settings(self):
        c=read(self.path);self.config_hash=digest(self.path)
        if c['schema_version']!='B491_OPERATOR_CONFIG_V1' or c['namespace']!=('SYNTHETIC_QA' if self.qa else 'REAL_OBSERVATION'):raise PermissionError('CONFIG_NAMESPACE_OR_VERSION')
        f=Path(c['protocol_file'])
        if f.name.startswith('.env') or digest(f)!=c['protocol_sha256']:raise ValueError('PROTOCOL_FILE_CHANGED')
        p=read(f);validate(p,c['protocol_hash'])
        if sha(p['processing'])!=c['processing_hash']:raise ValueError('PROCESSING_HASH_MISMATCH')
        target=Path(c['ledger']).resolve()
        if self.qa and target.is_relative_to((ROOT/'paper_trading/runtime').resolve()):raise PermissionError('QA_CANNOT_TARGET_EXISTING_RUNTIME')
        if not self.qa and target!=Path(p['recorder']['genuine_destination']).resolve():raise PermissionError('WRONG_GENUINE_DESTINATION')
        self.config,self.protocol=c,p;return c,p

    def _write(self,kind,key,data,*,calendar=None,source_hashes=None):
        proof=self._approved(data.get('signal_session'));c,p=self.config,self.protocol;operation=ops.ACTIVE.get()
        q=copy.deepcopy(data);q.update(protocol_hash=c['protocol_hash'],namespace=c['namespace'],genuine=not self.qa,
            model_hash=p['model']['artifact_hash'],processing_hash=c['processing_hash'],approval_source_hashes=proof)
        facts=kind in ['B493_INVALIDATION','B495_DEPENDENCY_REVIEW']
        if operation and not facts:q['operation_id']=operation['operation_id']
        def guard(events):
            if self._approved(data.get('signal_session'))!=proof:raise PermissionError('APPROVAL_CHANGED_DURING_BUILD')
            own=scoped(events,c['protocol_hash'])
            if any(e['kind']=='B493_START' and e['payload']['first_signal']!=c['first_signal'] for e in own):raise ValueError('EXPERIMENT_START_CHANGED')
            if any(digest(f)!=h for f,h in (source_hashes or {}).items()):raise ValueError('SOURCE_CHANGED_BEFORE_APPEND')
            if kind in ['B491_PREDICTION','B491_OUTCOME']:
                final=q.get('finality');plain={k:v for k,v in (final or {}).items() if k!='fingerprint'}
                if not final or sha(plain)!=final['fingerprint']:raise ValueError('FINALITY_FINGERPRINT_INVALID')
                if final['source_hashes']!=(source_hashes or {}) or final['calendar_hash']!=sha(calendar):raise ValueError('FINALITY_DEPENDENCY_CHANGED')
                if instant(final['reviewed_at'])>=instant(self.now()):raise ValueError('FINALITY_CLOCK_REGRESSED')
                if operation and operation.get('bundle',{}).get('sha256')!=q.get('evidence_snapshot',{}).get('sha256',q.get('snapshot_sha256')):
                    raise ValueError('SOURCE_CHANGED_SINCE_OPERATION_INTENT')
            if kind=='B491_PREDICTION':
                if not 1<=slot_number(c['first_signal'],q['signal_session'])<=180:raise ValueError('180_SLOT_ADMISSION_CAP')
                decision=next(r for r in calendar['sessions'] if r['date']==q['signal_session'])
                if instant(self.now())>=instant(decision['start']):raise ValueError('MARKET_OPENED_BEFORE_COMMIT')
                if self._review_required(own,calendar):raise PermissionError('THREE_MONTH_ABSTENTION_REVIEW_REQUIRED')
            if kind=='B491_OUTCOME':
                h=q['prediction_hash']
                if any(e['kind']=='B493_INVALIDATION' and e['payload']['prediction_hash']==h for e in own):raise ValueError('INPUT_INVALIDATED_BEFORE_APPEND')
                latest=next((e for e in reversed(own) if e['kind']=='B495_DEPENDENCY_REVIEW' and e['payload']['prediction_hash']==h),None)
                if not latest or not latest['payload']['assessment']['current_evaluation_eligible'] or latest['payload']['assessment']['new_fingerprint']!=q['dependency_assessment']['new_fingerprint']:
                    raise ValueError('DEPENDENCY_REVIEW_CHANGED_BEFORE_APPEND')
                previous=next((e for e in reversed(own) if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash']==h),None)
                if previous and previous['payload'].get('finality'):
                    old=previous['payload'];a=q['finality'];b=old['finality']
                    if instant(a['reviewed_at'])<instant(b['reviewed_at']) or a['source_observed_at'] and b['source_observed_at'] and instant(a['source_observed_at'])<instant(b['source_observed_at']):
                        raise ValueError('FINALITY_VERSION_REGRESSED')
                    same_clock=a['reviewed_at']==b['reviewed_at'] and a['source_observed_at']==b['source_observed_at']
                    changed=any(q.get(k)!=old.get(k) for k in ['returns','pending','censored'])
                    # The frozen five-session deadline can resolve pending
                    # missingness as censoring WITHOUT any new price evidence.
                    # This is not a same-clock revision of accepted returns.
                    removed=set(old.get('pending',{}))-set(q.get('pending',{}))
                    censor_only=bool(removed and q.get('returns')==old.get('returns')
                        and set(q.get('pending',{}))<=set(old.get('pending',{}))
                        and all(old['pending'][s]==v for s,v in q.get('pending',{}).items())
                        and all(q.get('censored',{}).get(s)==v for s,v in old.get('censored',{}).items())
                        and set(q.get('censored',{}))==set(old.get('censored',{}))|removed
                        and q.get('censoring_deadline')==old.get('censoring_deadline')
                        and instant(self.now())>ready_after(calendar,q['censoring_deadline']))
                    if same_clock and changed and not censor_only:raise ValueError('CONFLICTING_FINALITY_AT_SAME_AVAILABILITY')
        events=self._events();guard(events)
        existing=next((e for e in events if e['event_key']==key),None)
        if facts and existing:
            if any(existing['payload'].get(k)!=v for k,v in data.items()):raise ValueError('CONFLICTING_SCOPED_FACT')
            return existing
        ledger=Ledger(c['ledger'],test=self.qa,now=self.now,binding=c)
        return transact(ledger,kind,key,q,guard=guard,
            start_payload=dict(protocol_hash=c['protocol_hash'],first_signal=c['first_signal'],namespace=c['namespace'],genuine=not self.qa,
                activation_evidence=proof,no_backfilled_prediction=True),
            terminal_factory=lambda e:terminal_payload(e,c['first_signal'],now=self.now(),calendar=calendar),operation=operation)

    def _completed(self,events,operation):
        return next((e for e in events if e['kind']=='B495_ATTEMPT_RESULT' and e['payload'].get('operation_id')==operation['operation_id']),None)

    def _batch_current_view(self,response,events):
        """Cached historical event objects are never an unmarked current view."""
        projected=[];head=events[-1]['record_hash'] if events else '0'*64
        for value in response:
            if not isinstance(value,dict) or value.get('kind')!='B491_OUTCOME':projected.append(value);continue
            q=value['payload'];h=q['prediction_hash'];reason=[]
            if any(e['kind']=='B493_INVALIDATION' and e['payload']['prediction_hash']==h for e in events):reason.append('INPUT_INVALIDATED')
            review=next((e for e in reversed(events) if e['kind']=='B495_DEPENDENCY_REVIEW' and e['payload']['prediction_hash']==h),None)
            if review and not review['payload']['assessment']['current_evaluation_eligible']:reason.append('DEPENDENCY_UNRESOLVED')
            latest=next((e for e in reversed(events) if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash']==h),None)
            if latest and latest['record_hash']!=value['record_hash']:reason.append('OUTCOME_VERSION_SUPERSEDED')
            pred=next((e for e in events if e['kind']=='B491_PREDICTION' and e['record_hash']==h),None)
            groups=[q.get('source_versions',{})]
            if pred is None:reason.append('PREDICTION_UNAVAILABLE')
            else:groups.append(pred['payload'].get('source_hashes',{}))
            if any(ops.observed(f)['sha256']!=hash0 for group in groups for f,hash0 in group.items()):reason.append('SOURCE_VERSION_CHANGED_OR_UNAVAILABLE')
            if reason:projected.append(dict(status='HISTORICAL_OUTCOME_NOT_CURRENT',prediction_hash=h,historical_outcome_hash=value['record_hash'],reasons=reason,metrics=None,recorded=False,as_of_ledger_head=head))
            else:projected.append(value|dict(view='CURRENT_AS_OF_LEDGER_HEAD',as_of_ledger_head=head))
        return projected

    def _batch_recovered_view(self,response,operation):
        try:return self._batch_current_view(response,self._own())
        except (OSError,sqlite3.Error,TypeError,ValueError) as ex:
            raise ops.PersistenceUnresolved('CURRENT_BATCH_READ_UNAVAILABLE',operation_id=operation['operation_id'],intent_persisted=True) from ex

    def _read_operation_inputs(self,phase,calendar,bundle):
        try:return self._own()
        except (OSError,sqlite3.Error,TypeError,ValueError) as ex:
            operation=ops.request(self,phase,'INPUT_READ',calendar,bundle)
            raise ops.PersistenceUnresolved('OPERATION_INPUT_READ_UNAVAILABLE',operation_id=operation['operation_id'],intent_persisted=None) from ex

    def _run(self,phase,target,calendar,bundle,body,*,signal=None):
        self._approved(signal);operation=ops.request(self,phase,target,calendar,bundle)
        try:events=self._own()
        except (OSError,sqlite3.Error,TypeError,ValueError) as ex:
            raise ops.PersistenceUnresolved('LEDGER_READ_UNAVAILABLE_OR_INVALID',operation_id=operation['operation_id'],intent_persisted=None) from ex
        if phase=='OUTCOME':
            pred=next((e for e in events if e['kind']=='B491_PREDICTION' and e['record_hash']==target),None)
            if pred:
                deadline=pred['payload']['censoring_deadline']
                try:time_state=instant(self.now())>ready_after(calendar,deadline)
                except (ValueError,KeyError,TypeError):time_state='UNSUPPORTED_DEADLINE_REQUIRES_REJECTION'
                operation['time_state']=dict(after_censoring_deadline=time_state)
                operation['operation_id']=sha({k:v for k,v in operation.items() if k!='operation_id'})
        done=self._completed(events,operation)
        # Completed receipts are immutable history,not cached current approval.
        # New source bytes or known/unknown current dependency changes create
        # a distinct auditable attempt and must undergo fresh admission.
        if done and done['payload']['disposition']=='SUCCESS' and done['payload'].get('receipt_hash'):
            subject=next((e for e in events if e['record_hash']==done['payload']['receipt_hash']),None)
            if subject:
                q=subject['payload'];changed={}
                for f,h in q.get('source_versions',q.get('source_hashes',{})).items():
                    current=ops.observed(f)['sha256']
                    if current!=h:changed[f]=current
                pred_hash=subject['record_hash'] if subject['kind']=='B491_PREDICTION' else q.get('prediction_hash')
                invalid=[e['record_hash'] for e in events if e['kind']=='B493_INVALIDATION' and e['payload']['prediction_hash']==pred_hash]
                latest=next((e for e in reversed(events) if e['kind']=='B495_DEPENDENCY_REVIEW' and e['payload']['prediction_hash']==pred_hash),None)
                unknown=latest['payload']['assessment'] if latest and not latest['payload']['assessment']['current_evaluation_eligible'] else None
                newer=next((e for e in reversed(events) if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash']==pred_hash),None)
                superseded=newer['record_hash'] if subject['kind']=='B491_OUTCOME' and newer and newer['record_hash']!=subject['record_hash'] else None
                if changed or invalid or unknown or superseded:
                    operation['superseding_dependency_state']=dict(changed=changed,invalidations=invalid,unresolved=unknown,newer_outcome=superseded)
                    operation['operation_id']=sha({k:v for k,v in operation.items() if k!='operation_id'})
                    done=self._completed(events,operation)
        if done:
            recovered=ops.recovered(events,done)
            return self._batch_recovered_view(recovered,operation) if phase=='MATURATION_BATCH' else recovered
        try:self._write('B495_ATTEMPT','B495_ATTEMPT:'+operation['operation_id'],operation|dict(signal_session=signal),calendar=calendar)
        except (OSError,sqlite3.Error,TypeError,ValueError) as ex:
            # Commit acknowledgement can fail AFTER the intent is durable.
            # Read-back is observational only and never bypasses OFF/approval.
            try:
                current=self._own()
                persisted=any(e['kind']=='B495_ATTEMPT' and e['payload']['operation_id']==operation['operation_id'] for e in current)
            except (OSError,sqlite3.Error,TypeError,ValueError):persisted=None
            raise ops.PersistenceUnresolved(type(ex).__name__,operation_id=operation['operation_id'],intent_persisted=persisted) from ex
        token=ops.ACTIVE.set(operation)
        try:
            try:
                if operation.get('bundle') and operation['bundle']['sha256']=='FORBIDDEN_SOURCE_PATH':raise ValueError('SOURCE_PATH_FORBIDDEN')
                result=body();events=self._own();done=self._completed(events,operation)
                if not done:
                    data=dict(operation_id=operation['operation_id'],disposition='SUCCESS',response=result)
                    self._write('B495_ATTEMPT_RESULT','B495_ATTEMPT_RESULT:'+operation['operation_id'],data,calendar=calendar)
                return self._batch_recovered_view(result,operation) if phase=='MATURATION_BATCH' else result
            except (ValueError,PermissionError,OSError,sqlite3.Error,KeyError,TypeError,AttributeError) as ex:
                # ACK loss after an atomic commit is read recovery,not a false
                # failure and never a duplicate scientific observation.
                try:
                    events=self._own();done=self._completed(events,operation)
                    if done:
                        recovered=ops.recovered(events,done)
                        return self._batch_recovered_view(recovered,operation) if phase=='MATURATION_BATCH' else recovered
                    reason=str(ex) if isinstance(ex,(ValueError,PermissionError)) else type(ex).__name__
                    data=dict(signal_session=signal,raised_reason=reason,reason=reason,phase=phase,target=target,
                        dependency_fingerprint=operation['operation_id'],recorded=False,prediction=False,outcome=False)
                    kind='B493_ABSTENTION' if phase=='PREDICTION' else 'B493_ASSESSMENT_REJECTED'
                    event=self._write(kind,'B495_REJECTION:'+operation['operation_id'],data,calendar=calendar)
                except ops.AuditRejection:raise
                except (ValueError,PermissionError,OSError,sqlite3.Error,KeyError,TypeError,AttributeError) as persistence:
                    raise ops.PersistenceUnresolved(type(persistence).__name__,operation_id=operation['operation_id'],intent_persisted=True) from ex
                raise ops.AuditRejection(reason,operation_id=operation['operation_id'],receipt_hash=event['record_hash']) from ex
        finally:ops.ACTIVE.reset(token)

    def preflight(self,calendar,bundle,signal):
        self._settings()
        try:
            window(calendar,signal,now=self.now())
        except (ValueError,OSError,KeyError,TypeError,AttributeError) as ex:
            return dict(status='ABSTAIN',reason=str(ex) if isinstance(ex,ValueError) else 'SOURCE_UNAVAILABLE_OR_MALFORMED',candidate=None)
        result=super().preflight(calendar,bundle,signal)
        if result['status']=='ABSTAIN':return result
        try:
            q=result['candidate'];q['processing_version']=VERSION
            q['finality']=finality_proof(result['snapshot'],calendar,q['cutoff'],q['eligible'],now=self.now())
            return result
        except ValueError as ex:return dict(status='ABSTAIN',reason=str(ex),candidate=None)

    def record(self,calendar,bundle,signal):
        def body():
            events=self._own();c=self.config;key='B491_PREDICTION:'+c['protocol_hash']+':'+signal
            old=next((e for e in events if e['event_key']==key),None)
            if old:
                if old['payload']['evidence_snapshot']['sha256']!=digest(bundle):raise ValueError('DECISION_ALREADY_COMMITTED_DIFFERENT_INPUTS')
                if any(digest(f)!=h for f,h in old['payload']['source_hashes'].items()):raise ValueError('HISTORICAL_RECEIPT_SOURCE_CHANGED')
                if any(e['kind']=='B493_INVALIDATION' and e['payload']['prediction_hash']==old['record_hash'] for e in events):raise ValueError('HISTORICAL_RECEIPT_INPUT_INVALIDATED')
                return old
            if terminal_event(events) or terminal_payload(events,c['first_signal'],now=self.now(),calendar=calendar):
                return dict(status='ABSTAIN',reason='TERMINAL_PRIMARY_FROZEN',recorded=False)
            if not 1<=slot_number(c['first_signal'],signal)<=180:return self._abstain(signal,'180_SLOT_ADMISSION_CAP',calendar,bundle)
            if self._review_required(events,calendar):return self._abstain(signal,'THREE_MONTH_ABSTENTION_REVIEW_REQUIRED',calendar,bundle)
            result=self.preflight(calendar,bundle,signal)
            if result['status']=='ABSTAIN':return self._abstain(signal,result['reason'],calendar,bundle)
            q=result['candidate'];q['approved_first_signal']=c['first_signal'];q['append_requested_at']=instant(self.now()).isoformat()
            return self._write('B491_PREDICTION',key,q,calendar=calendar,source_hashes=q['source_hashes'])
        return self._run('PREDICTION',signal,calendar,bundle,body,signal=signal)

    def _dependency_assessment(self,pred,snap,calendar):
        assessment=assess(snap,pred['payload'],now=self.now())
        if assessment['known_corrections']:
            data=dict(prediction_hash=pred['record_hash'],signal_session=pred['payload']['signal_session'],assessment=assessment,
                review_at=snap['review']['reviewed_at'],source_versions=snap['source_hashes'],
                reason='KNOWN_SCOPED_INPUT_CORRECTION',input_revision_invalidated=True)
            self._write('B493_INVALIDATION','B495_INVALIDATION:'+pred['record_hash']+':'+sha(data),data,calendar=calendar,source_hashes=snap['source_hashes'])
        data=dict(prediction_hash=pred['record_hash'],assessment=assessment,source_versions=snap['source_hashes'])
        event=self._write('B495_DEPENDENCY_REVIEW','B495_DEPENDENCY_REVIEW:'+pred['record_hash']+':'+sha(data),data,calendar=calendar,source_hashes=snap['source_hashes'])
        return assessment

    def review_inputs(self,calendar,bundle):
        self._approved();target=sha([e['record_hash'] for e in self._read_operation_inputs('INPUT_REVIEW',calendar,bundle) if e['kind']=='B491_PREDICTION'])
        return self._run('INPUT_REVIEW',target,calendar,bundle,lambda:super(SafetyRecorder,self).review_inputs(calendar,bundle))

    def outcome(self,prediction_hash,calendar,bundle):
        def body():
            events=self._own();now=self.now();p=self.protocol;c=self.config
            pred=next((e for e in events if e['kind']=='B491_PREDICTION' and e['record_hash']==prediction_hash),None)
            if pred is None:raise ValueError('UNKNOWN_MONTHLY_PREDICTION')
            q=pred['payload'];for_candidate(calendar,q,now=now);endpoint=q['outcome_sessions'][-1]
            if instant(now)<=ready_after(calendar,endpoint):raise ValueError('OUTCOME_NOT_MATURE')
            if instant(calendar['reviewed_at'])<ready_after(calendar,endpoint):raise ValueError('STALE_CALENDAR_REVIEW_FOR_MATURITY')
            try:snap=load_snapshot(bundle,p,calendar,now=now,namespace=c['namespace'])
            except (ValueError,OSError,KeyError,TypeError) as ex:
                return self._assessment_rejected(pred,'SOURCE_INTAKE_REJECTED',calendar,bundle,error=type(ex).__name__)
            if snap['manifest']['cutoff']!=endpoint:raise ValueError('OUTCOME_REVIEW_CUTOFF_MUST_EQUAL_ENDPOINT')
            assessment=self._dependency_assessment(pred,snap,calendar)
            if assessment['changed'] or assessment['incomplete']:
                return self._assessment_rejected(pred,'INPUT_DEPENDENCY_INVALIDATED_OR_UNRESOLVED',calendar,bundle,assessment=assessment)
            try:final=finality_proof(snap,calendar,endpoint,q['eligible'],now=now,consumed_start=min(next(iter(q['consumed_dependencies'].values()))['raw_bars']))
            except ValueError as ex:return self._assessment_rejected(pred,str(ex),calendar,bundle)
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
                observations[s]=dict(instrument_key=r['instrument_key'],identity_supported=not rejected,action_coverage_supported=not rejected,basis_supported=not rejected,
                    coverage_start=max(r[k]['start'] for k in ['identity','basis','actions']),coverage_end=min(r[k]['end'] for k in ['identity','basis','actions']),
                    bars=bars,reviewed_at=snap['review']['reviewed_at'],source_hashes=snap['source_hashes'],input_revision=False)
            result=mature(q,calendar,observations,now=now)
            if set(result['returns'])&set(reasons):raise ValueError('REJECTED_EVIDENCE_LEAKED_INTO_OUTCOME')
            result.update(prediction_hash=prediction_hash,signal_session=q['signal_session'],rejection_reasons=reasons,source_versions=snap['source_hashes'],
                input_revision_invalidated=False,dependency_assessment=assessment,assessed_at=instant(now).isoformat(),
                censoring_deadline=q['censoring_deadline'],finality=final,snapshot_sha256=digest(bundle))
            previous=[e for e in events if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash']==prediction_hash]
            frozen={s:v for e in previous for s,v in e['payload']['censored'].items()}
            if set(frozen)&set(result['returns']):result.update(status='REVISION_SENSITIVITY_ONLY',metrics=None,top10_return_NON_EXECUTABLE=None,primary_censoring_preserved=frozen)
            key='B491_OUTCOME:'+prediction_hash+':'+sha({k:v for k,v in result.items() if k!='assessed_at'})
            return self._write('B491_OUTCOME',key,result,calendar=calendar,source_hashes=snap['source_hashes'])
        return self._run('OUTCOME',prediction_hash,calendar,bundle,body)

    def checkpoint(self,calendar=None):
        def body():
            return self._write('B493_CHECKPOINT','B495_CHECKPOINT:'+ops.ACTIVE.get()['operation_id'],dict(reason='EXPLICIT_LIFECYCLE_CHECKPOINT'),calendar=calendar)
        # A checkpoint at a different instant can close newly elapsed slots;
        # successful old checkpoints are not a cached promise of no future cap.
        return self._run('CHECKPOINT',instant(self.now()).isoformat(),calendar,None,body)

    def resolve_failed_attempt(self,operation_id,reason):
        self._approved();events=self._own()
        intent=next((e for e in events if e['kind']=='B495_ATTEMPT' and e['payload']['operation_id']==operation_id),None)
        if not intent:raise ValueError('UNKNOWN_OPERATION_INTENT')
        done=self._completed(events,dict(operation_id=operation_id))
        if done:return done
        return self._write('B495_ATTEMPT_RESULT','B495_ATTEMPT_RESULT:'+operation_id,
            dict(operation_id=operation_id,disposition='RECOVERED_ABANDONED_NO_BUSINESS_EVENT',response=dict(status='ABANDONED',reason=reason,recorded=False)))

    def evaluate(self,calendar=None):
        self._settings();return evaluate(self._events(),self.protocol,self.config['protocol_hash'],now=self.now(),
            namespace=self.config['namespace'],first_signal=self.config.get('first_signal'),calendar=calendar)

    def mature_due(self,calendar,bundle):
        self._approved();preds=[e for e in self._read_operation_inputs('MATURATION_BATCH',calendar,bundle) if e['kind']=='B491_PREDICTION'];states=[]
        for e in preds:
            try:states.append((e['record_hash'],instant(self.now())>ready_after(calendar,e['payload']['outcome_sessions'][-1]),instant(self.now())>ready_after(calendar,e['payload']['censoring_deadline'])))
            except (ValueError,KeyError):states.append((e['record_hash'],'CALENDAR_UNSUPPORTED'))
        def body():
            results=[]
            for pred in preds:
                for_candidate(calendar,pred['payload'],now=self.now())
                if instant(self.now())<=ready_after(calendar,pred['payload']['outcome_sessions'][-1]):results.append(dict(status='PREDICTIONS_PENDING_MATURITY'))
                else:
                    events=self._own();h=pred['record_hash']
                    invalid=[e['record_hash'] for e in events if e['kind']=='B493_INVALIDATION' and e['payload']['prediction_hash']==h]
                    if invalid:
                        results.append(dict(status='INPUT_INVALIDATED_NO_CURRENT_METRICS',prediction_hash=h,invalidation_hashes=invalid,metrics=None,recorded=False))
                    else:results.append(self.outcome(h,calendar,bundle))
            return results
        # Batch SUCCESS stores a response rather than one business receipt. Its
        # identity must bind current scientific lineage,not merely maturity time.
        own=self._own()
        scientific=[e['record_hash'] for e in own if e['kind'] in ['B491_PREDICTION','B491_OUTCOME','B493_INVALIDATION','B495_DEPENDENCY_REVIEW','B493_TERMINAL']]
        return self._run('MATURATION_BATCH',sha(dict(states=states,lineage=scientific)),calendar,bundle,body)
