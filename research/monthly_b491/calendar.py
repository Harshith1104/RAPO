"""Documented exchange mechanisms versus conservative source-completion policy."""
from datetime import timedelta
from research.prospective_b45.ledger import instant,clock
from research.protocol_b49.registry import planning_calendar

TABLE=[
    ('Block deal','13:50','14:05'),('Preopen all orders','14:05','14:10'),
    ('Preopen limit-only changes;random close last2min','14:10','14:15'),
    ('Preopen matching/confirmation','14:15','14:17'),('Preopen buffer','14:17','14:20'),
    ('CTS CAS securities','14:20','15:15'),('CAS reference/transition','15:15','15:20'),
    ('CAS all orders','15:20','15:25'),('CAS limit-only changes;random close last2min','15:25','15:30'),
    ('CAS matching/confirmation','15:30','15:35'),('CAS transition','15:35','15:50'),
    ('Post close','15:50','16:00'),('CTS non-CAS securities','14:20','15:30'),
    ('Special preopen IPO/relisted;random close last10min','14:05','14:50'),
    ('Normal market for special-preopen stocks','15:05','15:30'),
    ('Call auction illiquid;random close last1min','14:25','15:10'),
    ('Trade modification','14:20','16:15'),
]


def closed_calendar():
    c=planning_calendar();c.update(version='B491_NSE_2026_MECHANISM_COMPLETE_V1',reviewed_at=clock().isoformat())
    c['source_refs']+=['https://nsearchives.nseindia.com/content/circulars/CMTR76941.pdf',
        'https://www.nseindia.com/static/products-services/closing-auction-session',
        'https://www.nseindia.com/static/market-data/market-timings']
    c['unresolved']=['Fresh superseding-notice/calendar and security-class checks at actual run;2027+calendar not yet registered']
    for r in c['sessions']:
        special=r['date']=='2026-11-08'
        r['normal_close']=r['date']+'T15:30:00+05:30'
        r['completion_barrier']=r['date']+'T16:15:00+05:30'
        r['end']=r['completion_barrier']
        r['start']=r['date']+('T14:20:00+05:30' if special else 'T09:15:00+05:30')
        r['status']='DOCUMENTED_SCHEDULE_NOT_REALIZED_PRICES'
        if special:
            r['timing_table']=[dict(mechanism=n,start=a,end=b) for n,a,b in TABLE]
            r['closing_classes']={
                'CAS':dict(cts_end='15:15',price_confirmation_end='15:35',post_close_end='16:00'),
                'NON_CAS':dict(cts_end='15:30',price_confirmation_end='15:30',post_close_end='16:00'),
                'SPECIAL_PREOPEN':dict(cts_start='15:05',cts_end='15:30',post_close_end='16:00'),
                'UNKNOWN':dict(policy='Wait maximum documented mechanisms AND require independently reviewed final daily source;never assume non-CAS')}
    c['completion_policy']=dict(version='B491_POST_MECHANISM_STABLE_FINAL_V1',
        barrier='Conservative all-security16:15 trade-modification cutoff,not normal continuous close',
        delay_minutes=30,minimum_pair_separation_seconds=2,
        source_finality='Independent reviewed final-daily-close support plus two identical actual post-barrier provider observations',
        limitation='Operational final-source support,not a promise prices can never be revised;not inferred from time alone')
    return c


def ready_after(calendar,session,security_class='UNKNOWN'):
    row=next((r for r in calendar['sessions'] if r['date']==session),None)
    if not row or not row.get('completion_barrier'): raise ValueError('SESSION_COMPLETION_NOT_SUPPORTED')
    if session=='2026-11-08' and security_class not in row['closing_classes']:
        raise ValueError('UNSUPPORTED_SECURITY_CLOSING_CLASS')
    return instant(row['completion_barrier'])+timedelta(minutes=30)


def stable_final_pair(calendar,session,a,b,*,security_class='UNKNOWN',final_review=False,now):
    floor=ready_after(calendar,session,security_class)
    # a,b contain actual normalized bars and actual receipt observation times.
    return bool(final_review is True and a and b and a['bar']==b['bar']
        and a['bar']['session_date']==session and a['bar']['volume']>0
        and instant(a['observed_at'])>=floor and instant(b['observed_at'])>=floor
        and (instant(b['observed_at'])-instant(a['observed_at'])).total_seconds()>=2
        and instant(b['observed_at'])<instant(now))


def validate_calendar(calendar,*,now):
    """Do not accept an arbitrary caller's weekday list or earlier completion."""
    expected=closed_calendar()
    if calendar.get('version')!=expected['version'] or calendar.get('complete_months')!=expected['complete_months']:
        raise ValueError('CALENDAR_VERSION_OR_MONTH_COVERAGE_CHANGED')
    if instant(calendar['reviewed_at'])>=instant(now):raise ValueError('CALENDAR_REVIEW_NOT_AVAILABLE')
    actual=calendar['sessions'];planned=expected['sessions']
    if len(actual)!=len(planned):raise ValueError('CALENDAR_SESSION_SET_CHANGED')
    for a,b in zip(actual,planned):
        for k in ['date','type','start','end','completion_barrier','normal_close']:
            if a.get(k)!=b.get(k):raise ValueError('CALENDAR_MECHANISM_OR_SESSION_CHANGED')
        if a['date']=='2026-11-08' and (a.get('timing_table')!=b['timing_table'] or a.get('closing_classes')!=b['closing_classes']):
            raise ValueError('SPECIAL_CLOSING_MECHANISM_CHANGED')
    if not set(expected['source_refs']).issubset(calendar.get('source_refs',[])):
        raise ValueError('CALENDAR_OFFICIAL_SOURCE_MISSING')
