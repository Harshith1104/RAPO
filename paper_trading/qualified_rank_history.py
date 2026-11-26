"""Read-only admission before frozen Ridge arithmetic, independent of LTPC.

Only trusted server-side evidence builders instantiate this interface. There is
no client-uploaded evidence, training, ledger, portfolio or execution dependency.
Content bindings establish provenance links; scoped reviews establish semantics.
Neither is inferred from numeric finiteness or a matching current ticker alone.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime,timedelta
from pathlib import Path
from typing import Mapping
import hashlib,json
import re
import numpy as np
import pandas as pd

def stamp(value):
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    if t.tzinfo is None:raise ValueError('AVAILABILITY_TIMEZONE_REQUIRED')
    return t

@dataclass(frozen=True)
class EvidenceRef:
    path: str
    sha256: str
    observed_at: str

class EvidenceStore:
    """Server-pinned file allowlist, never an API-supplied claim of trust."""
    def __init__(self,root:Path,pins:Mapping[str,str]):
        self.root=root.resolve();self.pins=dict(pins)
    def verify(self,ref:EvidenceRef,at:datetime):
        path=(self.root/ref.path).resolve()
        if not path.is_relative_to(self.root) or self.pins.get(ref.path)!=ref.sha256:
            raise ValueError('UNTRUSTED_EVIDENCE_REFERENCE')
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=ref.sha256:
            raise ValueError('EVIDENCE_CONTENT_CHANGED')
        if stamp(ref.observed_at)>=at:raise ValueError('EVIDENCE_UNAVAILABLE_AT_EVALUATION')

@dataclass(frozen=True)
class ScopeReview:
    start: str
    end: str
    supported: bool
    refs: tuple[EvidenceRef,...]
    isin: str | None = None
    basis: str | None = None

@dataclass(frozen=True)
class DailyObservation:
    session_date: str
    instrument_key: str
    close: float
    available_at: str
    content_sha256: str

@dataclass(frozen=True)
class StockHistory:
    symbol: str
    isin: str
    instrument_key: str
    returns: pd.Series
    closes: tuple[DailyObservation,...]
    current_identity_at: str | None
    current_identity_ref: EvidenceRef | None
    identity: ScopeReview
    price_basis: ScopeReview
    actions: ScopeReview
    refs: tuple[EvidenceRef,...]
    permission: bool
    permission_ref: EvidenceRef | None
    stable_first: DailyObservation | None
    stable_second: DailyObservation | None
    known_event_dates: tuple[str,...]=()
    unresolved_actions: tuple[str,...]=()
    source_conflicts: tuple[str,...]=()

@dataclass(frozen=True)
class AdmissionContext:
    evaluated_at: datetime
    cutoff: str
    signal_session: str
    sessions: tuple[str,...]
    cutoff_close: str
    signal_open: str
    calendar_ref: EvidenceRef
    spec: dict
    model_ref: EvidenceRef
    freeze_ref: EvidenceRef
    code_refs: tuple[EvidenceRef,...]
    processing_version: str='RAMA_RANK_QUALIFIED_SHADOW_HISTORY_V1'

class QualifiedRankHistory:
    """Same-source real histories can qualify; historical preview scopes expire.

    Event-local masks are permitted under the reviewed B48 policy. The 126
    threshold is valid returns in 189 slots, not 126 consecutive returns and
    not 600 observations (which belongs to the separate risk constructor).
    """
    def __init__(self,store:EvidenceStore):self.store=store
    def _scope(self,scope,ctx,start,kind,isin=None):
        reasons=[]
        if not scope.supported or not scope.refs:reasons.append(kind+'_REVIEW_UNSUPPORTED')
        if scope.start>start or scope.end<ctx.cutoff:reasons.append(kind+'_INTERVAL_NOT_CURRENT')
        if isin is not None and scope.isin!=isin:reasons.append('IDENTITY_REVIEW_ISIN_MISMATCH')
        if kind=='PRICE_BASIS' and scope.basis!='UNADJUSTED_CONSISTENT_PRICE_RETURN':reasons.append('FROZEN_PRICE_BASIS_INCOMPATIBLE')
        for ref in scope.refs:self.store.verify(ref,ctx.evaluated_at)
        return reasons
    def _context(self,ctx):
        from research.rama_rank.core import FEATURES
        from research.prospective_b45.ledger import sha
        s=ctx.spec
        if s.get('feature_names')!=FEATURES or s.get('minimum_history')!=126 or s.get('minimum_stocks')!=15 or s.get('horizon')!=20:
            raise ValueError('FROZEN_SCHEMA_OR_REQUIREMENTS_CHANGED')
        if sha(s['artifact'])!=s.get('artifact_hash') or ctx.model_ref.sha256!=s.get('original_artifact_sha256'):
            raise ValueError('FROZEN_MODEL_BINDING_CHANGED')
        self.store.verify(ctx.model_ref,ctx.evaluated_at)
        original=json.loads((self.store.root/ctx.model_ref.path).read_text())
        if any(original[k]!=s['artifact'].get(k) for k in original) or s['artifact'].get('indicator_indices')!=[]:
            raise ValueError('ARTIFACT_DIFFERS_FROM_PINNED_MODEL_FILE')
        self.store.verify(ctx.freeze_ref,ctx.evaluated_at)
        frozen=json.loads((self.store.root/ctx.freeze_ref.path).read_text())
        if frozen['payload']!=s:raise ValueError('FROZEN_SPECIFICATION_CHANGED')
        self.store.verify(ctx.calendar_ref,ctx.evaluated_at)
        actual_codes={str((self.store.root/ref.path).resolve()):ref.sha256 for ref in ctx.code_refs}
        if not ctx.code_refs or actual_codes!=s['code_hashes']:raise ValueError('FROZEN_PROCESSING_PINS_REQUIRED')
        for ref in ctx.code_refs:self.store.verify(ref,ctx.evaluated_at)
        dates=list(ctx.sessions)
        if dates!=sorted(set(dates)) or ctx.cutoff not in dates or ctx.signal_session not in dates:
            raise ValueError('INVALID_ADMITTED_SESSION_CLOCK')
        i=dates.index(ctx.signal_session)
        if i<128 or dates[i-1]!=ctx.cutoff or i<1:raise ValueError('CUTOFF_NOT_PREVIOUS_ADMITTED_SESSION')
        close,opening=stamp(ctx.cutoff_close),stamp(ctx.signal_open)
        if str(close.date())!=ctx.cutoff or str(opening.date())!=ctx.signal_session:
            raise ValueError('SESSION_BOUNDARY_DATE_MISMATCH')
        if not close+timedelta(minutes=30)<ctx.evaluated_at<opening:
            raise ValueError('OUTSIDE_CURRENT_SHADOW_DECISION_WINDOW')
        if ctx.evaluated_at-close>timedelta(days=7):raise ValueError('STALE_COMPLETED_CUTOFF')
        return dates[max(0,i-190):i]
    def admit(self,ctx:AdmissionContext,histories:list[StockHistory]):
        window=self._context(ctx);rows=[];by_symbol={h.symbol:h for h in histories}
        if len(by_symbol)!=len(histories):raise ValueError('DUPLICATE_HISTORY_SYMBOL')
        # Every frozen name is reported; missing names cannot silently narrow
        # the declared universe. Eligible subsets follow evidence, never scores.
        for symbol,key in ctx.spec['universe'].items():
            h=by_symbol.get(symbol)
            if h is None:
                rows.append(dict(symbol=symbol,data_qualified=False,reasons=['MISSING_STOCK_HISTORY'],valid_returns=0));continue
            reasons=[]
            if key!=h.instrument_key or key!='NSE_EQ|'+h.isin:reasons.append('FROZEN_OR_CURRENT_IDENTITY_MISMATCH')
            if not h.current_identity_at or h.current_identity_ref is None:reasons.append('CURRENT_IDENTITY_UNAVAILABLE')
            else:
                age=ctx.evaluated_at-stamp(h.current_identity_at)
                if not timedelta(0)<=age<=timedelta(hours=24):reasons.append('CURRENT_IDENTITY_STALE_OR_FUTURE')
                self.store.verify(h.current_identity_ref,ctx.evaluated_at)
            if not h.permission or h.permission_ref is None:reasons.append('SOURCE_PERMISSION_OR_ACCEPTED_ACCESS_UNQUALIFIED')
            else:self.store.verify(h.permission_ref,ctx.evaluated_at)
            for ref in h.refs:self.store.verify(ref,ctx.evaluated_at)
            if not h.refs:reasons.append('HISTORY_SOURCE_RECEIPTS_MISSING')
            for scope,kind in [(h.identity,'IDENTITY'),(h.price_basis,'PRICE_BASIS'),(h.actions,'ACTION_COVERAGE')]:
                reasons+=self._scope(scope,ctx,window[0],kind,h.isin if kind=='IDENTITY' else None)
            if h.unresolved_actions:reasons.append('UNRESOLVED_ACTION_OR_EFFECTIVE_DATE')
            if h.source_conflicts:reasons.append('UNRESOLVED_SOURCE_REVISION_OR_UNIT_CONFLICT')
            if h.returns.index.has_duplicates or not h.returns.index.is_monotonic_increasing:raise ValueError('INVALID_RETURN_CHRONOLOGY')
            if any(str(t.date())>ctx.cutoff for t in h.returns.index):raise ValueError('FUTURE_RETURN_ROW')
            r=h.returns.reindex(pd.to_datetime(window)).copy();r.iloc[0]=np.nan
            if np.isinf(r.to_numpy(float)).any() or r.abs().gt(.30).any():reasons.append('UNSUPPORTED_RETURN_OR_UNIT_DISCONTINUITY')
            if int(r.tail(189).count())<126:reasons.append('FEWER_THAN126_VALID_RETURNS_IN189')
            bars={b.session_date:b for b in h.closes}
            if len(bars)!=len(h.closes):raise ValueError('DUPLICATE_DAILY_BAR')
            if ctx.cutoff not in bars or not np.isfinite(r.iloc[-1]):reasons.append('CURRENT_COMPLETED_FEATURE_CUTOFF_MISSING_OR_MASKED')
            for b in h.closes:
                if b.session_date>ctx.cutoff:raise ValueError('FUTURE_DAILY_BAR')
                if b.instrument_key!=key:reasons.append('BAR_IDENTITY_MISMATCH')
                if not np.isfinite(b.close) or b.close<=0:reasons.append('INVALID_CLOSE')
                if stamp(b.available_at)>=ctx.evaluated_at:reasons.append('BAR_NOT_AVAILABLE_BEFORE_EVALUATION')
                if not re.fullmatch('[0-9a-f]{64}',b.content_sha256):reasons.append('BAR_CONTENT_BINDING_MISSING')
            for j,date in enumerate(window[1:],1):
                if pd.notna(r.iloc[j]):
                    first,second=bars.get(window[j-1]),bars.get(date)
                    if not first or not second or abs(r.iloc[j]-(second.close/first.close-1))>1e-12:
                        reasons.append('RETURN_NOT_EXACT_OBSERVED_CLOSE_RATIO')
            a,b=h.stable_first,h.stable_second
            stable=bool(a and b and a.session_date==b.session_date==ctx.cutoff and a.close==b.close
                and a.content_sha256==b.content_sha256 and re.fullmatch('[0-9a-f]{64}',a.content_sha256)
                and a.instrument_key==b.instrument_key==key and ctx.cutoff in bars and b.close==bars[ctx.cutoff].close
                and stamp(a.available_at)>=stamp(ctx.cutoff_close)+timedelta(minutes=30)
                and stamp(b.available_at)-stamp(a.available_at)>=timedelta(seconds=2)
                and stamp(b.available_at)<ctx.evaluated_at)
            if not stable:reasons.append('CURRENT_CUTOFF_NOT_OBSERVED_STABLE_TWICE')
            # Existing screen masks the event and following admitted interval.
            for date in h.known_event_dates:
                if date in window:
                    at=window.index(date)
                    if any(pd.notna(r.iloc[j]) for j in [at,at+1] if j<len(r)):
                        reasons.append('KNOWN_EVENT_MASK_REMOVED')
            rows.append(dict(symbol=symbol,isin=h.isin,instrument_key=key,data_qualified=not reasons,
                valid_returns=int(r.tail(189).count()),observed_closes=sum(d in bars for d in window),
                latest_observed_session=max(bars) if bars else None,cutoff=ctx.cutoff,
                history_window=[window[0],window[-1]],reasons=sorted(set(reasons))))
        eligible=[r['symbol'] for r in rows if r['data_qualified']]
        from research.rama_rank.core import inputs,FEATURES
        while len(eligible)>=15:
            panel=pd.DataFrame({s:by_symbol[s].returns for s in eligible}).reindex(pd.to_datetime(window+[ctx.signal_session]))
            panel.iloc[0]=np.nan
            x,e=inputs(panel);finite=[s for s in eligible if bool(e.iloc[-1][s]) and all(np.isfinite(x[n].iloc[-1][s]) for n in FEATURES)]
            if finite==eligible:break
            for row in rows:
                if row['symbol'] in set(eligible)-set(finite):row['data_qualified']=False;row['reasons'].append('NONFINITE_CURRENT_FROZEN_FEATURE')
            eligible=finite
        return dict(status='QUALIFIED_FOR_READ_ONLY_RANK_SHADOW' if len(eligible)>=15 else 'BLOCKED',
            evaluated_at=ctx.evaluated_at.isoformat(),cutoff=ctx.cutoff,signal_session=ctx.signal_session,
            eligible_symbols=eligible,eligible_count=len(eligible),minimum_stocks=15,rows=rows,
            model_hash=ctx.spec['artifact_hash'],model_file_sha256=ctx.model_ref.sha256,
            current_signal_computed=False,scores=None,recorder='OFF',genuine_ledger_written=False,orders_executed=0)
    def attempt(self,ctx,histories):
        result=self.admit(ctx,histories)
        if result['status']=='BLOCKED':return result
        from research.qualification_b48.core import frozen_preview,PROCESSING
        by={h.symbol:h for h in histories};eligible=result['eligible_symbols']
        dates=list(ctx.sessions);i=dates.index(ctx.signal_session);window=dates[max(0,i-190):i]
        returns=pd.DataFrame({s:by[s].returns for s in eligible}).reindex(pd.to_datetime(window));returns.iloc[0]=np.nan
        rows=[dict(symbol=s,data_qualified=True,cutoff=ctx.cutoff,current_completed_bar=True,blockers=[]) for s in eligible]
        availability=sorted({ref.observed_at for s in eligible for ref in by[s].refs}|
            {b.available_at for s in eligible for b in by[s].closes}|{ctx.calendar_ref.observed_at,ctx.model_ref.observed_at})
        preview=frozen_preview(returns,rows,ctx.spec,dict(processing_version=PROCESSING,status='REVIEWED_PREVIEW_ONLY'),
            cutoff=ctx.cutoff,signal_session=ctx.signal_session,preview_at=ctx.evaluated_at.isoformat(),source_availability=availability)
        result.update(status='SHADOW_READY',current_signal_computed=True,scores=preview['scores'],
            feature_input_hash=preview['input_hash'],processing_version=ctx.processing_version,
            semantics='Real-input noncommitted shadow ranking scores; no return, execution or genuine-ledger admission claim')
        return result
