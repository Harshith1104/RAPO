"""Production-capable monthly adapter; no implicit activation, network or trades.

Every append rechecks TWO separately hash-pinned approvals and OFF/pause config.
QA uses exactly this path with DRY_RUN SQLite namespace outside user runtime.
"""
import copy
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

from research.prospective_b45.ledger import Ledger,clock,instant,sha
from research.prospective_b45.operator import DB
from research.nse_data_recovery.controls import digest
from research.protocol_b49.registry import active_protocol as legacy_protocol,SPEC,read
from research.protocol_b49.core import make_candidate,mature,decision_window
from .evidence import ROOT
from .registry import validate,VERSION
from .ingress import load_snapshot,load_ref
from .calendar import ready_after,stable_final_pair,validate_calendar
from .commit import append_checked


class MonthlyRecorder:
    def __init__(self,config,*,qa=False,now=None):
        self.path=Path(config);self.qa=qa
        if now is not None and not qa:raise PermissionError('GENUINE_CLOCK_CANNOT_BE_INJECTED')
        self.now=now or clock
        self._settings()  # read-only validation,no database creation or append

    def _settings(self):
        self.config_hash=digest(self.path);c=read(self.path)
        if c['schema_version']!='B491_OPERATOR_CONFIG_V1':raise ValueError('CONFIG_VERSION')
        if c['namespace']!=('SYNTHETIC_QA' if self.qa else 'REAL_OBSERVATION'):raise PermissionError('NAMESPACE_MISMATCH')
        protocol=Path(c['protocol_file'])
        if protocol.name.startswith('.env') or digest(protocol)!=c['protocol_sha256']:raise ValueError('PROTOCOL_FILE_CHANGED')
        p=read(protocol);validate(p,c['protocol_hash'])
        if sha(p['processing'])!=c['processing_hash']:raise ValueError('PROCESSING_HASH_MISMATCH')
        target=Path(c['ledger']).resolve()
        if self.qa:
            if target.is_relative_to((ROOT/'paper_trading/runtime').resolve()):raise PermissionError('QA_CANNOT_TARGET_EXISTING_RUNTIME')
        elif target!=Path(p['recorder']['genuine_destination']).resolve() or target!=DB.resolve():
            raise PermissionError('UNAPPROVED_GENUINE_LEDGER_DESTINATION')
        self.config,self.protocol=c,p
        return c,p

    def _approved(self,signal=None):
        c,p=self._settings()
        if c['mode']!='PASSIVE' or c.get('paused') is not False:raise PermissionError('RECORDER_OFF_OR_PAUSED')
        refs={}; approvals=[]
        for name,kind in [('design_approval','B491_DESIGN_APPROVAL'),('passive_approval','B491_PASSIVE_ACTIVATION')]:
            if not c.get(name):raise PermissionError('TWO_SEPARATE_OPERATOR_APPROVALS_REQUIRED')
            a=load_ref(c[name],refs)
            if a.get('kind')!=kind or a.get('approved') is not True or a.get('namespace')!=c['namespace']:
                raise PermissionError('EXPLICIT_APPROVAL_MISSING_OR_WRONG_NAMESPACE')
            if (a.get('protocol_hash')!=c['protocol_hash'] or a.get('model_hash')!=p['model']['artifact_hash']
                or a.get('processing_hash')!=c['processing_hash'] or a.get('ledger')!=c['ledger']):
                raise PermissionError('APPROVAL_SCOPE_MISMATCH')
            if not a.get('operator_instruction_ref') or not a.get('approved_at') or instant(a['approved_at'])>=instant(self.now()):
                raise PermissionError('APPROVAL_NOT_AVAILABLE_BEFORE_APPEND')
            if instant(a['approved_at'])<=instant(p['registered_at']):raise PermissionError('APPROVAL_PRECEDES_PROTOCOL_REVISION')
            approvals.append(a)
        if c['design_approval']['file']==c['passive_approval']['file'] or instant(approvals[1]['approved_at'])<=instant(approvals[0]['approved_at']):
            raise PermissionError('ACTIVATION_MUST_FOLLOW_DISTINCT_DESIGN_APPROVAL')
        activation=approvals[1]
        if (activation.get('mode')!='PASSIVE_ONLY' or activation.get('trading') is not False
            or instant(self.now())>=instant(activation['expires_at'])):
            raise PermissionError('ACTIVATION_EXPIRED_OR_UNSAFE_MODE')
        if signal and (not c.get('first_signal') or signal<c['first_signal'] or signal<activation['first_signal']):
            raise PermissionError('SIGNAL_BEFORE_APPROVED_FIRST_DECISION')
        return refs

    def _reader(self):
        path=Path(self.config['ledger'])
        if not path.exists():return None
        ledger=Ledger.readonly(path)
        if ledger.test!=self.qa:raise PermissionError('LEDGER_NAMESPACE_MISMATCH')
        return ledger

    def _append(self,kind,key,data,head):
        # No schema writes occur until approval passes. Recheck all guards at
        # append time; old generic MODE events never authorize this adapter.
        def guard():
            proof=self._approved(data.get('signal_session'))
            if proof!=data['approval_source_hashes']:raise PermissionError('APPROVAL_CHANGED_DURING_BUILD')
            sources=data.get('source_hashes',data.get('source_versions',{}))
            if any(digest(f)!=h for f,h in sources.items()):raise ValueError('SOURCE_CHANGED_BEFORE_APPEND')
            if kind=='B491_PREDICTION':
                session=next(r for r in data['calendar_sessions_at_commit'] if r['date']==data['signal_session'])
                if instant(self.now())>=instant(session['start']):raise ValueError('MARKET_OPENED_BEFORE_COMMIT')
        guard()
        ledger=Ledger(self.config['ledger'],test=self.qa,now=self.now)
        return append_checked(ledger,kind,key,data,expected_head=head,guard=guard)

    def _events(self):
        l=self._reader();return l.events() if l else []

    def preflight(self,calendar,bundle,signal):
        c,p=self._settings();now=self.now()
        try:
            validate_calendar(calendar,now=now)
            cut,_,_=decision_window(calendar,signal)
            if instant(calendar['reviewed_at'])<ready_after(calendar,cut['date']):
                raise ValueError('STALE_CALENDAR_REVIEW_FOR_DECISION')
            snap=load_snapshot(bundle,p,calendar,now=now,namespace=c['namespace'])
            old=legacy_protocol();spec=read(SPEC)['payload']
            candidate=make_candidate(old,sha(old),spec,calendar,snap['returns'],snap['evidence'],signal=signal,now=now)
            if instant(now)<=instant(p['registered_at']):raise ValueError('CANDIDATE_PRECEDES_NEW_PROTOCOL')
            data=copy.deepcopy(candidate)
            data.update(schema_version='B491_MONTHLY_PREDICTION_V1',protocol_hash=c['protocol_hash'],
                protocol_revision=p['revision'],processing_version=VERSION,processing_hash=c['processing_hash'],
                namespace=c['namespace'],genuine=not self.qa,activation=False,
                evidence_snapshot=dict(file=str(Path(bundle).resolve()),sha256=digest(bundle)),
                input_bar_hashes={s:snap['bar_hashes'][s] for s in candidate['eligible']},
                evidence_qualified_at=snap['review']['reviewed_at'],source_retrieval_at=max(r['observed_at'] for r in snap['evidence']['rows'] if r['symbol'] in candidate['eligible']))
            for m in ['ridge','momentum']:
                pct=rankdata([data['scores'][s][m] for s in data['eligible']],method='average')/len(data['eligible'])
                data[m+'_percentiles']={s:float(v) for s,v in zip(data['eligible'],pct)}
            return dict(status='CANDIDATE_READY_NOT_COMMITTED',candidate=data,snapshot=snap)
        except (ValueError,OSError,KeyError) as ex:
            return dict(status='ABSTAIN',reason=str(ex) if isinstance(ex,ValueError) else 'SOURCE_UNAVAILABLE_OR_MALFORMED',candidate=None)

    def record(self,calendar,bundle,signal):
        proof=self._approved(signal);c,p=self.config,self.protocol
        events=self._events();key='B491_PREDICTION:'+c['protocol_hash']+':'+signal
        existing=next((e for e in events if e['event_key']==key),None)
        if existing:
            if existing['payload']['evidence_snapshot']['sha256']!=digest(bundle):raise ValueError('DECISION_ALREADY_COMMITTED_DIFFERENT_INPUTS')
            return existing  # Read recovery only,even if the market has since opened.
        from .evaluation import evaluate
        terminal=evaluate(events,p,c['protocol_hash'],now=self.now(),namespace=c['namespace'])
        if terminal.get('matched_months',0)>=126 or terminal.get('scheduled_month_slots',0)>=180:
            return dict(status='ABSTAIN',reason='REGISTERED_TERMINAL_SAMPLE_REACHED',recorded=False)
        result=self.preflight(calendar,bundle,signal)
        if result['status']=='ABSTAIN':return dict(status='ABSTAIN',reason=result['reason'],recorded=False)
        data=result['candidate'];data['approval_source_hashes']=proof
        data['append_requested_at']=instant(self.now()).isoformat()
        data['approved_first_signal']=c['first_signal']
        _,decision,_=decision_window(calendar,signal)
        if instant(data['append_requested_at'])>=instant(decision['start']):raise ValueError('MARKET_OPENED_BEFORE_COMMIT')
        head=events[-1]['record_hash'] if events else '0'*64
        try:return self._append('B491_PREDICTION',key,data,head)
        except ValueError as ex:
            # Concurrent exact retries: SQLite unique key wins;do not fabricate
            # another prediction or change its original actual commit timestamp.
            existing=next((e for e in self._events() if e['event_key']==key),None)
            if existing and existing['payload']['evidence_snapshot']==data['evidence_snapshot']:return existing
            raise

    def status(self):
        c,p=self._settings();events=self._events()
        pred=[e for e in events if e['kind']=='B491_PREDICTION' and e['payload']['protocol_hash']==c['protocol_hash']]
        outcome=[e for e in events if e['kind']=='B491_OUTCOME' and e['payload']['protocol_hash']==c['protocol_hash']]
        try:self._approved();gate='APPROVED_PASSIVE_ONLY'
        except PermissionError:gate='RECORDER_OFF_AWAITING_SEPARATE_APPROVAL'
        return dict(mode='OFF' if gate!='APPROVED_PASSIVE_ONLY' else 'PASSIVE_ONLY',gate=gate,namespace=c['namespace'],
            genuine_predictions=0 if self.qa else len(pred),genuine_outcomes=0 if self.qa else len(outcome),
            dry_predictions=len(pred) if self.qa else 0,ledger_head=events[-1]['record_hash'] if events else '0'*64,
            trading=False,automatic_job_installed=False)

    def outcome(self,prediction_hash,calendar,bundle):
        proof=self._approved();events=self._events();now=self.now();p=self.protocol;c=self.config
        validate_calendar(calendar,now=now)
        pred=next((e for e in events if e['kind']=='B491_PREDICTION' and e['record_hash']==prediction_hash and e['payload']['protocol_hash']==c['protocol_hash']),None)
        if pred is None:raise ValueError('UNKNOWN_MONTHLY_PREDICTION')
        candidate=pred['payload'];endpoint=candidate['outcome_sessions'][-1]
        if instant(now)<=ready_after(calendar,endpoint):raise ValueError('OUTCOME_NOT_MATURE')
        if instant(calendar['reviewed_at'])<ready_after(calendar,endpoint):
            raise ValueError('STALE_CALENDAR_REVIEW_FOR_MATURITY')
        snap=load_snapshot(bundle,p,calendar,now=now,namespace=c['namespace'])
        if snap['manifest']['cutoff']<endpoint:raise ValueError('OUTCOME_SOURCE_ENDPOINT_PENDING')
        # Revisions to any consumed input affect shared market/rank features.
        # Invalidate the whole comparison,not merely the one corrected stock.
        input_changed=False;unknown_input=False;observations={}
        for s in candidate['eligible']:
            pair=snap['pairs'][s]
            if not pair:unknown_input=True;continue
            for t,h in candidate['input_bar_hashes'][s].items():
                if t not in pair[1]:unknown_input=True
                elif sha(pair[1][t]['bar'])!=h:input_changed=True
        for s in candidate['eligible']:
            r=next(r for r in snap['evidence']['rows'] if r['symbol']==s);pair=snap['pairs'][s]
            a,b=pair if pair else ({},{})
            bars=[]
            for t in [candidate['cutoff']]+candidate['outcome_sessions']:
                if t not in b:continue
                stable=stable_final_pair(calendar,t,a.get(t),b.get(t),security_class=r.get('closing_class','UNKNOWN'),final_review=r.get('final_daily_close_supported') is True,now=now)
                bars.append(dict(date=t,close=b[t]['bar']['close'],observed_at=b[t]['observed_at'],
                    stable=stable,admitted=snap['mask'][s].get(t,False)))
            support=lambda k:r[k].get('supported') is True and bool(r[k].get('source_refs'))
            observations[s]=dict(instrument_key=r['instrument_key'],identity_supported=support('identity') and not unknown_input,
                action_coverage_supported=support('actions') and not any(b for b in r['blockers'] if 'ACTION' in b),basis_supported=support('basis'),
                coverage_start=max(r[k]['start'] for k in ['identity','basis','actions']),
                coverage_end=min(r[k]['end'] for k in ['identity','basis','actions']),bars=bars,
                reviewed_at=snap['review']['reviewed_at'],source_hashes=snap['source_hashes'],input_revision=input_changed)
        result=mature(candidate,calendar,observations,now=now)
        result.update(protocol_hash=c['protocol_hash'],protocol_revision=p['revision'],model_hash=p['model']['artifact_hash'],
            processing_hash=c['processing_hash'],prediction_hash=prediction_hash,namespace=c['namespace'],genuine=not self.qa,
            assessed_at=instant(now).isoformat(),approval_source_hashes=proof,input_revision_invalidated=input_changed,
            source_versions=snap['source_hashes'],signal_session=candidate['signal_session'])
        previous=[e for e in events if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash']==prediction_hash]
        frozen={s:v for e in previous for s,v in e['payload']['censored'].items()}
        if any(s in result['returns'] for s in frozen):
            result.update(status='REVISION_SENSITIVITY_ONLY',metrics=None,top10_return_NON_EXECUTABLE=None,primary_censoring_preserved=frozen)
        semantic={k:v for k,v in result.items() if k!='assessed_at'}
        key='B491_OUTCOME:'+prediction_hash+':'+sha(semantic)
        old=next((e for e in events if e['event_key']==key),None)
        if old:return old
        return self._append('B491_OUTCOME',key,result,events[-1]['record_hash'])

    def mature_due(self,calendar,bundle):
        # Explicit one-shot polling only;no thread,cron,daemon or startup job.
        self._approved();results=[]
        for e in self._events():
            if e['kind']!='B491_PREDICTION' or e['payload']['protocol_hash']!=self.config['protocol_hash']:continue
            if instant(self.now())<=ready_after(calendar,e['payload']['outcome_sessions'][-1]):
                results.append(dict(prediction_hash=e['record_hash'],status='PREDICTIONS_PENDING_MATURITY'));continue
            results.append(self.outcome(e['record_hash'],calendar,bundle))
        return results
